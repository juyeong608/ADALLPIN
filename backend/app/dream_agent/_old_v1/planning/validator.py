"""Planning Output Validator

Step 3: Todo 리스트 검증 (코드, LLM 없음)

검증 항목 (spec §2.3 Step 3):
  3-1. 구조 검증: id, tool, tool_params 존재
  3-2. Tool 유효성: tool이 카탈로그에 존재
  3-3. DAG 검증: 순환 의존성, 알 수 없는 의존성, 자기 참조
  3-4. 논리 검증: agent 기반 실행 순서 (수집→전처리→분석→보고서→PDF)

검증 실패 시 → Step 2 재생성 (최대 2회)

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.3
"""

from typing import Any

from app.core.logging import get_logger
from app.dream_agent.models import Plan, TodoItem
from app.dream_agent.planning.dependency import DependencyResolver

logger = get_logger(__name__)

# agent 기반 논리 순서 (낮은 숫자 = 먼저 실행)
LOGICAL_ORDER: dict[str, int] = {
    "collection_agent": 0,
    "preprocessing_agent": 1,
    "analysis_agent": 2,
    "image_creation_agent": 2,    # 분석과 동일 레벨 (병렬 가능)
    "video_creation_agent": 2,    # 동일
    "report_agent": 3,
    "pdf_agent": 4,
}


class PlanValidator:
    """Planning 산출물 통합 검증기

    DependencyResolver를 내부적으로 사용하여 DAG 검증도 포함.
    """

    def __init__(self):
        self._dep_resolver = DependencyResolver()

    def validate(
        self,
        plan: Plan,
        step2_raw: dict[str, Any],
    ) -> tuple[bool, list[str]]:
        """Plan 전체 검증

        Args:
            plan: 파싱된 Plan 모델
            step2_raw: Step 2 LLM 원본 응답 (agent 필드 확인용)

        Returns:
            (is_valid, errors) — 하나라도 실패하면 is_valid=False
        """
        errors: list[str] = []

        # 3-1. 구조 검증
        errors.extend(self._check_structure(plan, step2_raw))

        # 3-2. Tool 유효성
        errors.extend(self._check_tool_exists(plan))

        # 3-3. DAG 검증 (기존 DependencyResolver 재사용)
        dag_valid, dag_errors = self._dep_resolver.validate_dependencies(plan)
        errors.extend(dag_errors)

        # 3-4. 논리 검증
        errors.extend(self._check_logical_order(plan, step2_raw))

        if errors:
            logger.warning(
                "Plan validation failed",
                error_count=len(errors),
                errors=errors[:5],  # 처음 5개만 로깅
            )
        else:
            logger.info("Plan validation passed", todo_count=len(plan.todos))

        return len(errors) == 0, errors

    def _check_structure(self, plan: Plan, step2_raw: dict[str, Any]) -> list[str]:
        """3-1. 구조 검증

        - Todo가 1개 이상인가
        - 모든 Todo에 task, tool이 있는가
        - agent 필드가 있는가 (step2_raw에서 확인)
        """
        errors: list[str] = []

        if not plan.todos:
            errors.append("Todo가 0개입니다. 최소 1개 필요.")
            return errors

        raw_todos = step2_raw.get("todos", [])

        for idx, todo in enumerate(plan.todos):
            if not todo.task or not todo.task.strip():
                errors.append(f"Todo[{idx}]: task가 비어있습니다.")

            if not todo.tool or todo.tool == "unknown":
                errors.append(f"Todo[{idx}] '{todo.task}': tool이 지정되지 않았습니다.")

            # agent 필드 확인 (raw에서 — Plan 모델에 아직 agent 필드 미추가 상태 대비)
            if idx < len(raw_todos):
                raw_agent = raw_todos[idx].get("agent", "")
                if not raw_agent:
                    errors.append(f"Todo[{idx}] '{todo.task}': agent가 지정되지 않았습니다.")

        return errors

    def _check_tool_exists(self, plan: Plan) -> list[str]:
        """3-2. Tool 유효성 — 카탈로그에 존재하는지

        ToolRegistry 로드 실패 시 이 검증은 스킵 (경고만).
        """
        try:
            from app.dream_agent.tools.registry import get_registry
            registry = get_registry()
        except Exception as e:
            logger.warning("ToolRegistry 로드 실패, Tool 유효성 검증 스킵", error=str(e))
            return []

        errors: list[str] = []
        for idx, todo in enumerate(plan.todos):
            if todo.tool and todo.tool != "unknown" and todo.tool != "default_handler":
                if not registry.exists(todo.tool):
                    errors.append(
                        f"Todo[{idx}] '{todo.task}': tool '{todo.tool}'이 카탈로그에 없습니다."
                    )

        return errors

    def _check_logical_order(self, plan: Plan, step2_raw: dict[str, Any]) -> list[str]:
        """3-4. 논리 검증 — agent 기반 실행 순서

        depends_on이 있는 Todo 쌍에서, 의존 대상의 agent 순서가
        자신보다 같거나 낮아야 함 (수집 → 전처리 → 분석 → 보고서 → PDF).

        예: preprocessing_agent Todo가 analysis_agent Todo에 의존하면 에러
        (전처리는 분석보다 먼저 실행되어야 하므로)
        """
        errors: list[str] = []
        raw_todos = step2_raw.get("todos", [])

        # todo_id → agent 매핑 구성
        id_to_agent: dict[str, str] = {}
        id_to_task: dict[str, str] = {}
        for idx, todo in enumerate(plan.todos):
            agent = raw_todos[idx].get("agent", "") if idx < len(raw_todos) else ""
            id_to_agent[todo.id] = agent
            id_to_task[todo.id] = todo.task

        for idx, todo in enumerate(plan.todos):
            my_agent = id_to_agent.get(todo.id, "")
            my_order = LOGICAL_ORDER.get(my_agent, 99)

            for dep_id in todo.depends_on:
                dep_agent = id_to_agent.get(dep_id, "")
                dep_order = LOGICAL_ORDER.get(dep_agent, 99)

                # 내가 의존하는 Todo의 agent가 나보다 높은 순서(나중 단계)이면 역순
                if dep_order > my_order:
                    dep_task = id_to_task.get(dep_id, dep_id)
                    errors.append(
                        f"논리 순서 위반: '{todo.task}'({my_agent}, 순서 {my_order})가 "
                        f"'{dep_task}'({dep_agent}, 순서 {dep_order})에 의존 — "
                        f"역순입니다. {my_agent}는 {dep_agent}보다 먼저 실행되어야 합니다."
                    )

        return errors

    def get_retry_hint(self, errors: list[str]) -> str:
        """재생성 시 LLM에 줄 힌트

        Args:
            errors: 검증 에러 목록

        Returns:
            Step 2 프롬프트에 추가할 힌트
        """
        hint_parts = ["이전 생성 결과에 다음 문제가 있었습니다:"]
        for e in errors[:5]:  # 최대 5개
            hint_parts.append(f"- {e}")
        hint_parts.append("위 문제를 수정하여 다시 생성해주세요.")
        return "\n".join(hint_parts)
