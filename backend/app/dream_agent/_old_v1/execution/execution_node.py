"""Execution Layer Node — 진입점

책임:
  - LangGraph 노드 함수 (async execution_node)
  - 입력 검증 (Plan / Todos / Tool / DAG) — Trust but verify
  - Orchestrator 호출 → 배치 실행
  - 결과 집계 + Todo 상태 전이 (private helper)
  - 다음 goto 결정 (execution 루프 / response / __end__)

에러 정책 (spec §2.4):
  - Todo 실패 시 재시도 없이 즉시 failed
  - 전체 실행 중단 (goto="__end__")

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.4
"""

from typing import Any

from langgraph.types import Command

from app.core.logging import get_logger
from app.dream_agent.execution.orchestrator import Orchestrator
from app.dream_agent.models import ExecutionResult, Plan, TodoItem
from app.dream_agent.states.agent_state import AgentState
from app.dream_agent.tools.registry import get_registry

logger = get_logger(__name__)


async def execution_node(state: AgentState) -> Command[Any]:
    """Execution Layer 노드

    Args:
        state: 현재 AgentState

    Returns:
        Command — goto 경로:
          - "execution": 남은 Todo 있음 (루프)
          - "response": 모든 Todo 완료
          - "__end__": 에러 발생 (재시도 없음)
    """
    session_id = state.get("session_id", "")
    logger.info("Execution node started", session_id=session_id)

    # 1. 입력 검증 (4-part)
    errors = _validate_input(state)
    if errors:
        logger.error(
            "Execution input validation failed",
            session_id=session_id,
            errors=errors,
        )
        return Command(
            update={"error": f"Execution 입력 검증 실패: {'; '.join(errors)}"},
            goto="__end__",
        )

    # 2. Plan 복원 (Pydantic model_validator가 DAG 자동 검증)
    try:
        plan = _restore_plan(state)
    except Exception as e:
        logger.error("Plan 복원 실패", session_id=session_id, error=str(e))
        return Command(
            update={"error": f"Plan 복원 실패: {e}"},
            goto="__end__",
        )

    # 3. Orchestrator 실행
    orchestrator = Orchestrator()
    try:
        batch_results = await orchestrator.execute_batch(plan, state)
    except Exception as e:
        logger.exception("Orchestrator 실행 에러", session_id=session_id)
        return Command(
            update={"error": f"Orchestrator 에러: {e}"},
            goto="__end__",
        )

    # 실행할 Todo가 없는데 여기 도달 → 이상 상태
    if not batch_results:
        logger.warning(
            "No todos executed (empty batch)",
            session_id=session_id,
        )
        remaining_pending = _count_pending_todos(state)
        goto = "execution" if remaining_pending > 0 else "response"
        return Command(update={}, goto=goto)

    # 4. 결과 집계 + Todo 상태 전이
    updated_state = _collect_results(state, batch_results)

    # 5. 다음 goto 결정
    goto = _decide_next(updated_state, batch_results)

    logger.info(
        "Execution node step completed",
        session_id=session_id,
        batch_size=len(batch_results),
        success_count=sum(1 for r in batch_results if r.success),
        failed_count=sum(1 for r in batch_results if not r.success),
        goto=goto,
    )
    return Command(update=updated_state, goto=goto)


# =================================================================
# Private helpers
# =================================================================


def _validate_input(state: AgentState) -> list[str]:
    """입력 검증 (4-part)

    spec §2.4:
      1. Plan 존재
      2. Todos 존재 (>=1)
      3. Tool 유효성 (카탈로그 존재)
      4. DAG 유효성 (Plan 모델 복원 시 자동 검증됨)

    Returns:
        에러 메시지 리스트 (빈 리스트면 검증 통과)
    """
    errors: list[str] = []

    plan_dict = state.get("plan")
    if not plan_dict:
        errors.append("Plan이 비어있음")
        return errors  # Plan 없으면 이후 검증 불가

    todos = state.get("todos") or []
    if len(todos) == 0:
        errors.append("Todo가 0개 (최소 1개 필요)")
        return errors

    # Tool 유효성
    try:
        registry = get_registry()
    except Exception as e:
        errors.append(f"ToolRegistry 로드 실패: {e}")
        return errors

    for idx, todo_dict in enumerate(todos):
        tool_name = todo_dict.get("tool", "")
        if not tool_name:
            errors.append(f"Todo[{idx}]: tool 이름 비어있음")
        elif not registry.exists(tool_name):
            errors.append(f"Todo[{idx}]: 알 수 없는 tool '{tool_name}'")

    return errors


def _restore_plan(state: AgentState) -> Plan:
    """state["plan"] + state["todos"] → Plan 모델 복원

    Plan의 @model_validator가 DAG 검증을 자동 수행.
    순환/미참조/자기참조 있으면 ValidationError.
    """
    plan_dict = state.get("plan") or {}
    todos_list = state.get("todos") or []

    # Todos dict → TodoItem 복원
    todos = [TodoItem(**td) for td in todos_list]

    return Plan(
        plan_id=plan_dict.get("plan_id") or "",
        session_id=plan_dict.get("session_id") or state.get("session_id", ""),
        todos=todos,
        dependency_graph=plan_dict.get("dependency_graph") or {},
        estimated_duration_sec=plan_dict.get("estimated_duration_sec", 0),
        estimated_cost_usd=plan_dict.get("estimated_cost_usd", 0.0),
        mermaid_diagram=plan_dict.get("mermaid_diagram"),
        intent_summary=plan_dict.get("intent_summary", ""),
    )


def _collect_results(
    state: AgentState,
    batch_results: list[ExecutionResult],
) -> dict[str, Any]:
    """ExecutionResult → execution_results + Todo 상태 전이

    state 업데이트:
      - execution_results[todo_id] = result.model_dump()
      - todos[i].status = completed / failed
      - todos[i].completed_at, result, error_message 채움
    """
    execution_results: dict[str, Any] = dict(state.get("execution_results") or {})
    todos_list: list[dict[str, Any]] = list(state.get("todos") or [])

    for result in batch_results:
        # execution_results 갱신
        execution_results[result.todo_id] = result.model_dump(mode="json")

        # Todo 상태 전이
        for idx, todo_dict in enumerate(todos_list):
            if todo_dict.get("id") != result.todo_id:
                continue

            new_status = "completed" if result.success else "failed"
            updated = dict(todo_dict)
            updated["status"] = new_status
            updated["completed_at"] = (
                result.completed_at.isoformat() if result.completed_at else None
            )
            if result.success:
                updated["result"] = result.data
            else:
                updated["error_message"] = result.error
            todos_list[idx] = updated
            break

    return {
        "todos": todos_list,
        "execution_results": execution_results,
    }


def _decide_next(
    updated_state: dict[str, Any],
    batch_results: list[ExecutionResult],
) -> str:
    """다음 goto 결정

    spec §2.4 에러 정책:
      - 실패 1개라도 있으면 → "__end__" (재시도 없음, 즉시 중단)
      - 남은 pending Todo → "execution" (루프)
      - 모두 완료 → "response"
    """
    # 실패 체크
    if any(not r.success for r in batch_results):
        return "__end__"

    # 남은 pending Todo 확인
    todos = updated_state.get("todos") or []
    remaining = [t for t in todos if t.get("status") == "pending"]
    if remaining:
        return "execution"

    return "response"


def _count_pending_todos(state: AgentState) -> int:
    """state["todos"]에서 pending 개수"""
    todos = state.get("todos") or []
    return sum(1 for t in todos if t.get("status") == "pending")
