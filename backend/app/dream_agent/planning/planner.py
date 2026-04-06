"""Plan Generator

LLM 기반 계획 생성
"""

import json
from pathlib import Path
from typing import Any, Optional

import yaml

from app.core.logging import get_logger
from app.dream_agent.llm_manager import get_llm_client
from app.dream_agent.models import (
    ExecutionStrategy,
    Intent,
    Plan,
    PlanStatus,
    TodoItem,
)

logger = get_logger(__name__)

# 프롬프트 로드
PROMPT_PATH = Path(__file__).parent.parent / "llm_manager" / "prompts" / "planning.yaml"


def load_prompt_config() -> dict[str, Any]:
    """프롬프트 설정 로드"""
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


class PlanGenerator:
    """LLM 기반 계획 생성기"""

    def __init__(self):
        self.client = get_llm_client("planning")
        self._prompt_config = load_prompt_config()

    async def generate(
        self,
        intent: Intent,
        session_id: str,
        available_tools: Optional[list[str]] = None,
        user_input: str = "",
        cognitive_result: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """계획 생성

        Args:
            intent: 분류된 의도
            session_id: 세션 ID
            available_tools: 사용 가능한 도구 목록
            user_input: 사용자 원본 입력
            cognitive_result: Cognitive Layer 결과

        Returns:
            생성된 계획 (dict)
        """
        logger.info(
            "Generating plan",
            session_id=session_id,
            intent_domain=intent.domain.value,
        )

        # 기본 도구 목록
        if available_tools is None:
            available_tools = self._get_default_tools(intent)

        # 프롬프트 구성
        system_prompt = self._prompt_config.get("system_prompt", "")
        user_template = self._prompt_config.get("user_template", "")

        # available_tools를 시스템 프롬프트에 포함 - 빈 리스트 처리
        tools_str = ", ".join(available_tools) if available_tools else "collector, analyzer"

        # 시스템 프롬프트 포맷팅 - 중괄호 이스케이프 처리
        # JSON 예제의 중괄호를 보호하기 위해 replace 사용
        formatted_system_prompt = system_prompt.replace("{available_tools}", tools_str)

        # cognitive_result를 문자열로 포맷
        cognitive_result_str = json.dumps(
            cognitive_result if cognitive_result else {
                "intent": {
                    "domain": intent.domain.value,
                    "category": intent.category.value if intent.category else "general",
                    "summary": intent.summary,
                },
                "entities": [{"type": e.type, "value": e.value} for e in intent.entities],
            },
            ensure_ascii=False,
            indent=2,
        )

        # 사용자 프롬프트 포맷
        user_prompt = user_template.format(
            user_input=user_input or intent.raw_input,
            language=intent.language,
            cognitive_result=cognitive_result_str,
        )

        try:
            # 디버그용 로깅 추가
            logger.info(
                "Calling LLM for plan generation",
                session_id=session_id,
                available_tools_count=len(available_tools),
                has_cognitive_result=bool(cognitive_result),
                user_input_preview=user_input[:100] if user_input else "None",
            )

            # LLM 호출
            result = await self.client.generate_json(
                prompt=user_prompt,
                system_prompt=formatted_system_prompt,
            )

            logger.info(
                "Plan generated",
                session_id=session_id,
                result_type=type(result).__name__,
                result_keys=list(result.keys()) if isinstance(result, dict) else None,
                todo_count=len(result.get("todos", [])) if isinstance(result, dict) else 0,
            )

            return result

        except Exception as e:
            import traceback
            logger.error(
                "Plan generation failed",
                session_id=session_id,
                error=str(e),
                error_type=type(e).__name__,
                traceback=traceback.format_exc()[:500],
            )
            # 기본 계획 반환
            return self._create_fallback_plan(intent)

    def parse_result(
        self,
        result: dict[str, Any],
        intent: Intent,
        session_id: str,
    ) -> Plan:
        """생성 결과를 Plan 모델로 변환

        Args:
            result: LLM 응답
            intent: 분류된 의도
            session_id: 세션 ID

        Returns:
            Plan 모델
        """
        # Todos 생성
        todos = []
        todo_id_map: dict[str, str] = {}  # 임시 ID → 실제 ID 매핑

        for idx, todo_data in enumerate(result.get("todos", [])):
            todo = TodoItem(
                task=todo_data.get("task", f"Task {idx + 1}"),
                description=todo_data.get("description"),
                tool=todo_data.get("tool", "unknown"),
                tool_params=todo_data.get("tool_params", {}),
                priority=todo_data.get("priority", 5),
                depends_on=[],  # 나중에 매핑
            )
            todos.append(todo)
            todo_id_map[f"todo_{idx + 1}"] = todo.id

        # 의존성 매핑
        updated_todos = []
        for idx, (todo, todo_data) in enumerate(zip(todos, result.get("todos", []))):
            depends_on_refs = todo_data.get("depends_on", [])
            depends_on_ids = []

            for ref in depends_on_refs:
                if ref in todo_id_map:
                    depends_on_ids.append(todo_id_map[ref])
                elif ref in [t.id for t in todos]:
                    depends_on_ids.append(ref)

            if depends_on_ids:
                todo = todo.model_copy(update={"depends_on": depends_on_ids})

            updated_todos.append(todo)

        # 의존성 그래프 생성
        dependency_graph = {
            todo.id: todo.depends_on for todo in updated_todos
        }

        # 실행 전략
        strategy_str = result.get("strategy", "sequential")
        try:
            strategy = ExecutionStrategy(strategy_str)
        except ValueError:
            strategy = ExecutionStrategy.SEQUENTIAL

        return Plan(
            session_id=session_id,
            status=PlanStatus.DRAFT,
            todos=updated_todos,
            dependency_graph=dependency_graph,
            strategy=strategy,
            estimated_duration_sec=result.get("estimated_duration_sec", 60),
            estimated_cost_usd=result.get("estimated_cost_usd", 0.0),
            mermaid_diagram=result.get("mermaid_diagram"),
            intent_summary=intent.summary,
        )

    def _get_default_tools(self, intent: Intent) -> list[str]:
        """의도 기반 기본 도구 목록"""
        domain = intent.domain.value

        tools_by_domain = {
            "analysis": [
                "collector",
                "preprocessor",
                "sentiment_analyzer",
                "keyword_extractor",
                "trend_analyzer",
            ],
            "content": [
                "report_generator",
                "chart_maker",
                "summary_generator",
            ],
            "operation": [
                "dashboard_builder",
                "exporter",
                "notifier",
            ],
            "inquiry": [
                "knowledge_search",
            ],
        }

        return tools_by_domain.get(domain, ["collector", "analyzer"])

    def _create_fallback_plan(self, intent: Intent) -> dict[str, Any]:
        """폴백 계획 생성"""
        return {
            "todos": [
                {
                    "task": "요청 처리",
                    "description": intent.summary,
                    "tool": "default_handler",
                    "tool_params": {},
                    "priority": 5,
                    "depends_on": [],
                }
            ],
            "strategy": "single",
            "estimated_duration_sec": 30,
        }
