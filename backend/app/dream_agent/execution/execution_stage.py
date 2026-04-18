"""Execution Stage — Plan(Todo[] + DAG) → ExecutionResult 실행

4-Layer 파이프라인의 세 번째 단계. DAG를 Phase로 그룹화해 병렬/직렬
전략을 자동 추론하고, 각 Todo를 실제 Tool(또는 mock)로 실행한다.

개념 서브 단계:
  ⑩ dag_analyzer (build_phases — 독립 Todo 그룹화)
  ⑪ runner       (asyncio.gather 병렬 실행)
  ⑫ collector    (상태 전이 + 결과 수집)

Reference: docs/agent_specs/system_architecture_spec_v1.5.md §2.4
"""

from __future__ import annotations

from typing import Any

from langgraph.graph import END
from langgraph.types import Command

from app.core.logging import get_logger
from app.dream_agent.execution.executor import Executor
from app.dream_agent.models import ExecutionContext
from app.dream_agent.planning.planner import Plan
from app.dream_agent.schemas.execution_result import ExecutionResult
from app.dream_agent.states.agent_state import AgentState

logger = get_logger(__name__)


async def execution_stage(state: AgentState) -> Command[Any]:
    """Plan → ExecutionResult 실행.

    Args:
        state: AgentState (plan, session_id 읽음)

    Returns:
        Command(update={execution_result}, goto="response")
    """
    plan_dict = state.get("plan") or {}
    session_id = state.get("session_id", "e2e")

    # CallbackManager로 layer_start 직접 emit (astream은 노드 완료 후에야 보내므로 여기서 선발송)
    try:
        from app.dream_agent.workflow_managers.callback_manager import get_callback_manager
        from datetime import datetime, timezone
        await get_callback_manager().emit(session_id, {
            "type": "layer_start",
            "session_id": session_id,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "data": {"layer": "execution"},
        })
    except (ImportError, Exception):
        pass

    # 빈 plan (ambiguity / factual_lookup) → 스킵
    if not plan_dict.get("todos"):
        logger.info("execution skipped (empty plan)")
        return Command(
            update={
                "execution_result": ExecutionResult(
                    plan_id=session_id,
                    overall_status="completed",
                ).model_dump(mode="json"),
            },
            goto="response",
        )

    plan = Plan.model_validate(plan_dict)
    executor = Executor()
    context = ExecutionContext(session_id=session_id, plan_id=session_id)
    result = await executor.execute(plan, context)

    logger.info(
        "execution done",
        phases=len(result.phase_timings),
        todos=len(result.todos),
        status=result.overall_status.value,
    )
    return Command(
        update={"execution_result": result.model_dump(mode="json")},
        goto="response",
    )
