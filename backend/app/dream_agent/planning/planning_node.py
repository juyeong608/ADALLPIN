"""Planning Layer Node

3단계 계획 생성 + 검증 루프 + 산출물 3종 (V3)

처리 흐름:
  Step 1: 큰 단위 계획 수립 (LLM)
  Step 2: 세부 Todo 분해 (LLM + ToolRegistry)
  Step 3: 검증 (구조/Tool/DAG/논리) → 실패 시 Step 2 재생성 (최대 2회)

  → 검증 통과 → 산출물 3종 생성:
    1. Execution용: state["todos"], state["plan"]
    2. 시각화용: state["plan"]["visualization"]
    3. 문서용: state["planning_result"]["generation_trace"]

  → goto="execution"

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.3
"""

import time
from typing import Any

from langgraph.types import Command

from app.core.logging import get_logger
from app.dream_agent.models import Entity, Intent, IntentDomain, PlanStatus
from app.dream_agent.planning.formatter import PlanFormatter
from app.dream_agent.planning.planner import PlanGenerator
from app.dream_agent.planning.validator import PlanValidator
from app.dream_agent.states.agent_state import AgentState

logger = get_logger(__name__)

# Step 2 재생성 최대 횟수 (spec: 최대 2회)
MAX_RETRIES = 2


async def planning_node(state: AgentState) -> Command[Any]:
    """Planning Layer 노드 함수

    Args:
        state: 현재 AgentState

    Returns:
        Command — goto="execution" (정상) 또는 goto="__end__" (실패)
    """
    start_time = time.time()

    session_id = state.get("session_id", "")
    cognitive_result = state.get("cognitive_result", {})
    user_input = state.get("user_input", "")

    logger.info("Planning node started", session_id=session_id)

    planner = PlanGenerator()
    validator = PlanValidator()
    formatter = PlanFormatter()

    try:
        # Intent 복원
        intent = _restore_intent(cognitive_result)

        # =============================================================
        # Step 1: 큰 단위 계획 수립
        # =============================================================

        step1_result = await planner.generate_step1(
            intent=intent,
            user_input=user_input,
            cognitive_result=cognitive_result,
        )

        logger.info(
            "Step 1 completed",
            session_id=session_id,
            macro_steps=len(step1_result.get("macro_steps", [])),
            complexity=step1_result.get("complexity"),
        )

        # =============================================================
        # Step 2 + Step 3: Todo 분해 + 검증 루프 (최대 MAX_RETRIES 재시도)
        # =============================================================

        step2_result = None
        plan = None
        validation_result = (False, ["not validated"])
        retry_hint = ""
        retries = 0

        for attempt in range(1 + MAX_RETRIES):
            # Step 2: Todo 분해
            if retry_hint:
                # 재생성 시 힌트를 macro_plan에 추가
                step1_with_hint = {**step1_result, "_retry_hint": retry_hint}
            else:
                step1_with_hint = step1_result

            step2_result = await planner.generate_step2(
                macro_plan=step1_with_hint,
                intent=intent,
                user_input=user_input,
                cognitive_result=cognitive_result,
            )

            # Parse → Plan 모델
            plan = planner.parse_result(step2_result, intent, session_id)

            # Step 3: 검증
            is_valid, errors = validator.validate(plan, step2_result)
            validation_result = (is_valid, errors)

            if is_valid:
                logger.info(
                    "Step 2+3 passed",
                    session_id=session_id,
                    attempt=attempt + 1,
                    todo_count=len(plan.todos),
                )
                retries = attempt
                break

            # 검증 실패 → 재생성
            if attempt < MAX_RETRIES:
                retry_hint = validator.get_retry_hint(errors)
                logger.warning(
                    "Step 3 validation failed, retrying Step 2",
                    session_id=session_id,
                    attempt=attempt + 1,
                    errors=errors[:3],
                )
                retries = attempt + 1
            else:
                # 최대 재시도 초과 → 에러
                logger.error(
                    "Step 3 validation failed after max retries",
                    session_id=session_id,
                    errors=errors,
                    max_retries=MAX_RETRIES,
                )
                return Command(
                    update={
                        "error": f"Planning validation failed: {'; '.join(errors[:3])}",
                    },
                    goto="__end__",
                )

        # =============================================================
        # Plan 승인 (Phase 2: 자동 승인. Phase 3: HITL interrupt)
        # =============================================================

        plan = plan.model_copy(update={"status": PlanStatus.APPROVED})

        # =============================================================
        # 산출물 3종 생성
        # =============================================================

        # 1. 시각화용
        visualization = formatter.to_visualization(plan, step2_result)

        # 2. 문서용
        document = formatter.to_document(
            plan=plan,
            step1_result=step1_result,
            step2_result=step2_result,
            validation_result=validation_result,
            retries=retries,
        )

        # 3. plan dict에 visualization 포함
        plan_dict = plan.model_dump()
        plan_dict["visualization"] = visualization

        processing_time = (time.time() - start_time) * 1000

        logger.info(
            "Planning node completed → execution",
            session_id=session_id,
            todo_count=len(plan.todos),
            strategy=plan.strategy.value,
            retries=retries,
            processing_time_ms=processing_time,
        )

        return Command(
            update={
                "plan": plan_dict,
                "todos": [t.model_dump() for t in plan.todos],
                "planning_result": document,
            },
            goto="execution",
        )

    except Exception as e:
        logger.error(
            "Planning node failed",
            session_id=session_id,
            error=str(e),
        )

        return Command(
            update={
                "error": f"Planning layer error: {str(e)}",
            },
            goto="__end__",
        )


def _restore_intent(cognitive_result: dict[str, Any]) -> Intent:
    """cognitive_result에서 Intent 복원

    State에 dict로 저장된 cognitive_result를 Intent Pydantic 모델로 복원.
    """
    intent_data = cognitive_result.get("intent", {})

    # Domain 파싱
    domain_str = intent_data.get("domain", "inquiry")
    try:
        domain = IntentDomain(domain_str)
    except ValueError:
        domain = IntentDomain.INQUIRY

    # Entity 복원
    entities = []
    for e in intent_data.get("entities", []):
        entities.append(
            Entity(
                type=e.get("type", "unknown"),
                value=e.get("value", ""),
                confidence=e.get("confidence", 0.5),
            )
        )

    return Intent(
        domain=domain,
        subcategory=intent_data.get("subcategory"),
        confidence=intent_data.get("confidence", 0.5),
        entities=entities,
        summary=intent_data.get("summary", ""),
        plan_hint=intent_data.get("plan_hint", ""),
        raw_input=intent_data.get("raw_input", ""),
        language=intent_data.get("language", "ko"),
    )
