"""StructuredQuery — Cognitive 레이어 산출물

4-Layer 아키텍처의 핵심 계약:
  user_input (자연어) → [Cognitive] → StructuredQuery → [Planning] → Todo[]

Reference: docs/.claude/4layer_system/system_architecture.md
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ────────────────────────────────────────────────────────────────
# Enums
# ────────────────────────────────────────────────────────────────

class TaskType(str, Enum):
    """유한 작업 어휘 — Planning이 Tool 매핑 키로 사용"""

    # 데이터
    DATA_COLLECTION       = "data_collection"
    DATA_PREPROCESSING    = "data_preprocessing"

    # 분석
    SENTIMENT_ANALYSIS    = "sentiment_analysis"
    KEYWORD_EXTRACTION    = "keyword_extraction"
    TREND_ANALYSIS        = "trend_analysis"
    COMPETITOR_COMPARISON = "competitor_comparison"
    CAUSAL_ANALYSIS       = "causal_analysis"

    # 산출물
    INSIGHT_GENERATION    = "insight_generation"
    REPORT_GENERATION     = "report_generation"
    SUMMARY_GENERATION    = "summary_generation"

    # 크리에이티브
    IMAGE_GENERATION      = "image_generation"
    IMAGE_EDITING         = "image_editing"          # 리사이징/썸네일
    VIDEO_STORYBOARD      = "video_storyboard"
    COPY_GENERATION       = "copy_generation"        # 슬로건/카피
    MATERIAL_VARIATION    = "material_variation"

    # 운영
    BUDGET_OPTIMIZATION   = "budget_optimization"

    # 조회형
    FACTUAL_LOOKUP        = "factual_lookup"


class GoalType(str, Enum):
    """응답의 최종 형태"""
    ANSWER   = "answer"      # 짧은 답변 (brief)
    METRIC   = "metric"      # 숫자/비율 조회
    INSIGHT  = "insight"     # 통찰/권고
    REPORT   = "report"      # 상세 보고서
    CREATIVE = "creative"    # 이미지/영상/카피
    MIXED    = "mixed"       # 여러 형태 복합


class OutputFormat(str, Enum):
    """출력 매체"""
    TEXT  = "text"
    PDF   = "pdf"
    IMAGE = "image"
    CHART = "chart"
    VIDEO = "video"
    MIXED = "mixed"


class Depth(str, Enum):
    """요청 깊이 — Planning이 Tool 체인 길이 결정에 사용"""
    BRIEF    = "brief"       # 최소 Tool (예: "감성 어때?")
    STANDARD = "standard"    # 기본 체인
    DETAILED = "detailed"    # 풀 체인 + 보고서


class Source(str, Enum):
    """데이터 소스"""
    NAVER       = "naver"
    YOUTUBE     = "youtube"
    COUPANG     = "coupang"
    OLIVEYOUNG  = "oliveyoung"
    TIKTOK      = "tiktok"
    AMAZON      = "amazon"
    GOOGLE      = "google"
    MULTI       = "multi"
    UNKNOWN     = "unknown"


# ────────────────────────────────────────────────────────────────
# Sub-structures
# ────────────────────────────────────────────────────────────────

class Period(BaseModel):
    """시간 범위"""
    raw: str                          # 원문 ("지난 3개월", "7일")
    start: Optional[str] = None       # ISO date
    end: Optional[str] = None         # ISO date
    window: Optional[str] = None      # 정규화: "3months", "7days"


class Targets(BaseModel):
    """대상 — '무엇에 대해'"""
    brand: Optional[str] = None
    product: Optional[str] = None
    competitors: list[str] = Field(default_factory=list)
    source: Source = Source.UNKNOWN
    period: Optional[Period] = None
    keywords: list[str] = Field(default_factory=list)
    extra_filters: dict = Field(default_factory=dict)


class Goal(BaseModel):
    """목적 — '왜 / 어떤 결과'"""
    type: GoalType
    output_format: OutputFormat
    depth: Depth = Depth.STANDARD
    audience: Optional[str] = None    # "마케팅 팀장" 등 (선택)


class Task(BaseModel):
    """sub-intent (작업 단위)"""
    id: TaskType
    priority: int = 1                 # 1=최우선
    params_override: dict = Field(default_factory=dict)


class Ambiguity(BaseModel):
    """모호성 판정"""
    is_ambiguous: bool = False
    severity: str = "none"            # none | low | medium | high
    reasons: list[str] = Field(default_factory=list)
    clarification_question: Optional[str] = None


class QueryMeta(BaseModel):
    """검증/추적 메타데이터"""
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    ambiguity: Ambiguity = Field(default_factory=Ambiguity)
    missing: list[str] = Field(default_factory=list)   # 비어있는 필수 필드
    raw_input: str = ""
    language: str = "ko"
    original_domain: Optional[str] = None              # legacy 호환 (analysis/content/...)


# ────────────────────────────────────────────────────────────────
# Root
# ────────────────────────────────────────────────────────────────

class StructuredQuery(BaseModel):
    """Cognitive 레이어 산출물 — 시스템의 핵심 계약

    Planning은 이 객체만 받으면 Tool 매핑을 할 수 있어야 한다.
    """
    model_config = ConfigDict(frozen=False)  # 멀티턴 상속 시 복사·수정 위해 mutable

    targets: Targets
    goal: Goal
    tasks: list[Task] = Field(default_factory=list)
    meta: QueryMeta
