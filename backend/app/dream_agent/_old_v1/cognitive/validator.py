"""Cognitive Output Validator

Intent 분류 결과의 품질을 검증하고, 실패 시 재분류를 트리거한다.

검증 항목 (spec §2.2):
1. confidence ≥ 0.5 — 미달 시 재분류 (최대 2회)
2. 필수 엔티티 존재 — domain별 필수 엔티티 검증
3. intent 일관성 — domain-category 조합이 유효한가
"""

from typing import Any

from app.core.logging import get_logger
from app.dream_agent.models import Intent

logger = get_logger(__name__)

# 최소 confidence 임계값
MIN_CONFIDENCE = 0.5

# domain별 필수 엔티티 (최소 1개 필요)
REQUIRED_ENTITIES: dict[str, list[str]] = {
    "analysis": ["brand", "product", "source", "keyword", "channel"],
    "content": ["brand", "product"],
    "operation": ["channel", "brand"],
    "inquiry": [],  # 질의는 엔티티 없어도 OK
}

# domain → 유효 category 매핑
VALID_CATEGORIES: dict[str, list[str]] = {
    "analysis": [
        "review_analysis", "trend_analysis", "performance_analysis",
        "creative_analysis", "competitor_analysis", "cost_analysis",
        "kpi_analysis",
        # V2 하위호환
        "sentiment", "keyword", "trend", "competitor",
    ],
    "content": [
        "ad_image", "storyboard", "report", "creative_replace",
        # V2 하위호환
        "video", "ad",
    ],
    "operation": [
        "budget_optimization", "keyword_management", "ab_test", "campaign_setting",
        # V2 하위호환
        "sales", "inventory", "dashboard",
    ],
    "inquiry": [
        "general", "faq",
    ],
}


class CognitiveValidator:
    """Cognitive 출력 검증기

    검증 실패 시 (is_valid=False, reason) 반환.
    classifier가 재분류를 시도할 수 있도록 실패 이유를 제공.
    """

    def validate(self, intent: Intent, raw_result: dict[str, Any]) -> tuple[bool, str]:
        """Intent 검증

        Args:
            intent: 파싱된 Intent 모델
            raw_result: LLM 원본 응답 (dict)

        Returns:
            (is_valid, reason) — 실패 시 reason에 구체적 이유
        """
        # 1. Confidence 검증
        valid, reason = self._check_confidence(intent)
        if not valid:
            return False, reason

        # 2. 필수 엔티티 검증
        valid, reason = self._check_required_entities(intent)
        if not valid:
            return False, reason

        # 3. Intent 일관성 검증
        valid, reason = self._check_consistency(intent, raw_result)
        if not valid:
            return False, reason

        return True, ""

    def _check_confidence(self, intent: Intent) -> tuple[bool, str]:
        """confidence ≥ 0.5 검증"""
        if intent.confidence < MIN_CONFIDENCE:
            logger.warning(
                "Low confidence",
                confidence=intent.confidence,
                threshold=MIN_CONFIDENCE,
                domain=intent.domain.value,
            )
            return False, f"confidence {intent.confidence:.2f} < {MIN_CONFIDENCE}"
        return True, ""

    def _check_required_entities(self, intent: Intent) -> tuple[bool, str]:
        """domain별 필수 엔티티 존재 검증

        REQUIRED_ENTITIES에 정의된 엔티티 타입 중 최소 1개가 있어야 함.
        inquiry 도메인은 엔티티 없어도 통과.
        """
        domain = intent.domain.value
        required_types = REQUIRED_ENTITIES.get(domain, [])

        if not required_types:
            return True, ""

        entity_types = {e.type for e in intent.entities}
        has_required = bool(entity_types & set(required_types))

        if not has_required:
            logger.warning(
                "Missing required entity",
                domain=domain,
                required_any_of=required_types,
                found=list(entity_types),
            )
            return False, (
                f"domain={domain}에 필수 엔티티 없음. "
                f"{required_types} 중 최소 1개 필요, "
                f"발견: {list(entity_types) or '없음'}"
            )
        return True, ""

    def _check_consistency(self, intent: Intent, raw_result: dict[str, Any]) -> tuple[bool, str]:
        """domain-category 조합 유효성 검증

        프롬프트에서 정의한 카테고리 목록과 일치하는지 확인.
        알 수 없는 category여도 FAIL은 아님 (warning만) — LLM이 새 카테고리를 만들 수 있으므로.
        """
        domain = intent.domain.value
        valid_cats = VALID_CATEGORIES.get(domain, [])

        # category가 None이면 통과 (subcategory 없이 domain만 분류된 경우)
        category_str = raw_result.get("intent", {}).get("category")
        if not category_str:
            return True, ""

        if valid_cats and category_str not in valid_cats:
            logger.warning(
                "Unknown category for domain",
                domain=domain,
                category=category_str,
                valid_categories=valid_cats,
            )
            # 경고만 — LLM이 새 카테고리를 만들 수 있으므로 FAIL 아님
            # 단, confidence가 이미 낮으면 재분류 트리거될 수 있음

        return True, ""

    def get_retry_hint(self, reason: str, intent: Intent) -> str:
        """재분류 시 LLM에 줄 힌트 생성

        Args:
            reason: 검증 실패 이유
            intent: 기존 Intent (실패한)

        Returns:
            재분류 프롬프트에 추가할 힌트
        """
        if "confidence" in reason:
            return (
                f"이전 분류 결과의 confidence가 낮았습니다 ({intent.confidence:.2f}). "
                f"더 확실한 분류를 해주세요. domain={intent.domain.value}가 맞는지 재검토하세요."
            )
        if "필수 엔티티" in reason:
            domain = intent.domain.value
            required = REQUIRED_ENTITIES.get(domain, [])
            return (
                f"domain={domain} 요청에는 {required} 중 하나가 필요합니다. "
                f"사용자 입력에서 해당 엔티티를 다시 추출해주세요."
            )
        return "이전 분류 결과가 검증을 통과하지 못했습니다. 더 정확하게 분류해주세요."
