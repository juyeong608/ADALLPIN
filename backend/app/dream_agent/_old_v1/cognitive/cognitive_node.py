"""Cognitive Layer Node

사용자 입력을 분석하여 정확한 의도(Intent)를 파악한다.

처리 흐름:
  1. 의도 분류 (LLM) → 3-depth: domain → category → subcategory
  2. 엔티티 추출 + 정규화
  3. 출력 검증 (confidence, 필수 엔티티, 일관성)
     → 실패 시 재분류 (최대 2회, 힌트 포함)
  4. 모호성 탐지 → 명확화 필요 시 goto="response" (Planning 스킵)

Reference: docs/agent_specs/system_architecture_spec_v1.3.md §2.2
"""

import time
from typing import Any

from langgraph.types import Command

from app.core.logging import get_logger
from app.dream_agent.cognitive.clarifier import Clarifier
from app.dream_agent.cognitive.classifier import IntentClassifier
from app.dream_agent.cognitive.extractor import EntityExtractor
from app.dream_agent.cognitive.validator import CognitiveValidator
from app.dream_agent.schemas import CognitiveOutput
from app.dream_agent.states.agent_state import AgentState

logger = get_logger(__name__)

# 재분류 최대 횟수 (spec: 최대 2회)
MAX_RETRIES = 2


async def cognitive_node(state: AgentState) -> Command[Any]:
    """Cognitive Layer 노드 함수

    Args:
        state: 현재 AgentState

    Returns:
        Command — goto="planning" (의도 명확) 또는 goto="response" (명확화 필요)
    """
    start_time = time.time()

    user_input = state.get("user_input", "")
    language = state.get("language", "ko")
    session_id = state.get("session_id", "")

    logger.info(
        "Cognitive node started",
        session_id=session_id,
        user_input=user_input[:100],
    )

    classifier = IntentClassifier()
    extractor = EntityExtractor()
    clarifier = Clarifier()
    validator = CognitiveValidator()

    try:
        # === 분류 + 검증 루프 (최대 MAX_RETRIES 재시도) ===
        retry_hint = ""
        intent = None
        raw_result = None

        for attempt in range(1 + MAX_RETRIES):
            # 1. 의도 분류 (LLM 호출)
            raw_result = await classifier.classify(
                user_input=user_input,
                language=language,
                context=None,  # TODO: Memory Manager 연동 (Phase 6)
                retry_hint=retry_hint,
            )

            # 2. Intent 모델로 변환
            intent = classifier.parse_result(raw_result, user_input, language)

            # 3. 엔티티 정규화
            normalized_entities = extractor.normalize_entities(
                raw_result.get("entities", [])
            )

            # 4. 출력 검증
            is_valid, reason = validator.validate(intent, raw_result)

            if is_valid:
                logger.info(
                    "Cognitive validation passed",
                    attempt=attempt + 1,
                    domain=intent.domain.value,
                    confidence=intent.confidence,
                )
                break

            # 검증 실패 → 재분류
            if attempt < MAX_RETRIES:
                retry_hint = validator.get_retry_hint(reason, intent)
                logger.warning(
                    "Cognitive validation failed, retrying",
                    attempt=attempt + 1,
                    reason=reason,
                    retry_hint=retry_hint,
                )
            else:
                # 최대 재시도 초과 → 명확화 질문으로 전환
                logger.warning(
                    "Cognitive validation failed after max retries, switching to clarification",
                    reason=reason,
                    max_retries=MAX_RETRIES,
                )
                return _build_clarification_response(
                    intent=intent,
                    question=f"요청을 정확히 이해하지 못했습니다. {reason}. 좀 더 구체적으로 설명해주시겠어요?",
                    context_summary=raw_result.get("context_summary", ""),
                    start_time=start_time,
                )

        # === 모호성 탐지 ===
        # detect()를 한 번만 호출하여 결과를 양쪽 흐름에 모두 활용 (state에 저장)
        ambiguity = clarifier.detector.detect(intent, raw_result)
        needs_clarification = (
            ambiguity.get("is_ambiguous", False)
            and ambiguity.get("severity") in ("medium", "high")
        )

        if needs_clarification:
            question = clarifier.get_clarification_question(intent, raw_result)
            logger.info(
                "Clarification needed",
                session_id=session_id,
                question=question,
            )
            return _build_clarification_response(
                intent=intent,
                question=question,
                context_summary=raw_result.get("context_summary", ""),
                start_time=start_time,
                ambiguity=ambiguity,
            )

        # === 정상 흐름: Planning으로 진행 ===
        processing_time = (time.time() - start_time) * 1000

        output = CognitiveOutput(
            intent=intent,
            requires_clarification=False,
            clarification_question=None,
            context_summary=raw_result.get("context_summary", ""),
            processing_time_ms=processing_time,
            suggested_tools=_suggest_tools(intent),
            ambiguity=ambiguity,
        )

        logger.info(
            "Cognitive node completed → planning",
            session_id=session_id,
            intent_domain=intent.domain.value,
            confidence=intent.confidence,
            processing_time_ms=processing_time,
        )

        return Command(
            update={"cognitive_result": output.model_dump()},
            goto="planning",
        )

    except Exception as e:
        logger.error(
            "Cognitive node failed",
            session_id=session_id,
            error=str(e),
        )

        from app.dream_agent.models import Intent, IntentDomain

        fallback_intent = Intent(
            domain=IntentDomain.INQUIRY,
            confidence=0.3,
            entities=[],
            summary="의도 분류 실패",
            raw_input=user_input,
            language=language,
        )

        return _build_clarification_response(
            intent=fallback_intent,
            question="요청을 이해하지 못했습니다. 다시 설명해주시겠어요?",
            context_summary="",
            start_time=start_time,
            error=f"Cognitive layer error: {str(e)}",
        )


def _build_clarification_response(
    intent: Any,
    question: str,
    context_summary: str,
    start_time: float,
    error: str | None = None,
    ambiguity: dict | None = None,
) -> Command[Any]:
    """명확화 응답 빌드 — goto="response" (Planning 스킵)

    spec §2.2: 명확화 필요 시 Response로 질문 전달, 그래프 종료.
    다음 턴에서 새 입력으로 재실행 (멀티턴 대화).
    """
    processing_time = (time.time() - start_time) * 1000

    output = CognitiveOutput(
        intent=intent,
        requires_clarification=True,
        clarification_question=question,
        context_summary=context_summary,
        processing_time_ms=processing_time,
        suggested_tools=[],
        ambiguity=ambiguity or {},
    )

    update: dict[str, Any] = {"cognitive_result": output.model_dump()}
    if error:
        update["error"] = error

    return Command(
        update=update,
        goto="response",
    )


def _suggest_tools(intent: Any) -> list[str]:
    """의도 기반 도구 추천

    ToolRegistry 연결 전까지 domain 기반 기본 매핑 사용.
    TODO: Phase 5에서 registry.get_for_domain() 연동
    """
    try:
        from app.dream_agent.tools.registry import get_registry
        registry = get_registry()
        domain = intent.domain.value if hasattr(intent.domain, "value") else intent.domain
        tools = registry.get_for_domain(domain)
        if tools:
            return [t.name for t in tools]
    except Exception:
        pass

    # 폴백: 하드코딩 매핑
    domain = intent.domain.value if hasattr(intent.domain, "value") else intent.domain
    fallback = {
        "analysis": ["naver_collector", "text_preprocessor", "sentiment_analyzer"],
        "content": ["report_writer", "chart_generator"],
        "operation": ["budget_optimizer"],
        "inquiry": [],
    }
    return fallback.get(domain, [])
