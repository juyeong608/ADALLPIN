"""Plan Generator

3단계 계획 생성 (V3):
  Step 1: 큰 단위 계획 수립 (LLM) — macro plan
  Step 2: 세부 Todo 분해 (LLM + ToolRegistry) — tool decomposition
  Step 3: 검증 (코드) — validator.py에서 처리

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.3
"""

import json
import time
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

PROMPT_PATH = Path(__file__).parent.parent / "llm_manager" / "prompts" / "planning.yaml"


def load_prompt_config() -> dict[str, Any]:
    """프롬프트 설정 로드"""
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _build_tool_catalog() -> str:
    """ToolRegistry에서 카탈로그 문자열 생성 (Step 2 프롬프트 주입용)"""
    try:
        from app.dream_agent.tools.registry import get_registry
        registry = get_registry()
        tools = registry.get_all()

        if not tools:
            return "(카탈로그 비어있음 — 기본 도구 사용)"

        lines = []
        for t in tools:
            params_str = ", ".join(
                f"{p.name}({'필수' if p.required else '선택'})"
                for p in t.parameters
            )
            lines.append(
                f"- {t.name} [{t.category.value}]: {t.description}"
                + (f" | params: {params_str}" if params_str else "")
            )
        return "\n".join(lines)

    except Exception as e:
        logger.warning("Failed to build tool catalog", error=str(e))
        return "(카탈로그 로드 실패 — 기본 도구 사용)"


