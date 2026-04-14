"""Naver Collector — 네이버 리뷰 수집 (POC: mock CSV 로드).

입력: brand, period, limit
출력: raw_reviews (list[dict]) — 원시 CSV 행 그대로. 컬럼 정규화는 format_normalizer가 담당.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pandas as pd

from app.core.logging import get_logger
from app.dream_agent.models import ExecutionContext
from app.dream_agent.tools.base_tool import BaseTool
from app.dream_agent.tools.shared.helpers import load_mock_csv

logger = get_logger(__name__)

MOCK_FILE = "mock_data_review_trends.csv"
NAVER_SOURCE_PREFIX = "naver"  # naver_blog / naver_shopping / naver_cafe


class NaverCollector(BaseTool):
    """네이버 리뷰 수집 Tool (POC 구현)."""

    async def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
    ) -> dict[str, Any]:
        merged = self.merge_params(params)
        brand = merged["brand"]
        period = merged.get("period", "30d")
        limit = int(merged.get("limit", 100))

        df = load_mock_csv(MOCK_FILE).copy()

        # 1. 브랜드 필터
        if "브랜드" in df.columns:
            df = df[df["브랜드"].astype(str).str.contains(brand, na=False)]

        # 2. 네이버 채널만 (출처가 naver_* 로 시작)
        if "출처" in df.columns:
            df = df[df["출처"].astype(str).str.startswith(NAVER_SOURCE_PREFIX)]

        # 3. 기간 필터
        df = self._filter_by_period(df, period)

        # 4. 제한
        df = df.head(limit)

        reviews = df.to_dict(orient="records")

        logger.info(
            "naver_collector completed",
            brand=brand,
            period=period,
            count=len(reviews),
        )

        return {
            "raw_reviews": reviews,
            "count": len(reviews),
            "brand": brand,
            "source": "naver",
            "period": period,
        }

    @staticmethod
    def _filter_by_period(df, period: str):
        """작성일 컬럼 기준으로 기간 필터 적용."""
        if period == "all" or "작성일" not in df.columns:
            return df

        days_map = {"7d": 7, "30d": 30, "90d": 90}
        days = days_map.get(period)
        if days is None:
            return df

        dates = pd.to_datetime(df["작성일"], errors="coerce")
        latest = dates.max()
        if pd.isna(latest):
            return df
        cutoff = latest - timedelta(days=days)
        return df[dates >= cutoff]
