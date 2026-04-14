"""Domain Types — POC Tool I/O 계약

data_contract_260413.md §2 참조.
POC Tool 체인(naver_collector → format_normalizer → text_preprocessor → sentiment_analyzer → ...)이
공유하는 Pydantic 도메인 모델 정의.
"""

from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

Sentiment = Literal["positive", "neutral", "negative"]
Importance = Literal["high", "medium", "low"]


class Review(BaseModel):
    """원시 리뷰 (naver_collector 출력, format_normalizer 입력)."""

    review_id: str
    text: str
    rating: int = Field(ge=1, le=5)
    date: date
    product_name: str
    brand: str
    source: str
    category: str
    sentiment_label: Optional[str] = None
    sentiment_score: Optional[float] = None
    keywords: list[str] = Field(default_factory=list)
    likes: int = 0
    video_title: Optional[str] = None
    view_count: Optional[int] = None
    channel_name: Optional[str] = None


class NormalizedReview(BaseModel):
    """통일 스키마 리뷰 (format_normalizer 출력).

    채널별로 상이한 컬럼/값 포맷을 공통 키로 매핑한 결과.
    """

    review_id: Optional[str] = None
    text: str
    channel: str  # 정규화: naver/kakao/meta/google/youtube/coupang/oliveyoung
    rating: Optional[int] = None
    sentiment: Optional[Sentiment] = None
    date: Optional[date] = None
    keywords: list[str] = Field(default_factory=list)


class CleanedText(BaseModel):
    """클렌징된 텍스트 (text_preprocessor 출력)."""

    text_id: str
    original_text: str
    cleaned_text: str
    is_sponsored: bool = False
    is_valid: bool = True
    language: str = "ko"
    source: Optional[str] = None
    channel: Optional[str] = None
    sentiment: Optional[Sentiment] = None


class SentimentItem(BaseModel):
    text_id: str
    text: str
    sentiment: Sentiment
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class SentimentDistribution(BaseModel):
    """감성 분포 (0~100 퍼센트)."""

    positive: float = Field(ge=0.0, le=100.0)
    neutral: float = Field(ge=0.0, le=100.0)
    negative: float = Field(ge=0.0, le=100.0)
    total_count: int = Field(ge=0)

    @field_validator("negative")
    @classmethod
    def _check_sum(cls, v: float, info) -> float:
        pos = info.data.get("positive", 0.0)
        neu = info.data.get("neutral", 0.0)
        total = pos + neu + v
        # 반올림 오차 허용
        if abs(total - 100.0) > 0.5 and total != 0.0:
            raise ValueError(f"positive+neutral+negative must equal 100 (got {total})")
        return v


class KeywordItem(BaseModel):
    keyword: str
    count: int = Field(ge=0)
    rank: Optional[int] = None


class Insight(BaseModel):
    title: str
    description: str
    importance: Importance
    evidence: Optional[str] = None


class ChannelPerformance(BaseModel):
    """매체별 성과 (POC-01/06)."""

    channel: str
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    ctr: float = Field(ge=0.0)
    conversions: int = Field(ge=0)
    cvr: float = Field(ge=0.0)
    cost_krw: int = Field(ge=0)
    roas: float = Field(ge=0.0)
    cpa: int = Field(ge=0)
    revenue_krw: int = Field(ge=0)


class Creative(BaseModel):
    """광고 소재 (POC-02/05)."""

    creative_id: str
    campaign_id: str
    name: str
    channel: str
    size: str
    ctr: float
    cvr: float
    cpc: int
    roas: float
    cpa: int
    frequency: float
    running_days: int
    status: str
    fatigue: str
    headline: str
    body: str
    image_url: str
    ai_scores: dict[str, int] = Field(default_factory=dict)
    creative_type: str
    landing_url: str
    start_date: date
    fatigue_score: float
    is_fatigue: bool


__all__ = [
    "Sentiment",
    "Importance",
    "Review",
    "NormalizedReview",
    "CleanedText",
    "SentimentItem",
    "SentimentDistribution",
    "KeywordItem",
    "Insight",
    "ChannelPerformance",
    "Creative",
]