class PlanGenerator:
    """3단계 계획 생성기

    Step 1: generate_step1() — 큰 단위 계획 (tool 미지정)
    Step 2: generate_step2() — Todo 분해 (ToolRegistry 참조)
    """

    def __init__(self):
        self.client = get_llm_client("planning")
        self._prompt_config = load_prompt_config()

    # =================================================================
    # Step 1: 큰 단위 계획 수립
    # =================================================================

    async def generate_step1(
        self,
        intent: Intent,
        user_input: str = "",
        cognitive_result: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Step 1: 큰 단위 계획 수립

        Args:
            intent: 분류된 의도
            user_input: 사용자 원문
            cognitive_result: Cognitive Layer 결과

        Returns:
            macro plan (dict) — plan_summary, macro_steps, complexity
        """
        start = time.time()

        system_prompt = self._prompt_config.get("step1_system_prompt", "")
        user_template = self._prompt_config.get("step1_user_template", "")

        # 언어별 지시
        lang = intent.language
        lang_instructions = self._prompt_config.get("language_instructions", {})
        if lang in lang_instructions:
            system_prompt += f"\n\n{lang_instructions[lang]}"

        # cognitive_result 직렬화
        cognitive_str = self._serialize_cognitive(intent, cognitive_result)

        user_prompt = user_template.format(
            user_input=user_input or intent.raw_input,
            language=lang,
            cognitive_result=cognitive_str,
        )

        try:
            result = await self.client.generate_json(
                prompt=user_prompt,
                system_prompt=system_prompt,
            )

            duration = int((time.time() - start) * 1000)
            logger.info(
                "Step 1 completed",
                macro_steps=len(result.get("macro_steps", [])),
                complexity=result.get("complexity"),
                duration_ms=duration,
            )

            result["_duration_ms"] = duration
            return result

        except Exception as e:
            logger.error("Step 1 failed", error=str(e))
            return self._fallback_step1(intent)

    # =================================================================
    # Step 2: 세부 Todo 분해
    # =================================================================

    async def generate_step2(
        self,
        macro_plan: dict[str, Any],
        intent: Intent,
        user_input: str = "",
        cognitive_result: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Step 2: 세부 Todo 분해

        Args:
            macro_plan: Step 1 결과
            intent: 분류된 의도
            user_input: 사용자 원문
            cognitive_result: Cognitive Layer 결과

        Returns:
            Todo 리스트 (dict) — todos, strategy_hint
        """
        start = time.time()

        system_prompt = self._prompt_config.get("step2_system_prompt", "")
        user_template = self._prompt_config.get("step2_user_template", "")

        # ToolRegistry 카탈로그 주입
        tool_catalog = _build_tool_catalog()
        system_prompt = system_prompt.replace("{tool_catalog}", tool_catalog)

        # 언어별 지시
        lang = intent.language
        lang_instructions = self._prompt_config.get("language_instructions", {})
        if lang in lang_instructions:
            system_prompt += f"\n\n{lang_instructions[lang]}"

        # cognitive_result 직렬화
        cognitive_str = self._serialize_cognitive(intent, cognitive_result)

        user_prompt = user_template.format(
            macro_plan=json.dumps(macro_plan, ensure_ascii=False, indent=2),
            user_input=user_input or intent.raw_input,
            language=lang,
            cognitive_result=cognitive_str,
        )

        try:
            result = await self.client.generate_json(
                prompt=user_prompt,
                system_prompt=system_prompt,
            )

            duration = int((time.time() - start) * 1000)
            logger.info(
                "Step 2 completed",
                todo_count=len(result.get("todos", [])),
                strategy_hint=result.get("strategy_hint"),
                duration_ms=duration,
            )

            result["_duration_ms"] = duration
            return result

        except Exception as e:
            logger.error("Step 2 failed", error=str(e))
            return self._fallback_step2(intent)

    # =================================================================
    # parse_result — Todo 리스트를 Plan 모델로 변환
    # =================================================================

    def parse_result(
        self,
        step2_result: dict[str, Any],
        intent: Intent,
        session_id: str,
    ) -> Plan:
        """Step 2 결과를 Plan 모델로 변환

        depends_on 인덱스 → 실제 TodoItem UUID 매핑.

        Args:
            step2_result: Step 2 LLM 응답
            intent: 분류된 의도
            session_id: 세션 ID

        Returns:
            Plan 모델
        """
        # TodoItem 생성
        todos: list[TodoItem] = []

        for idx, td in enumerate(step2_result.get("todos", [])):
            todo = TodoItem(
                task=td.get("task", f"Task {idx + 1}"),
                description=td.get("description"),
                tool=td.get("tool", "unknown"),
                tool_params=td.get("tool_params", {}),
                priority=td.get("priority", idx + 1),
                depends_on=[],  # 아래에서 매핑
            )
            todos.append(todo)

        # depends_on 인덱스 → UUID 매핑
        updated_todos: list[TodoItem] = []
        for idx, (todo, td) in enumerate(zip(todos, step2_result.get("todos", []))):
            dep_indices = td.get("depends_on", [])
            dep_ids = []

            for dep_idx in dep_indices:
                if isinstance(dep_idx, int) and 0 <= dep_idx < len(todos):
                    dep_ids.append(todos[dep_idx].id)
                elif isinstance(dep_idx, str):
                    # V2 하위호환: tool name 참조
                    for t in todos:
                        if t.tool == dep_idx:
                            dep_ids.append(t.id)
                            break

            if dep_ids:
                todo = todo.model_copy(update={"depends_on": dep_ids})

            updated_todos.append(todo)

        # 의존성 그래프
        dependency_graph = {
            todo.id: todo.depends_on for todo in updated_todos
        }

        # 전략
        strategy_str = step2_result.get("strategy_hint", "sequential")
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
            estimated_duration_sec=step2_result.get("estimated_duration_sec", 60),
            estimated_cost_usd=step2_result.get("estimated_cost", 0.0),
            mermaid_diagram=step2_result.get("mermaid_diagram"),
            intent_summary=intent.summary,
        )

    # =================================================================
    # 유틸리티
    # =================================================================

    def _serialize_cognitive(
        self,
        intent: Intent,
        cognitive_result: Optional[dict[str, Any]],
    ) -> str:
        """cognitive_result를 JSON 문자열로 직렬화"""
        data = cognitive_result if cognitive_result else {
            "intent": {
                "domain": intent.domain.value,
                "category": intent.category.value if intent.category else "general",
                "summary": intent.summary,
            },
            "entities": [
                {"type": e.type, "value": e.value} for e in intent.entities
            ],
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    def _fallback_step1(self, intent: Intent) -> dict[str, Any]:
        """Step 1 폴백"""
        return {
            "plan_summary": intent.summary or "요청 처리",
            "macro_steps": [
                {"step": 1, "label": "요청 처리", "description": intent.summary, "phase": "analysis"}
            ],
            "estimated_duration_sec": 30,
            "complexity": "simple",
            "_duration_ms": 0,
        }

    def _fallback_step2(self, intent: Intent) -> dict[str, Any]:
        """Step 2 폴백"""
        return {
            "todos": [
                {
                    "task": "요청 처리",
                    "description": intent.summary,
                    "agent": "analysis_agent",
                    "tool": "default_handler",
                    "tool_params": {},
                    "depends_on": [],
                    "priority": 1,
                    "requires_approval": False,
                }
            ],
            "strategy_hint": "single",
            "_duration_ms": 0,
        }
