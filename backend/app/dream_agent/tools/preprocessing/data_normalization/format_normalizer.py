"""Format Normalizer — 채널별 상이한 컬럼/값 포맷을 통일 스키마로 매핑.

POC 범위: 리뷰 도메인 (mock_data_review_trends.csv).
MVP 확장: 광고 성과(ads), 트렌드(trend) 룰셋 추가 예정.

입력: raw_reviews (list[dict]) — 원시 CSV 행
출력: normalized_reviews (list[dict]) — 통일 스키마 적용
"""

from __future__ import annotations

from typing import Any, Optional

from app.core.logging import get_logger
from app.dream_agent.models import ExecutionContext
from app.dream_agent.tools.base_tool import BaseTool
from app.dream_agent.tools.shared.helpers import (
    find_in_previous,
    normalize_channel,
    normalize_sentiment,
)

logger = get_logger(__name__)

REVIEW_FIELD_ALIASES: dict[str, list[str]] = {
    "review_id":  ["리뷰ID", "review_id", "id"],
    "text":       ["텍스트", "리뷰내용", "content", "review_text", "text"],
    "channel":    ["출처", "source", "media", "channel"],
    "rating":     ["별점", "rating", "score"],
    "sentiment":  ["감성", "sentiment"],
    "date":       ["작성일", "date", "created_at"],
    "keywords":   ["주요키워드", "키워드", "keywords"],
}


class FormatNormalizer(BaseTool):
    """채널별 원시 레코드를 통일 스키마(NormalizedReview)로 매핑."""

    async def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
    ) -> dict[str, Any]:
        merged = self.merge_params(params)
        raw_domain = merged.get("domain", "review")

        # 도메인 별칭 정규화 (한글↔영문 등 LLM이 생성한 값 수용)
        DOMAIN_ALIASES = {
            "review": "review", "리뷰": "review", "reviews": "review",
            "ads": "ads", "광고": "ads", "advertising": "ads",
            "trend": "trend", "트렌드": "trend", "trends": "trend",
        }
        domain = DOMAIN_ALIASES.get(str(raw_domain).strip().lower(), "review")

        if domain != "review":
            # POC에서는 review 도메인만 지원
            logger.warning("format_normalizer: unsupported domain (falling back to review)", domain=raw_domain)

        raw = find_in_previous(context.previous_results, "raw_reviews") or []

        normalized = [self._map_review(row) for row in raw]

        logger.info(
            "format_normalizer completed",
            domain=domain,
            input=len(raw),
            output=len(normalized),
        )

        return {
            "normalized_reviews": normalized,
            "count": len(normalized),
            "schema_version": "review.v1",
            "domain": domain,
        }

    @staticmethod
    def _pick(row: dict, aliases: list[str]) -> Optional[Any]:
        """alias 리스트에서 먼저 발견되는 값 반환 (null 제외)."""
        for key in aliases:
            if key in row and row[key] is not None:
                val = row[key]
                # pandas NaN 대응
                try:
                    import math
                    if isinstance(val, float) and math.isnan(val):
                        continue
                except Exception:
                    pass
                return val
        return None

    def _map_review(self, row: dict) -> dict:
        item: dict[str, Any] = {}
        for target, aliases in REVIEW_FIELD_ALIASES.items():
            item[target] = self._pick(row, aliases)

        # 값 표준화
        item["channel"] = normalize_channel(item.get("channel"))
        item["sentiment"] = normalize_sentiment(item.get("sentiment"))

        if item.get("rating") is not None:
            try:
                item["rating"] = int(item["rating"])
            except (ValueError, TypeError):
                item["rating"] = None

        # 키워드: "보습력,촉촉" → ["보습력", "촉촉"]
        kw = item.get("keywords")
        if isinstance(kw, str):
            item["keywords"] = [k.strip() for k in kw.split(",") if k.strip()]
        elif kw is None:
            item["keywords"] = []

        # 날짜: ISO 문자열로 유지
        if item.get("date") is not None:
            item["date"] = str(item["date"])

        return item
