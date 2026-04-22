# Data Models Specification — ADALLPIN POC

**Version**: 2.0.1 | **Date**: 2026-04-22 | **Status**: Active — POC (v2 architecture)
**기준 코드**: `backend/app/dream_agent/` (Sprint 0~13 Foundation 반영)

> **v2.0 Breaking Change**: v1.3까지는 "Intent 기반 4-Layer" 아키텍처였으나, Sprint 6~13을 거치며 코드가 **"StructuredQuery 기반 v2 아키텍처"**로 전환되었다. 본 문서는 **현재 코드와 1:1 매핑**을 목표로 전면 재작성된 버전이다.
>
> v1 레거시 정의(Intent, CognitiveOutput, Category 15종, cognitive_result/planning_result/execution_results/response_result 필드, create_initial_state 헬퍼)는 삭제되었다. 과거 기록은 Change Log 및 Git 히스토리(v1.3 이하)를 참고.

> **POC 범위**: collection_agent, preprocessing_agent, analysis_agent, report_agent, pdf_agent, image_creation_agent, video_creation_agent, 공유 Tool
> **제외**: fallback, fail 재시도, 실시간 모니터링 (anomaly_detector), SWARM 런타임 실행

---

## 목차

1. [Overview](#1-overview)
2. [Core Enums](#2-core-enums)
3. [Agent & Tool 정의](#3-agent--tool-정의)
4. [Chat Session & Memory Models](#4-chat-session--memory-models)
5. [StructuredQuery (Cognitive 출력)](#5-structuredquery-cognitive-출력)
6. [Todo Models](#6-todo-models)
7. [Plan Models (Planning 출력)](#7-plan-models-planning-출력)
8. [Execution Models](#8-execution-models)
9. [Step Preview Models](#9-step-preview-models)
10. [Response Models](#10-response-models)
11. [HITL Models](#11-hitl-models)
12. [AgentState](#12-agentstate)
13. [Reducers](#13-reducers)
14. [Validation Rules](#14-validation-rules)

---

## 1. Overview

ADALLPIN POC의 AI 에이전트 파이프라인 데이터 모델을 정의합니다. 본 문서의 모델은 **`backend/app/dream_agent/` 하위의 실제 Pydantic/TypedDict 구현과 1:1 매핑**됩니다.

### 1.1 v2 아키텍처 요약

```
사용자 자연어 입력
  │
  ▼
Cognitive Layer  ── cognitive_stage() ──→ StructuredQuery
  │                                        (targets/goal/tasks/meta)
  ▼
Planning Layer   ── planning_stage() ──→ Plan
  │                                        (todos/dependency_graph/mermaid_diagram)
  ▼
Execution Layer  ── execution_stage() ──→ ExecutionResult
  │                  (PM: hitl_manager)   (todos/phase_timings/overall_status)
  │                  (Phase 병렬 실행)
  ▼
Response Layer   ── response_stage()  ──→ ResponsePayload
                                           (format/text/attachments/next_actions)
```

### 1.2 네이밍 규칙

- `session_id` = LangGraph Checkpointer `thread_id` — 현재 단일 쿼리 단위. Sprint 13 이후 `conversation_id`/`turn_id`로 분리 예정.
- `user_id` = WebSocket 멀티플렉싱 키. 기본값 `"demo"` (`Settings.DEFAULT_USER_ID`).

### 1.3 POC vs Full 차이점

| 항목 | Full (v3.2) | POC (v2) |
|------|-------------|-----|
| Agent/Tool | 추상 AdallpinTool 9종 | **7 Team/Agent** + Tool 카탈로그 (`tools/catalog/`) |
| Fallback | 있음 | **없음** |
| Fail 재시도 | in_progress 내부 retry | **없음 — 즉시 failed (final), halt** |
| 실시간 모니터링 | anomaly_detector 24h | **없음** |
| 대화 | 세션 1개 | **멀티 쿼리 (user_id 기반 멀티플렉싱)**. 채팅방 CRUD는 ⚠️ Sprint 15 예정 |
| 메모리 | trace only | ⚠️ **단기/장기 메모리 모델은 계획, Sprint 15 예정** |
| 중간 미리보기 | 없음 | **Phase 단위 progress 이벤트** (step_preview 상세는 ⚠️ Sprint 15 예정) |
| WebSocket | 세션당 2개 | **AE당 2개 (`/ws/agent` + `/ws/hitl`) 고정 (멀티플렉싱)** |
| ExecutionStrategy | 5종 | **SINGLE/SEQUENTIAL/PARALLEL/FAN_OUT/CYCLIC/SWARM** (SWARM은 실행 아님, SEQUENTIAL 폴백) |

---

## 2. Core Enums

v2 코드의 모든 enum은 `backend/app/dream_agent/models/enums.py` 또는 `schemas/structured_query.py` 등에 정의되어 있다. 아래 목록은 코드와 1:1 매핑된다.

### 2.1 Team 카탈로그

> ⚠️ **Python `PocAgent` enum은 존재하지 않는다.**
> Team/Agent 메타는 YAML 카탈로그가 단일 소스다.
> 위치: `backend/app/dream_agent/planning/catalog/team_catalog.yaml`.

```
3팀 구조:
  analysis_team        — collection_agent / preprocessing_agent / analysis_agent /
                          report_agent / pdf_agent (순차 파이프라인)
  creative_team        — image_agent / video_agent / copy_agent / material_agent
                          (병렬/분기)
  operations_team      — ⚠️ MVP+ 예정 (budget_agent / targeting_agent / scheduling_agent)
```

Agent 인스턴스는 서버 부팅 시 `AgentPool`이 team_catalog.yaml을 읽어 Eager Init한다 (`backend/app/dream_agent/execution/agent_pool.py`).

### 2.2 TaskType (17종)

```python
# backend/app/dream_agent/schemas/structured_query.py
class TaskType(str, Enum):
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
    IMAGE_EDITING         = "image_editing"
    VIDEO_STORYBOARD      = "video_storyboard"
    COPY_GENERATION       = "copy_generation"
    MATERIAL_VARIATION    = "material_variation"
    # 운영
    BUDGET_OPTIMIZATION   = "budget_optimization"
    # 조회형
    FACTUAL_LOOKUP        = "factual_lookup"
```

> Planning 3-stage 프롬프트(`planning_stage1_team.yaml` 등)가 이 enum 값을 기준으로 Team/Agent/Tool 매핑을 수행한다.

### 2.3 GoalType / OutputFormat / Depth

```python
class GoalType(str, Enum):
    ANSWER   = "answer"
    METRIC   = "metric"
    INSIGHT  = "insight"
    REPORT   = "report"
    CREATIVE = "creative"
    MIXED    = "mixed"

class OutputFormat(str, Enum):
    TEXT  = "text"
    PDF   = "pdf"
    IMAGE = "image"
    CHART = "chart"
    VIDEO = "video"
    MIXED = "mixed"

class Depth(str, Enum):
    BRIEF    = "brief"
    STANDARD = "standard"
    DETAILED = "detailed"
```

### 2.4 Source

```python
class Source(str, Enum):
    NAVER       = "naver"
    YOUTUBE     = "youtube"
    COUPANG     = "coupang"
    OLIVEYOUNG  = "oliveyoung"
    TIKTOK      = "tiktok"
    AMAZON      = "amazon"
    GOOGLE      = "google"
    MULTI       = "multi"
    UNKNOWN     = "unknown"
```

### 2.5 ExecutionStrategy

```python
# backend/app/dream_agent/models/enums.py
class ExecutionStrategy(str, Enum):
    SINGLE      = "single"       # Todo 1개
    SEQUENTIAL  = "sequential"   # 직렬 의존 체인
    PARALLEL    = "parallel"     # 서로 다른 Tool 동시 실행
    FAN_OUT     = "fan_out"      # 같은 Tool을 N개 파라미터로 동시
    CYCLIC      = "cyclic"       # 반복 (품질 기준 충족까지) — ⚠️ MVP 예정
    SWARM       = "swarm"        # ⚠️ 의사결정 실험 도구 (런타임 실행 아님, MVP 제거 예정)
```

> **전략은 Plan에 저장되지 않는다.** Execution Layer가 매 Phase마다 `build_phases()`로 DAG를 분석하고, `asyncio.gather()`로 병렬 실행한다. SWARM은 Execution이 만나면 **SEQUENTIAL 폴백 + 경고 trace** 기록.

### 2.6 TodoStatus — 2곳에 분리 정의

v2 코드는 **TodoStatus를 2곳에 서로 다른 범위로 정의**한다. 용도별로 구분해 사용한다.

**(a) TodoItem 상태 전환용 (8종)** — 가장 넓은 상태 기계
```python
# backend/app/dream_agent/models/enums.py
class TodoStatus(str, Enum):
    PENDING        = "pending"
    IN_PROGRESS    = "in_progress"
    COMPLETED      = "completed"
    FAILED         = "failed"
    BLOCKED        = "blocked"
    SKIPPED        = "skipped"
    NEEDS_APPROVAL = "needs_approval"
    CANCELLED      = "cancelled"
```
`models/todo.py`의 `TodoItem.status`와 `VALID_TRANSITIONS`(§6.3)가 이 8종을 사용한다.

**(b) TodoResult 반환용 (5종)** — Execution이 실제로 emit하는 최종 상태
```python
# backend/app/dream_agent/schemas/execution_result.py
class TodoStatus(str, Enum):
    PENDING     = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED   = "completed"
    FAILED      = "failed"        # final — 재시도 없음, halt
    SKIPPED     = "skipped"
```
`TodoResult.status`와 `ExecutionResult.overall_status`가 이 5종을 사용한다. `BLOCKED`/`NEEDS_APPROVAL`/`CANCELLED`는 TodoItem 내부 전환용이며 Execution 반환에는 나타나지 않는다.

### 2.7 PlanStatus

```python
# backend/app/dream_agent/models/enums.py
class PlanStatus(str, Enum):
    DRAFT            = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED         = "approved"
    EXECUTING        = "executing"
    PAUSED           = "paused"
    COMPLETED        = "completed"
    FAILED           = "failed"
    CANCELLED        = "cancelled"
```

### 2.7a SessionStatus

```python
# backend/app/dream_agent/models/enums.py
class SessionStatus(str, Enum):
    CREATED       = "created"
    RUNNING       = "running"
    PAUSED        = "paused"
    HITL_WAITING  = "hitl_waiting"
    COMPLETED     = "completed"
    FAILED        = "failed"
    CANCELLED     = "cancelled"
    EXPIRED       = "expired"
```

> Sprint 15 Memory/Session 도입 시 ChatSession 상태로 사용 예정.

### 2.7b IntentDomain / IntentCategory — v1 잔재 enum (런타임 미사용)

```python
# backend/app/dream_agent/models/enums.py
class IntentDomain(str, Enum):     # 4종: analysis / content / operation / inquiry
class IntentCategory(str, Enum):   # 12종: sentiment/keyword/trend/competitor/
                                    # report/video/ad/sales/inventory/dashboard/general/faq
```

> v2 Cognitive는 `StructuredQuery.goal.type`(GoalType)과 `tasks[].id`(TaskType)를 사용하며, 위 두 enum은 **v1 잔재로 enums.py에 남아있으나 v2 pipeline에서는 사용되지 않는다**. 삭제는 별도 리팩터 이슈.

### 2.7c ToolCategory / ToolParameterType

```python
# backend/app/dream_agent/models/enums.py
class ToolCategory(str, Enum):
    DATA = "data"
    ANALYSIS = "analysis"
    CONTENT = "content"
    OPS = "ops"

class ToolParameterType(str, Enum):
    STRING  = "string"
    INTEGER = "integer"
    FLOAT   = "float"
    BOOLEAN = "boolean"
    ARRAY   = "array"
    OBJECT  = "object"
```

`ToolSpec.parameters`의 타입 지정과 `ToolRegistry.get_by_category()`에 사용된다.

### 2.8 HITL 관련

**HITLRequestType** — `HITLManager.create_request()`가 사용하는 요청 타입 enum.

```python
# backend/app/dream_agent/models/enums.py
class HITLRequestType(str, Enum):
    PLAN_REVIEW    = "plan_review"
    APPROVAL       = "approval"
    CLARIFICATION  = "clarification"
    INPUT          = "input"
```

> **enum vs interrupt payload type 구분 (중요)**:
> - 위 enum은 `HITLRequest.request_type` 필드에 저장되는 **요청 분류**다.
> - LangGraph `interrupt()` payload의 `type` 필드는 별도로 **문자열**이며, 현재 코드가 실제로 emit하는 건 **`"plan_review"`와 `"execution_pause"` 2종**이다 (§11.3 참조).
> - `"execution_pause"`는 HITLRequestType enum에 포함되지 않는다 — interrupt payload 전용 문자열. Phase 사이 Execution 일시정지를 표현하기 위해 `get_progress_snapshot()`과 함께 사용된다.
> - `APPROVAL`/`CLARIFICATION`/`INPUT` enum은 정의되어 있으나, **interrupt payload로는 아직 사용되지 않는다** (⚠️ Sprint 14에서 interrupt payload 확장 예정).

**HITLPriority** — 현재 코드에는 별도 enum 없이 문자열로 사용. 아래는 계획상 값.

```python
class HITLPriority(str, Enum):
    URGENT = "urgent"
    HIGH   = "high"
    MEDIUM = "medium"
    LOW    = "low"
```

---

## 3. Agent & Tool 정의

### 3.1 ToolSpec

```python
# backend/app/dream_agent/tools/base_tool.py (또는 registry.py)
class ToolSpec(BaseModel):
    name: str                 # catalog YAML 파일명과 일치
    agent: str                # Team 카탈로그의 agent 이름
    tool_type: str            # "tool" | "subgraph"
    group: str                # "수집"/"전처리"/"ML"/"LLM"/"보고서"/"이미지" 등
    description: str
    parameters: list[dict] = Field(default_factory=list)
    timeout_sec: int = 300
    status: str = "implemented"  # "implemented" | "stub"
    produces: dict = Field(default_factory=dict)  # 다음 Tool이 받을 키
```

### 3.2 현재 구현된 Tool (Sprint 0~9) — 카탈로그 8종 + 스키마 1건

실제 `backend/app/dream_agent/tools/catalog/` 하위 YAML 파일. 각 Tool의 Python 구현은 `catalog/` 경로와 동일한 상대 경로의 `tools/` 디렉터리에 위치한다.

| Tool | Agent | Status | 카탈로그 YAML |
|------|-------|--------|-------|
| `naver_collector` | collection_agent | ✅ implemented | `tools/catalog/collection/naver_collector.yaml` |
| `format_normalizer` | preprocessing_agent | ✅ implemented | `tools/catalog/preprocessing/data_normalization/format_normalizer.yaml` |
| `text_preprocessor` | preprocessing_agent | ✅ implemented | `tools/catalog/preprocessing/text_cleaning/text_preprocessor.yaml` |
| `sentiment_analyzer` | analysis_agent | ✅ implemented | `tools/catalog/analysis/ml/sentiment_analyzer.yaml` |
| `keyword_extractor` | analysis_agent | ✅ implemented | `tools/catalog/analysis/ml/keyword_extractor.yaml` |
| `insight_extractor` | analysis_agent | ✅ implemented | `tools/catalog/analysis/llm/insight_extractor.yaml` |
| `report_writer` | report_agent | ✅ implemented | `tools/catalog/report/report_writer.yaml` |
| `summary_generator` | (shared) | ✅ implemented | `tools/catalog/shared/summary_generator.yaml` |

> 추가로 `tools/catalog/_schema.yaml` (카탈로그 메타 스키마) 1건이 있다.
> `summary_generator`는 분석 요약/보고서 요약 양쪽에서 사용되므로 `shared/` 아래에 배치되었다.

> ⚠️ **미구현(stub) Tool**: `youtube_collector`, `coupang_collector`, `oliveyoung_collector`, `naver_ads_collector`, `meta_ads_collector`, `pdf_renderer`, `chart_generator`, `template_selector`, `image_generator`, `storyboard_creator`, `video_image_generator`, `slogan_writer`, `copy_generator`, `material_modifier`, `image_resizer`, `thumbnail_creator`, `format_converter`, `brand_guideline_analyzer`, `brand_safety_checker`, `trend_analyzer`, `competitor_comparator`, `kpi_anomaly_detector`, `ml_analysis_reporter`, `insight_synthesizer`, `report_section_planner` 등.
> 이들은 Execution이 `mock_tools.mock_result(tool_name, params)`를 호출하여 더미 결과를 반환한다(Plan 체인 구조 검증 목적). **Sprint 10~ POC 시연에서 필요한 순서로 실구현 확장 예정.**

### 3.3 ToolRegistry 인터페이스

```python
# backend/app/dream_agent/tools/registry.py
registry = get_registry()   # 싱글톤

registry.load()                              # catalog/ 재귀 스캔
registry.get(name) -> ToolSpec | None        # 이름으로 조회
registry.get_all() -> list[ToolSpec]         # 전체 Tool
registry.get_by_category(cat) -> list[ToolSpec]   # ToolCategory enum 기반
registry.get_names() -> list[str]            # 전체 Tool 이름만
registry.exists(name) -> bool                # 존재 여부
registry.get_for_domain(domain) -> list[ToolSpec]  # 도메인 필터
registry.import_tool(name) -> type           # 동적 import (ToolSpec.name → Python 클래스)
```

### 3.4 Tool I/O Pydantic 도메인 타입 (`models/domain.py`)

8개 실구현 Tool의 I/O 계약. 각 Tool은 아래 타입을 입출력으로 받고 넘긴다. 아래 스키마는 `backend/app/dream_agent/models/domain.py`와 **1:1** 매핑된다.

```python
# backend/app/dream_agent/models/domain.py

from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

Sentiment  = Literal["positive", "neutral", "negative"]
Importance = Literal["high", "medium", "low"]

class Review(BaseModel):
    """원시 리뷰 — naver_collector 출력"""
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
    """통일 스키마 리뷰 — format_normalizer 출력.
    채널별로 상이한 컬럼/값 포맷을 공통 키로 매핑한 결과."""
    review_id: Optional[str] = None
    text: str
    channel: str                       # naver/kakao/meta/google/youtube/coupang/oliveyoung
    rating: Optional[int] = None
    sentiment: Optional[Sentiment] = None
    date: Optional[date] = None
    keywords: list[str] = Field(default_factory=list)

class CleanedText(BaseModel):
    """클렌징된 텍스트 — text_preprocessor 출력"""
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
    """개별 감성 분석 결과"""
    text_id: str
    text: str
    sentiment: Sentiment
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)

class SentimentDistribution(BaseModel):
    """감성 분포 퍼센트 (0~100) — 합계 100 검증 (field_validator)"""
    positive: float = Field(ge=0.0, le=100.0)
    neutral:  float = Field(ge=0.0, le=100.0)
    negative: float = Field(ge=0.0, le=100.0)
    total_count: int = Field(ge=0)

class KeywordItem(BaseModel):
    keyword: str
    count: int = Field(ge=0)          # 코드는 count (frequency 아님)
    rank: Optional[int] = None

class Insight(BaseModel):
    title: str
    description: str
    importance: Importance
    evidence: Optional[str] = None    # 코드는 단일 Optional[str]

class ChannelPerformance(BaseModel):
    """매체별 성과 (POC-01/06)"""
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
    """광고 소재 (POC-02/05)"""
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
```

> 필드 일부가 Optional로 되어 있는 경우: `NormalizedReview.review_id`, `CleanedText.source/channel/sentiment`, `SentimentItem.confidence`, `KeywordItem.rank`, `Insight.evidence`는 모두 Optional이다 (Tool이 입력에 따라 채우지 못할 수 있음).

### 3.5 Tool → 도메인 타입 매핑

| Tool | 입력 타입 | 출력 타입 |
|------|---------|---------|
| `naver_collector` | (params) | `list[Review]` |
| `format_normalizer` | `list[Review]` | `list[NormalizedReview]` |
| `text_preprocessor` | `list[NormalizedReview]` | `list[CleanedText]` |
| `sentiment_analyzer` | `list[CleanedText]` | `{items: list[SentimentItem], distribution: SentimentDistribution}` |
| `keyword_extractor` | `list[CleanedText]` | `list[KeywordItem]` |
| `insight_extractor` | `dict` (분석 결과) | `list[Insight]` |
| `summary_generator` | `dict` | `str` (1문장 요약) |
| `report_writer` | `dict` (insights + perf) | `str` (보고서 텍스트) |

---

## 4. Chat Session & Memory Models

> ⚠️ **Sprint 15 예정 — 현재 코드에는 미구현**.
> 현재 POC는 **단일 쿼리(turn) 단위로만 LangGraph Checkpointer `thread_id`**를 사용하고, 채팅방/대화 이력/장기 기억 저장은 **Sprint 15에서 도입 예정**이다. 본 섹션은 **계획된 스키마**를 정의한다.

### 4.1 ChatSession (Sprint 15)

```python
class ChatSession(BaseModel):
    """채팅방 — user_id당 N개 예정"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    client_id: Optional[str] = None
    title: str = ""
    status: str = "created"     # created | running | paused | completed | cancelled
    created_at: datetime
    last_active_at: datetime
```

### 4.2 ChatMessage (Sprint 15)

```python
class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str        # Sprint 13 Session/Thread 재설계 기준
    turn_id: str
    role: str                   # user | assistant | system
    content: str
    metadata: dict = Field(default_factory=dict)
    created_at: datetime
```

### 4.3 SessionMemory / LongTermMemory (Sprint 15)

```python
class SessionMemory(BaseModel):
    """단기 메모리 — 대화 진행 중 컨텍스트"""
    conversation_id: str
    messages: list[dict] = Field(default_factory=list)
    context: dict = Field(default_factory=dict)
    intermediate_results: dict = Field(default_factory=dict)
    max_messages: int = 50

class LongTermMemory(BaseModel):
    """장기 기억 — 대화 완료 후 LLM 요약으로 압축"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    client_id: Optional[str] = None
    source_conversation_id: str
    summary: str
    key_insights: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    created_at: datetime
    metadata: dict = Field(default_factory=dict)
```

### 4.4 Settings 필드 (현재 존재, Sprint 13 Foundation)

```python
# backend/app/core/config.py
class Settings(BaseSettings):
    DEFAULT_USER_ID: str = "demo"
    MAX_CONCURRENT_TURNS_PER_USER: int = 3
    MAX_WS_CONNECTIONS_PER_USER: int = 5
    DEFAULT_HISTORY_LIMIT: int = 3
    MAX_HISTORY_LIMIT: int = 10
    TITLE_SOURCE: str = "first_query"
    TITLE_MAX_LENGTH: int = 15
    HITL_TIMEOUT_SEC: int = 300
    EXECUTION_TIMEOUT_SEC: int = 300
    EXECUTION_MAX_PARALLEL: int = 5
```

### 4.5 Cognitive 대화 컨텍스트 주입 (Sprint 13 Foundation)

현재 구현된 헬퍼 — `build_context_summary()`.

```python
# backend/app/dream_agent/cognitive/history_injector.py
def build_context_summary(
    history: list[dict] | None,
    limit: int | None = None,
) -> str:
    """conversation_history → Cognitive 프롬프트용 문자열.
    포맷: "[T{turn_index}] 사용자: {user_input} → 답변: {response_summary}"
    """
```

history는 Sprint 15 MemoryManager가 채울 예정이며, 현재는 빈 리스트로 호출된다.

---

## 5. StructuredQuery (Cognitive 출력)

Cognitive Layer의 유일한 출력 계약. v2 코드 전체에서 "사용자가 뭘 원하는가"를 기계가 읽을 수 있는 형태로 표현하는 단일 진실 소스.

### 5.1 StructuredQuery

```python
# backend/app/dream_agent/schemas/structured_query.py
class StructuredQuery(BaseModel):
    targets: Targets         # "무엇에 대해"
    goal: Goal               # "왜 / 어떤 결과"
    tasks: list[Task]        # "어떤 sub-intent"
    meta: QueryMeta          # "얼마나 믿을 수 있나"
```

### 5.2 Sub-structures

```python
class Period(BaseModel):
    raw: str = ""            # 원문 ("지난 30일")
    start: Optional[str] = None   # ISO 날짜
    end: Optional[str] = None
    window: Optional[str] = None  # "30d" | "7d" | "90d" 등

class Targets(BaseModel):
    brand: Optional[str] = None
    product: Optional[str] = None
    competitors: list[str] = Field(default_factory=list)
    source: Source = Source.UNKNOWN
    period: Optional[Period] = None
    keywords: list[str] = Field(default_factory=list)
    extra_filters: dict = Field(default_factory=dict)

class Goal(BaseModel):
    type: GoalType
    output_format: OutputFormat
    depth: Depth = Depth.STANDARD
    audience: Optional[str] = None

class Task(BaseModel):
    id: TaskType
    priority: int = 1
    params_override: dict = Field(default_factory=dict)

class Ambiguity(BaseModel):
    is_ambiguous: bool = False
    severity: str = "low"          # "low" | "medium" | "high"
    reasons: list[str] = Field(default_factory=list)
    clarification_question: Optional[str] = None

class QueryMeta(BaseModel):
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    ambiguity: Ambiguity = Field(default_factory=Ambiguity)
    missing: list[str] = Field(default_factory=list)
    raw_input: str = ""
    language: str = "ko"
    original_domain: Optional[str] = None     # legacy 호환
```

### 5.3 Cognitive 라우팅 규칙

```python
# cognitive_stage() 반환값 기반
Command(update={"structured_query": sq.model_dump()}, goto="planning")  # 정상
Command(update={"structured_query": sq.model_dump()}, goto="response")  # tasks=[] (모호/factual)
Command(update={"error": "..."}, goto="__end__")                         # 파싱 실패
```

- `tasks`가 비어 있으면 (`ambiguity.is_ambiguous=True` 또는 `FACTUAL_LOOKUP` 단독) Planning을 건너뛰고 Response가 **명확화 질문 또는 직답**을 생성한다.
- `meta.confidence < 0.5` 단독 규칙은 없다. 모호성 판정은 Ambiguity.is_ambiguous로 통합된다.

> v1의 `Intent` / `CognitiveOutput` / `Category 15종` / `reclassification_count` / `validation_passed` / `clarification_rule_id` 필드는 **v2에서 제거됨**. 이들 책임은 StructuredQuery의 `meta`/`tasks`로 흡수되었으며, 재분류 루프와 clarifier는 Cognitive 프롬프트(`cognitive.yaml`) 내부의 few-shot + 단일 LLM 호출로 처리된다.

---

## 6. Todo Models

Planning이 생성하는 `PlannedTodo`와 Execution이 상태 전이를 관리하는 `TodoItem`이 분리되어 있다.

### 6.1 PlannedTodo — Planning 출력

```python
# backend/app/dream_agent/planning/planner.py
class PlannedTodo(BaseModel):
    """Planning Stage 3이 생성하는 Todo — DAG 정의"""
    id: str                         # "todo_001"
    task_type: str                  # TaskType 값
    team: str | None = None         # "analysis_team"
    agent: str | None = None        # "collection_agent"
    tool: str | None = None         # "naver_collector"
    tool_params: dict = Field(default_factory=dict)
    depends_on: list[str] = Field(default_factory=list)
    priority: int = 1
    rationale: str = ""             # LLM 설명 (디버깅/학습용)
```

### 6.2 TodoItem — 상태 전이용

```python
# backend/app/dream_agent/models/todo.py
class TodoItem(BaseModel):
    """Todo 상태 전이 + HITL 메타 포함. PlannedTodo의 superset."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    plan_id: Optional[str] = None
    task: str
    description: Optional[str] = None
    agent: str = ""
    tool: str
    tool_params: dict = Field(default_factory=dict)
    status: str = "pending"              # VALID_TRANSITIONS 참조
    priority: int = 5
    depends_on: list[str] = Field(default_factory=list)
    timeout_sec: int = 300
    requires_approval: bool = False
    result: Optional[dict] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    version: int = 1
```

### 6.3 상태 전환 규칙

```python
# backend/app/dream_agent/models/todo.py
VALID_TRANSITIONS: dict[str, list[str]] = {
    "pending":         ["in_progress", "blocked", "needs_approval", "cancelled", "skipped"],
    "blocked":         ["pending", "cancelled"],
    "needs_approval":  ["pending", "cancelled", "skipped"],
    "in_progress":     ["completed", "failed"],
    "completed":       [],   # final
    "failed":          [],   # final — POC 재시도 없음
    "skipped":         [],   # final
    "cancelled":       [],   # final
}
```

> `layer`/`retry_count`/`max_retries` 필드는 v2에서 **제거됨**. 재시도 미지원 (halt).

---

## 7. Plan Models (Planning 출력)

### 7.1 Plan

```python
# backend/app/dream_agent/models/plan.py
class Plan(BaseModel):
    plan_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    version: int = 1
    status: PlanStatus = PlanStatus.DRAFT

    todos: list[TodoItem] = Field(default_factory=list)

    dependency_graph: dict[str, list[str]] = Field(default_factory=dict)
    # todo_id → [depends_on_ids]

    estimated_duration_sec: int = 0
    estimated_cost_usd: float = 0.0

    mermaid_diagram: Optional[str] = None

    versions: list[PlanVersion] = Field(default_factory=list)
    changes: list[PlanChange] = Field(default_factory=list)

    intent_summary: str = ""          # StructuredQuery 요약 (대시보드용)

    created_at: datetime
    approved_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
```

### 7.2 Plan 메서드

| 메서드 | 역할 |
|--------|------|
| `get_ready_todos()` | `depends_on`이 모두 완료된 pending Todo |
| `topological_sort()` | Kahn's Algorithm 위상 정렬 |
| `get_progress_percentage()` | completed/total × 100 |
| `validate_dependencies()` | 순환 의존성 검사 |

> v1의 `strategy` 필드와 `get_todos_by_layer()` / `get_todo_statistics()` 내 `ml_todos`/`biz_todos` 키는 **제거됨**. 전략은 Execution이 Phase별로 자동 결정한다.

### 7.3 Plan 생성 3-stage (Planning 내부)

```
StructuredQuery
    │
    ▼ Stage 1: team_selector       (prompts/planning_stage1_team.yaml)
    │   입력: SQ + Team 요약
    │   출력: teams_selected
    │
    ▼ Stage 2: agent_selector      (prompts/planning_stage2_agent.yaml)
    │   입력: SQ + 선택 팀의 Agent 목록
    │   출력: agents_selected
    │
    ▼ Stage 3: todo_builder        (prompts/planning_stage3_todo.yaml)
    │   입력: SQ + 선택 Agent의 Tool 상세
    │   출력: todos + dependency_graph
    │   ★ preprocessing 체인: format_normalizer → text_preprocessor 필수
    │
    ▼ validate_dag() (코드 검증)
    │   구조 / Tool 존재 / DAG 순환 / 논리 순서
    │
    ▼
Plan
```

> ⚠️ **PlanGenerationTrace(Stage 1/2/3 중간 산출물 저장) 모델은 v2 코드에 미구현**. 3 stage 각각의 출력은 LLM 호출 직후 사용되고 Plan 내부에 보존되지 않는다. Sprint 14/15에서 학습 데이터 축적 용도로 도입 예정.

---

## 8. Execution Models

### 8.1 TodoResult

```python
# backend/app/dream_agent/schemas/execution_result.py
class TodoResult(BaseModel):
    todo_id: str
    task_type: str
    tool: str | None = None
    agent: str | None = None
    status: TodoStatus
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    is_mock: bool = False              # stub Tool 여부
    started_at: float                  # unix timestamp
    ended_at: float
    duration_ms: float
```

### 8.2 ExecutionResult

```python
class ExecutionResult(BaseModel):
    plan_id: str = ""
    todos: dict[str, TodoResult] = Field(default_factory=dict)   # todo_id → result
    phase_timings: list[dict[str, Any]] = Field(default_factory=list)
    total_duration_ms: float = 0.0
    overall_status: TodoStatus = TodoStatus.COMPLETED
    halted_at: str | None = None       # halt 발생 시 todo_id
    halt_reason: str | None = None
```

> v1의 `execution_results`(복수형, todo_id → dict)는 v2에서 **`execution_result`(단수)의 `todos` 필드**로 대체되었다.

### 8.3 ExecutionContext

```python
# backend/app/dream_agent/models/execution.py
class ExecutionContext(BaseModel):
    """Tool 호출 시 주입되는 컨텍스트"""
    session_id: str
    plan_id: str
    client_id: Optional[str] = None
    user_id: Optional[str] = None
    language: str = "ko"
    previous_results: dict[str, Any] = Field(default_factory=dict)
    session_memory: dict[str, Any] = Field(default_factory=dict)
    collected_data: Optional[dict[str, Any]] = None
    preprocessed_data: Optional[dict[str, Any]] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
```

### 8.4 ExecutionProgress — HITL PM 영속화 (Sprint 12)

```python
# backend/app/dream_agent/workflow_managers/hitl_manager/manager.py
@dataclass
class ExecutionProgress:
    """PM(hitl_manager)이 관리하는 Phase별 진행 상태.
    AgentState.execution_progress에 직렬화되어 Checkpoint 영속."""
    session_id: str
    plan: dict                                       # 현재 유효 Plan (수정 가능)
    phases: list[list[str]]                          # build_phases() 결과
    current_phase: int = 0
    completed_todos: dict[str, dict] = field(default_factory=dict)
    status: str = "running"                          # running | paused | completed | cancelled
    paused_at_phase: Optional[int] = None
```

### 8.5 HITLManager 메서드 — 실제 코드 기준

`backend/app/dream_agent/workflow_managers/hitl_manager/manager.py`의 `HITLManager` 클래스는 **HITL 요청 관리 메서드**와 **Execution PM 메서드**를 모두 제공한다.

**HITL 요청 관리**:
| 메서드 | 역할 |
|--------|------|
| `create_request(session_id, request_type, message, data, options, timeout_sec)` | HITLRequest 생성 |
| `wait_for_response(request_id, timeout_sec)` | 사용자 응답 대기 (async) |
| `submit_response(request_id, action, value, comment)` | 사용자 응답 제출 |
| `get_pending_request(session_id)` | 대기 중 요청 조회 |
| `cancel_request(request_id)` | 요청 취소 |
| `cleanup(session_id)` | 세션 정리 |

**Execution PM 제어 (ExecutionProgress 기반)**:
| 메서드 | 역할 |
|--------|------|
| `create_progress(session_id, plan)` | Execution 시작 시 progress 생성 |
| `restore_progress(session_id, saved)` | Checkpoint에서 복원 (서버 재시작) |
| `get_progress(session_id)` | 현재 progress 조회 |
| `get_completed(session_id)` | 완료된 todo_id 집합 |
| `report_phase_complete(session_id, phase_results)` | Phase 결과 누적 |
| `get_execution_result(session_id)` | 최종 ExecutionResult 조립 |
| `get_progress_snapshot(session_id)` | interrupt payload용 스냅샷 |
| `should_continue(session_id)` | `{"action": "continue" \| "pause" \| "cancel"}` 반환 |
| `request_pause(session_id, reason)` | 사용자 pause 요청 |
| `request_resume(session_id)` | 재개 요청 |
| `request_cancel(session_id)` | 취소 요청 |
| `is_paused(session_id)` | pause 상태 여부 |
| `get_remaining_phases(session_id)` | 미완료 Phase 목록 |
| `handle_todo_edit(session_id, todo_id, changes)` | Todo 수정 + cascade 무효화 |
| `handle_todo_delete(session_id, todo_id)` | Todo 삭제 |
| `handle_todo_add(session_id, new_todo)` | Todo 추가 |

### 8.6 Execution Phase 빌드

```python
# backend/app/dream_agent/execution/executor.py
def build_phases(plan: Plan) -> list[list[str]]:
    """DAG → Phase 변환 (위상 정렬).
    같은 Phase 안의 Todo는 asyncio.gather()로 병렬 실행."""

async def execute_phase(
    todos: list[PlannedTodo],
    context: ExecutionContext,
    previous_results: dict[str, TodoResult] | None = None,
) -> list[TodoResult]:
    """Phase 단위 병렬 실행. 실패 시 즉시 halt."""
```

---

## 9. Step Preview Models

> ⚠️ **Sprint 15 예정 — 현재 미구현**.
> 현재 Execution이 발송하는 이벤트는 `todo_start` / `todo_complete` / `progress` 3종이며, 각 Tool 완료 직후의 **상세 미리보기(StepPreview)는 향후 도입 예정**이다.

### 9.1 StepPreview (계획)

```python
class StepPreview(BaseModel):
    todo_id: str
    tool: str
    group: str                  # "수집"/"전처리"/"ML" 등
    step_index: int
    total_steps: int
    preview_type: str           # "data_sample"/"statistics"/"image"/"text"/"chart"
    title: str
    summary: str
    data: dict = Field(default_factory=dict)
    created_at: datetime
```

### 9.2 Tool별 preview_type 예상 규격

| Tool | preview_type | data 구조 |
|------|-------------|-----------|
| `naver_collector` | `data_sample` | `{count, sample[], period}` |
| `keyword_extractor` | `text` | `{keywords[], count}` |
| `sentiment_analyzer` | `chart` | `{distribution, items_sample[]}` |
| `insight_extractor` | `text` | `{insights[], count}` |
| `report_writer` | `text` | `{report_summary, sections}` |
| (Sprint 15) `ad_image_generator` | `image` | `{images[{url,w,h}], count}` |

---

## 10. Response Models

### 10.1 ResponsePayload

```python
# backend/app/dream_agent/schemas/response_payload.py
class ResponseFormat(str, Enum):
    TEXT  = "text"
    PDF   = "pdf"
    IMAGE = "image"
    CHART = "chart"
    VIDEO = "video"
    MIXED = "mixed"
    ERROR = "error"

class Attachment(BaseModel):
    kind: str                  # "pdf" | "image" | "chart" | "video" | "link"
    path: Optional[str] = None
    url: Optional[str] = None
    caption: Optional[str] = None
    meta: dict = Field(default_factory=dict)

class ResponsePayload(BaseModel):
    format: ResponseFormat
    text: str
    summary: Optional[str] = None
    next_actions: list[str] = Field(default_factory=list)
    attachments: list[Attachment] = Field(default_factory=list)
    meta: dict = Field(default_factory=dict)   # tools_used, completed_todos, total_duration_ms
    error: Optional[str] = None                # format=ERROR 시
```

### 10.2 정직성 원칙

Response는 Execution 데이터 품질 이슈를 사용자에게 숨기지 않는다:
- Tool 실행 성공 + 데이터 공백 → "데이터가 수집되지 않아 분석 불가"
- 일부 todo만 completed → 부분 결과 + 실패 Tool 명시
- 가짜 데이터 생성 금지

---

## 11. HITL Models

### 11.1 HITLRequest

```python
# backend/app/dream_agent/workflow_managers/hitl_manager/manager.py
class HITLRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    request_type: HITLRequestType
    message: str
    data: dict = Field(default_factory=dict)      # Plan 또는 progress
    options: list[str] = Field(default_factory=list)
    timeout_sec: int = 300
    status: str = "pending"                        # pending | resolved | timeout
    created_at: datetime
    resolved_at: Optional[datetime] = None
```

### 11.2 HITLResponse

```python
class HITLResponse(BaseModel):
    request_id: str
    action: str                 # "approve" | "reject" | "skip" | "modify"
    value: Optional[Any] = None
    comment: Optional[str] = None
    responded_at: datetime
```

### 11.3 interrupt payload 구조 (실제 구현)

**Plan 승인** (Planning 후):
```python
# planning_stage.py
interrupt({
    "type": "plan_review",
    "plan": plan_dict,
    "message": f"{len(plan.todos)}개 Todo 실행 계획이 생성되었습니다.",
})
```

**Execution Pause** (Phase 사이):
```python
# execution_stage.py
interrupt({
    "type": "execution_pause",
    "progress": hitl.get_progress_snapshot(session_id),
})
```

> **자동 우회 (Sprint 12)**: cognitive/planning 중 사용자가 pause를 누르면 `plan_review`를 자동 approve하고, 다음 Phase 직전 `execution_pause`로 멈춘다.

### 11.4 Cascade 무효화 (Todo 수정 시)

```python
@dataclass
class CascadeResult:
    invalidated_todos: list[str]    # 결과 폐기 대상
    preserved_todos: list[str]      # 유지 대상
    restart_from: str               # 재실행 시작점
```

`todo_manager.calculate_cascade(plan, edited_todo_id)` 호출로 downstream BFS 수행.

> ⚠️ **Sprint 14 예정 — `approval` / `clarification` / `input` interrupt 타입**.
> 현재 interrupt는 2종(`plan_review`/`execution_pause`)만 구현되어 있으며, 개별 Todo 승인·명확화·사용자 입력 요청은 Sprint 14에서 확장된다.

---

## 12. AgentState

```python
# backend/app/dream_agent/states/agent_state.py
from typing import TypedDict, Optional, Any

class AgentState(TypedDict, total=False):
    """LangGraph 전역 상태 (total=False — 모든 필드 optional).
    각 레이어가 자신의 필드만 업데이트하고 Command로 hand-off."""

    # ─── 입력 ───
    user_input: str
    language: str
    session_id: str             # Sprint 13 이후 turn_id alias, Sprint 13 재설계에서
                                # user_id/conversation_id/turn_id/conversation_history로 확장 예정

    # ─── Cognitive 산출 ───
    structured_query: dict[str, Any]     # StructuredQuery.model_dump()

    # ─── Planning 산출 ───
    plan: dict[str, Any]                 # Plan.model_dump()

    # ─── Execution 산출 ───
    execution_result: dict[str, Any]     # ExecutionResult.model_dump()
    execution_progress: dict[str, Any]   # ExecutionProgress (dataclass) — Pause/Resume 영속화

    # ─── Response 산출 ───
    response: dict[str, Any]             # ResponsePayload.model_dump()

    # ─── 횡단 ───
    error: Optional[str]                 # 시스템 에러 (halt 트리거)
    trace: list[dict[str, Any]]          # 실행 로그 (append-only, 보조)
    hitl_pending: Optional[dict[str, Any]]   # interrupt payload 임시 보관 (graph_state.tasks에서 추출)
```

### 12.1 Reader/Writer 매트릭스 (v2)

| 필드 | cognitive | planning | execution | response | hitl_manager | 비고 |
|------|:-:|:-:|:-:|:-:|:-:|------|
| `user_input` | R | - | - | - | - | Cognitive만 |
| `language` | R | - | - | R | - | |
| `session_id` | R | R | R | R | R | 전 레이어 |
| `structured_query` | **W** | R | R (context) | R | - | |
| `plan` | - | **W** | R | R | R/W | HITL 수정 시 갱신 |
| `execution_result` | - | - | **W** | R | R | |
| `execution_progress` | - | - | R | - | **R/W** | PM 관리 |
| `response` | - | - | - | **W** | - | |
| `error` | W | W | W | W | W | 모든 레이어 |
| `trace` | W | W | W | W | - | |
| `hitl_pending` | - | (interrupt) | (interrupt) | - | R | graph_state.tasks에서 추출 |

> v2 코드는 **Reducer 없이 기본 dict 병합**만 사용한다. v1의 `todo_reducer`/`results_reducer`/`trace_reducer`는 Sprint 13/15에서 재도입 여부 재평가.

### 12.2 초기 State

LangGraph `astream()`에 dict를 직접 전달한다 (헬퍼 함수 없음):

```python
# backend/api_v2/ws_agent.py
initial_state = {
    "session_id": thread_id,
    "user_input": query,
    "language": "ko",
}
config = {"configurable": {"thread_id": thread_id}}

async for chunk in agent.astream(initial_state, config=config):
    ...
```

> v1의 `create_initial_state()` 헬퍼는 **v2에서 제거됨**.

### 12.3 Sprint 13 예정 필드 (Session/Thread 재설계)

| 필드 | 타입 | 용도 |
|------|------|------|
| `user_id` | `str` | 멀티 유저 식별 (현재 `"demo"`) |
| `conversation_id` | `str` | 채팅방 단위 (UI 1개 = 1 conversation) |
| `turn_id` | `str` | 쿼리 단위 (대화 안의 1턴) |
| `conversation_history` | `list[dict]` | Cognitive 주입용 최근 N턴 요약 (Sprint 15 MemoryManager가 채움) |
| `history_limit` | `int` | `DEFAULT_HISTORY_LIMIT=3` 기본 |

도입 시 `thread_id = f"{conversation_id}_{turn_id}"`로 LangGraph Checkpointer 호출.

---

## 13. Reducers

v2 코드는 **Reducer를 사용하지 않는다** — TypedDict `total=False` + 기본 dict 병합 방식. 각 레이어가 자기 필드만 `update`에 담아 Command로 반환한다.

```python
# 예: cognitive_stage의 반환
return Command(
    update={"structured_query": sq.model_dump()},
    goto="planning",
)
```

> ⚠️ v1의 `todo_reducer` / `results_reducer` / `trace_reducer`는 v2에서 제거됨. Execution이 `execution_result.todos`를 한 번에 완성하여 쓰므로 병합 규칙이 불필요하다.
> Sprint 13/15에서 멀티 턴 누적이 필요해지면 재도입 여부 재평가.

---

## 14. Validation Rules

### 14.1 비즈니스 규칙 (현재 Settings 기반)

POC 계약에서 핵심 제어 값. 전체 Settings 필드 목록은 `backend/app/core/config.py`의 `Settings` 클래스 참조 (아래 외에도 `SESSION_TIMEOUT_SEC`, `SESSION_MAX_TURNS`, `HITL_MAX_RETRIES`, `EXECUTION_MAX_RETRIES`, `LOG_LEVEL`, `LOG_FORMAT`, `CORS_ORIGINS` 등 추가 필드가 있다).

| 규칙 | 값 | 필드 |
|------|---|------|
| 사용자당 동시 실행 쿼리 | 3 | `MAX_CONCURRENT_TURNS_PER_USER` |
| 사용자당 WebSocket 연결 | 5 | `MAX_WS_CONNECTIONS_PER_USER` |
| 대화 히스토리 기본/최대 | 3 / 10 | `DEFAULT_HISTORY_LIMIT` / `MAX_HISTORY_LIMIT` |
| 채팅방 제목 길이 | 15 | `TITLE_MAX_LENGTH` |
| 기본 사용자 | `"demo"` | `DEFAULT_USER_ID` |
| 제목 생성 소스 | `"first_query"` | `TITLE_SOURCE` |
| HITL 타임아웃 (초) | 300 | `HITL_TIMEOUT_SEC` |
| Execution 타임아웃 (초) | 300 | `EXECUTION_TIMEOUT_SEC` |
| Execution 최대 병렬 | 5 | `EXECUTION_MAX_PARALLEL` |

> ⚠️ **Sprint 15 예정**: 채팅방(conversation) 수 제한, 메시지 길이 제한, session 소유권 검증 등 ChatSession 관련 규칙은 SessionMemory/ChatSession 도입 시 확정.

### 14.2 WebSocket 요청 검증 (현재)

```python
# backend/api_v2/ws_agent.py — query 메시지 수신 시
{
    "type": "query",
    "text": str,              # 사용자 입력 (빈 문자열 방지 필요)
    "thread_id": Optional[str],   # 없으면 자동 생성
}
```

현재 명시적 Pydantic 검증 레이어는 없고, WS 핸들러가 dict 형식만 확인한다. Sprint 13/14에서 `AgentRunRequest` Pydantic 스키마 도입 예정.

---

## ERD 확장 계획 (Sprint 15)

```sql
-- 대화 단위 (채팅방)
Table conversations {
  id uuid [pk]
  user_id uuid
  client_id uuid
  title text
  status text
  created_at timestamp
  last_active_at timestamp
}

-- 쿼리 단위 (1 턴)
Table turns {
  id uuid [pk]
  conversation_id uuid [ref: > conversations.id]
  thread_id text       -- LangGraph Checkpointer key = f"{conversation_id}_{id}"
  user_input text
  response jsonb
  created_at timestamp
}

-- 장기 기억
Table long_term_memories {
  id uuid [pk]
  user_id uuid
  client_id uuid
  source_conversation_id uuid [ref: > conversations.id]
  summary text
  key_insights jsonb
  tools_used jsonb
  created_at timestamp
  metadata jsonb
}
```

---

## datetime 규칙

본 문서의 코드 예시에서 `datetime.utcnow()`를 사용하는 경우, 실제 구현 시 Python 3.12+ 권장 방식을 따른다.

```python
from datetime import datetime, timezone
# ❌ datetime.utcnow()          — deprecated in 3.12
# ✅ datetime.now(timezone.utc)  — 권장
```

---

## Related Documents

- [INTERFACE_CONTRACT_poc.md](INTERFACE_CONTRACT_poc.md) — POC API/Layer 계약 (v2.0)
- [WEBSOCKET_PROTOCOL_poc.md](WEBSOCKET_PROTOCOL_poc.md) — POC WebSocket 프로토콜 (v2.0)
- [system_architecture_spec_v1.5.md](system_architecture_spec_v1.5.md) — 4-Layer 아키텍처 (실제 v1.7)
- [main_graph_state_spec_v1.2.md](main_graph_state_spec_v1.2.md) — AgentState 명세 (실제 v1.4)
- [execution_agent_function_list_v0.4.md](execution_agent_function_list_v0.4.md) — 에이전트/Tool 기능 목록 (실제 v0.6)
- [data/mock/mock_data_description.md](../../data/mock/mock_data_description.md) — 블루밍글로우 Mock CSV 13종

---

*Last Updated: 2026-04-22 | Version 2.0 — v2 아키텍처 전면 재작성 (StructuredQuery/Plan/ExecutionResult/ResponsePayload 기반). v1 Intent/CognitiveOutput/cognitive_result 등 legacy 정의 전부 삭제. 미구현 기능은 ⚠️ Sprint 예정으로 인라인 표시.*

---

## Change Log

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| 1.0 | 2026-04-06 | POC 초판. 멀티채팅세션, 메모리, 미리보기, 멀티플렉싱 WS |
| 1.1 | 2026-04-10 | Agent 7종 재편, Tool 34종 확장, mock 데이터 스키마 참조 |
| 1.2 | 2026-04-22 | ExecutionStrategy FAN_OUT/CYCLIC/SWARM 추가. TodoItem.agent 필드 추가, layer/retry 제거. Plan.strategy 필드 제거. ExecutionContext client_id/user_id Optional 완화. AgentState client_id/user_id/session_memory 추가. |
| 1.3 | 2026-04-22 | Cognitive V3 / Planning V3 / Tool I/O 타입 반영 — 도메인 타입 10종 신설, Intent.category(15종)/normalized_input 추가, CognitiveOutput에 validator 메타, PlanGenerationTrace 신설. |
| **2.0.1** | **2026-04-22** | **v2.0 코드 정합성 정정**. (1) §2.6 TodoStatus를 2곳 병존으로 명시 — `models/enums.py` 8종(TodoItem 전환용) vs `schemas/execution_result.py` 5종(TodoResult 반환용). (2) §2.7a SessionStatus / §2.7b IntentDomain/IntentCategory(v1 잔재) / §2.7c ToolCategory/ToolParameterType 섹션 신설. (3) §2.8 HITLRequestType enum을 4종(`PLAN_REVIEW`/`APPROVAL`/`CLARIFICATION`/`INPUT`)으로 정정. `execution_pause`는 enum이 아닌 interrupt payload 전용 문자열임을 명시. (4) §3.2 Tool 카탈로그 경로를 실제 디렉터리 구조(`preprocessing/data_normalization/`, `preprocessing/text_cleaning/`, `analysis/ml/`, `analysis/llm/`, `shared/summary_generator.yaml`)로 정정. (5) §3.3 ToolRegistry에 `get_names()` 메서드 추가. (6) §3.4 도메인 타입을 실제 `models/domain.py`와 1:1 일치 — `Review`는 review_id/rating/date/product_name 등 15필드, `NormalizedReview.channel` 필수, `CleanedText.text_id`, `SentimentItem` 4필드(text_id/text/sentiment/confidence), `KeywordItem.count`(frequency 아님)/`rank` Optional, `Insight.evidence` 단일 Optional[str], `ChannelPerformance`에 cost_krw/cpa/revenue_krw, `Creative` 23필드 반영. (7) §8.5 HITLManager 메서드를 실제 코드 21개로 확장 — HITL 요청 관리 6종(create_request/wait_for_response/submit_response/get_pending_request/cancel_request/cleanup) + PM 제어 15종(create/restore_progress, get_progress, get_completed, report_phase_complete, get_execution_result, get_progress_snapshot, should_continue, request_pause/resume/cancel, is_paused, get_remaining_phases, handle_todo_edit/delete/add). (8) §14.1 Settings에 기본값 + 전체 필드는 config.py 참조 주석 추가. |
| **2.0** | **2026-04-22** | **v2 아키텍처 전면 재작성 (Breaking).** 코드와 1:1 매핑이 목표. **삭제**: Intent, CognitiveOutput, Category 15종, create_initial_state, v1 AgentState 필드(cognitive_result/planning_result/execution_results/response_result/todos/memory_context/session_memory), todo_reducer/results_reducer/trace_reducer. **신규/교체**: StructuredQuery(targets/goal/tasks/meta) 전면 도입, TaskType 17종/GoalType/OutputFormat/Depth/Source enum, PlannedTodo와 TodoItem 구분, Plan 실제 필드(dependency_graph/versions/changes/mermaid_diagram), ExecutionResult 단수형(todos dict/phase_timings/overall_status), ExecutionProgress(Sprint 12 HITL PM 영속화), ResponsePayload 실제 필드(ResponseFormat enum 7종/Attachment/next_actions), interrupt 2종(plan_review/execution_pause)만 구현 명시, AgentState 실제 구조(user_input/language/session_id/structured_query/plan/execution_result/execution_progress/response/error/trace/hitl_pending). **⚠️ Sprint 예정 인라인 표시**: ChatSession/ChatMessage/SessionMemory/LongTermMemory (Sprint 15), StepPreview (Sprint 15), approval/clarification/input interrupt (Sprint 14), PlanGenerationTrace (Sprint 14~), Tool 34종 중 8개만 실구현 나머지 stub. Related Docs에 system_architecture / main_graph_state / execution_agent_function_list 링크 추가. |
