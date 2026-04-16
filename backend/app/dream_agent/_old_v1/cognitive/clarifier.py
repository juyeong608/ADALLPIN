"""Ambiguity Detector & Clarifier

모호성 탐지 및 명확화 질문 생성

V3 변경:
- 규칙 3개 → 7개 확장 (필수 엔티티, 도메인별 규칙 추가)
- 퍼포먼스 마케팅 도메인 특화 질문
- 선택지 확장 (channel, analysis type 등)
"""

from typing import Any, Optional

from app.core.logging import get_logger
from app.dream_agent.models import Intent

logger = get_logger(__name__)


def _get_entity_types(result: dict[str, Any]) -> set[str]:
    """LLM 원본 응답에서 엔티티 타입 집합 추출"""
    return {e.get("type") for e in result.get("entities", [])}


class AmbiguityDetector:
    """모호성 탐지기

    규칙 우선순위: LLM 자체 감지 > high > medium > low
    """

    AMBIGUITY_RULES = {
        # --- 기존 (V2) ---
        "no_entities": {
            "condition": lambda intent, result: len(result.get("entities", [])) == 0,
            "severity": "high",
            "default_question": "분석 대상(브랜드, 제품명 등)을 알려주세요.",
        },
        "low_confidence": {
            "condition": lambda intent, result: (
                result.get("intent", {}).get("confidence", 1.0) < 0.7
            ),
            "severity": "medium",
            "default_question": "요청을 좀 더 구체적으로 설명해주시겠어요?",
        },

        # --- 신규 (V3) — 도메인별 필수 엔티티 ---
        "analysis_no_target": {
            "condition": lambda intent, result: (
                result.get("intent", {}).get("domain") == "analysis"
                and not _get_entity_types(result) & {"brand", "product", "keyword"}
            ),
            "severity": "high",
            "default_question": "어떤 브랜드/제품/키워드를 분석할까요?",
        },
        "content_no_brand": {
            "condition": lambda intent, result: (
                result.get("intent", {}).get("domain") == "content"
                and "brand" not in _get_entity_types(result)
            ),
            "severity": "high",
            "default_question": "어떤 브랜드의 소재/리포트를 만들까요?",
        },
        "operation_no_channel": {
            "condition": lambda intent, result: (
                result.get("intent", {}).get("domain") == "operation"
                and not _get_entity_types(result) & {"channel", "brand"}
            ),
            "severity": "medium",
            "default_question": "어떤 매체(네이버/메타/카카오/구글)에 대한 작업인가요?",
        },
        "missing_source": {
            "condition": lambda intent, result: (
                result.get("intent", {}).get("category") == "review_analysis"
                and "source" not in _get_entity_types(result)
            ),
            "severity": "low",
            "default_question": "어떤 플랫폼(아마존, 올리브영, 네이버 등)에서 데이터를 수집할까요?",
        },
        "missing_time_period": {
            "condition": lambda intent, result: (
                result.get("intent", {}).get("category") in (
                    "performance_analysis", "kpi_analysis", "trend_analysis"
                )
                and "time_period" not in _get_entity_types(result)
            ),
            "severity": "low",
            "default_question": "분석 기간을 알려주세요 (예: 최근 7일, 이번 달, 최근 3개월).",
        },
    }

    def detect(self, intent: Intent, raw_result: dict[str, Any]) -> dict[str, Any]:
        """모호성 탐지

        Args:
            intent: 분류된 의도
            raw_result: LLM 원본 응답

        Returns:
            {
                "is_ambiguous": bool,
                "ambiguity_types": list[str],
                "severity": str,
                "clarification_question": str
            }
        """
        # LLM이 이미 모호성을 감지한 경우 (최우선)
        if raw_result.get("requires_clarification"):
            return {
                "is_ambiguous": True,
                "ambiguity_types": ["llm_detected"],
                "severity": "high",
                "clarification_question": raw_result.get("clarification_question", ""),
            }

        # 규칙 기반 추가 탐지
        detected = []
        severity_order = {"low": 0, "medium": 1, "high": 2}
        max_severity = "low"

        for rule_name, rule in self.AMBIGUITY_RULES.items():
            try:
                if rule["condition"](intent, raw_result):
                    detected.append(rule_name)
                    if severity_order[rule["severity"]] > severity_order[max_severity]:
                        max_severity = rule["severity"]
            except Exception as e:
                logger.warning("Ambiguity rule error", rule=rule_name, error=str(e))

        if detected:
            primary_rule = max(
                detected,
                key=lambda r: severity_order[self.AMBIGUITY_RULES[r]["severity"]],
            )
            question = self.AMBIGUITY_RULES[primary_rule]["default_question"]

            logger.info(
                "Ambiguity detected",
                rules=detected,
                severity=max_severity,
                primary_rule=primary_rule,
            )

            return {
                "is_ambiguous": True,
                "ambiguity_types": detected,
                "severity": max_severity,
                "clarification_question": question,
            }

        return {
            "is_ambiguous": False,
            "ambiguity_types": [],
            "severity": "none",
            "clarification_question": None,
        }


class Clarifier:
    """명확화 질문 생성기"""

    def __init__(self):
        self.detector = AmbiguityDetector()

    def needs_clarification(
        self,
        intent: Intent,
        raw_result: dict[str, Any],
    ) -> bool:
        """명확화 필요 여부 확인

        severity "medium" 이상이면 명확화 필요.
        "low"는 기본값으로 진행 가능 (정보가 부족하지만 실행은 가능).
        """
        result = self.detector.detect(intent, raw_result)
        return result["is_ambiguous"] and result["severity"] in ("medium", "high")

    def get_clarification_question(
        self,
        intent: Intent,
        raw_result: dict[str, Any],
    ) -> Optional[str]:
        """명확화 질문 가져오기"""
        result = self.detector.detect(intent, raw_result)
        if not result["is_ambiguous"]:
            return None
        return result["clarification_question"]

    def generate_options(
        self,
        intent: Intent,
        ambiguity_type: str,
    ) -> list[str]:
        """선택지 생성 (HITL용)

        Args:
            intent: 분류된 의도
            ambiguity_type: 모호성 타입

        Returns:
            선택지 리스트 (빈 리스트 = 자유 입력)
        """
        options_map = {
            # 자유 입력
            "no_entities": [],
            "low_confidence": [],
            "llm_detected": [],
            # 선택지 제공
            "missing_source": ["아마존", "올리브영", "네이버", "유튜브", "틱톡", "전체"],
            "operation_no_channel": ["네이버 SA", "메타", "카카오", "구글", "전체"],
            "analysis_no_target": [],  # 브랜드/제품은 자유 입력
            "content_no_brand": [],
            "missing_time_period": ["최근 7일", "최근 30일", "최근 3개월", "이번 달"],
        }
        return options_map.get(ambiguity_type, [])
