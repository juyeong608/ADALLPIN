# Interface Contract (인터페이스 계약)

**Version**: 2.0 | **Date**: 2026-02-17 | **Status**: Active

---

## 1. 개요

이 문서는 Dream Agent V2 시스템의 **모든 컴포넌트 간 인터페이스 계약**을 정의합니다.

### 1.1 문서 범위

```
┌─────────────────────────────────────────────────────────────────┐
│                    Interface Contract 범위                      │
├─────────────────────────────────────────────────────────────────┤
│  Frontend ←→ Backend API (REST/WebSocket)                       │
│  Layer ←→ Layer (Cognitive → Planning → Execution → Response)   │
│  Agent ←→ Tool (실행 인터페이스)                                 │
│  Service ←→ Service (내부 통신)                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 관련 문서

| 문서 | 설명 | 참조 |
|------|------|------|
| [DATA_MODELS.md](DATA_MODELS.md) | Pydantic 모델 상세 정의 | 데이터 스키마 |
| [API_SPEC.md](API_SPEC.md) | REST API 상세 명세 | HTTP 엔드포인트 |
| [ERROR_CODES.md](ERROR_CODES.md) | 에러 코드 체계 | 에러 처리 |

---

## 2. API Contract (FE ↔ BE)

### 2.1 REST API 요청/응답 스키마

#### 2.1.1 Agent Run Request

```typescript
// POST /api/agent/run
interface AgentRunRequest {
  message: string;           // 필수: 사용자 메시지 (1-10000자)
  session_id?: string;       // 선택: 기존 세션 ID (재개 시)
  language?: string;         // 선택: 언어 코드 (기본: "ko")
  config?: {                 // 선택: 추가 설정
    auto_approve_plan?: boolean;
    skip_hitl?: boolean;
    max_execution_time_sec?: number;
  };
}

// Response
interface AgentRunResponse {
  success: boolean;
  session_id: string;
  response: {
    format: "text" | "mixed";
    text: string;
    summary?: string;
    attachments?: Attachment[];
  };
  error?: ErrorDetail;
}
```

#### 2.1.2 Agent Async Request

```typescript
// POST /api/agent/run-async
interface AgentRunAsyncRequest {
  message: string;
  session_id?: string;
  language?: string;
  config?: object;
}

// Response (202 Accepted)
interface AgentRunAsyncResponse {
  session_id: string;
  websocket_url: string;     // ws://localhost:8000/ws/{session_id}
  status: "started";
}
```

#### 2.1.3 HITL Request/Response

```typescript
// POST /api/hitl/{session_id}/approve
interface HITLApproveRequest {
  approved: boolean;
  modifications?: object[];
  comment?: string;
}

// POST /api/hitl/{session_id}/input
interface HITLInputRequest {
  value: any;
  comment?: string;
}
```

### 2.2 WebSocket Protocol

```typescript
// 연결: ws://localhost:8000/ws/{session_id}

// Server → Client Events
type WebSocketEvent =
  | { type: "session_start"; data: { session_id: string } }
  | { type: "layer_start"; data: { layer: LayerName } }
  | { type: "layer_complete"; data: { layer: LayerName; result: object } }
  | { type: "todo_update"; data: { todo_id: string; status: TodoStatus; progress?: number } }
  | { type: "hitl_request"; data: HITLRequest }
  | { type: "complete"; data: { response: ResponsePayload } }
  | { type: "error"; data: ErrorDetail };

type LayerName = "cognitive" | "planning" | "execution" | "response";
```

### 2.3 공통 응답 포맷

```typescript
// 성공 응답
interface SuccessResponse<T> {
  success: true;
  data: T;
  meta: {
    request_id: string;
    timestamp: string;       // ISO 8601
  };
}

// 에러 응답
interface ErrorResponse {
  success: false;
  error: {
    code: string;            // ERROR_CODES.md 참조
    message: string;
    details?: object;
    recoverable: boolean;
    suggested_action?: string;
  };
  meta: {
    request_id: string;
    timestamp: string;
  };
}
```

---

## 3. Layer Contract (Layer ↔ Layer)

### 3.1 Layer 데이터 흐름

```
┌──────────────┐    CognitiveOutput     ┌──────────────┐
│   Cognitive  │ ────────────────────→  │   Planning   │
│    Layer     │    Intent + Entities   │    Layer     │
└──────────────┘                        └──────────────┘
                                               │
                                               │ PlanningOutput
                                               │ Plan + TodoItems
                                               ▼
┌──────────────┐    ExecutionOutput     ┌──────────────┐
│   Response   │ ←────────────────────  │  Execution   │
│    Layer     │    ExecutionResults    │    Layer     │
└──────────────┘                        └──────────────┘
```

### 3.2 Cognitive Layer I/O

```python
# 입력: AgentState
class CognitiveInput:
    user_input: str                      # 필수: 사용자 입력
    language: str = "ko"                 # 언어 코드
    session_id: Optional[str] = None     # 세션 ID

# 출력: Intent + Entities → AgentState에 저장
class CognitiveOutput:
    intent: Intent                       # 분류된 의도
    entities: list[Entity]               # 추출된 엔티티
    requires_clarification: bool = False
    clarification_message: Optional[str] = None
```

**검증 규칙:**
- `user_input`: 빈 문자열 불가 (strip 후 검사)
- `intent.confidence`: 0.3 미만 시 clarification 요청

### 3.3 Planning Layer I/O

```python
# 입력: AgentState에서 읽기
class PlanningInput:
    intent: Intent                       # Cognitive 출력
    session_id: str                      # 세션 ID
    context: dict[str, Any] = {}         # 컨텍스트

# 출력: Plan + TodoItems → AgentState에 저장
class PlanningOutput:
    plan: Plan                           # 생성된 계획
    todos: list[TodoItem]                # 실행할 작업들 (최소 1개)
    requires_approval: bool = False      # HITL 승인 필요
    approval_message: Optional[str] = None
```

**검증 규칙:**
- `todos`: 최소 1개 이상
- 의존성 순환 불가 (DAG 검증)

### 3.4 Execution Layer I/O

```python
# 입력: TodoItem 단위로 처리
class ExecutionInput:
    todo: TodoItem                       # 실행할 Todo
    previous_results: dict[str, Any]     # 이전 결과

# 출력: 결과 → TodoItem 업데이트
class ExecutionOutput:
    updated_todo: TodoItem               # 상태 업데이트된 Todo
    result: dict[str, Any]               # 실행 결과 데이터
    next_todos: list[str] = []           # 언블록된 Todo IDs
```

**검증 규칙:**
- `todo.status`: 'pending' 또는 'in_progress'만 실행 가능
- 실패 시 `updated_todo.status`는 'completed' 불가

### 3.5 Response Layer I/O

```python
# 입력: 모든 실행 결과
class ResponseInput:
    user_input: str                      # 원본 입력
    intent: Intent                       # 분류된 의도
    execution_results: dict[str, Any]    # Todo별 실행 결과
    language: str = "ko"

# 출력: 최종 응답
class ResponseOutput:
    response_text: str                   # 응답 텍스트 (필수)
    summary: str = ""                    # 요약
    attachments: list[Attachment] = []   # 첨부파일
```

---

## 4. AgentState Contract

### 4.1 AgentState 구조

```python
class AgentState(TypedDict):
    """LangGraph State - 모든 레이어가 공유"""

    # === Session ===
    session_id: str
    user_input: str
    language: str

    # === Layer Outputs ===
    intent: Optional[Intent]
    entities: list[Entity]
    plan: Optional[Plan]
    todos: Annotated[list[TodoItem], todo_reducer]
    results: Annotated[dict[str, Any], results_reducer]

    # === Response ===
    response: Optional[ResponsePayload]

    # === Control ===
    current_layer: str
    error: Optional[str]

    # === HITL ===
    hitl_request: Optional[HITLRequest]
    hitl_response: Optional[HITLResponse]
```

### 4.2 State Reducer 규칙

```python
# Todo Reducer: 상태 전환 규칙 적용
def todo_reducer(
    existing: list[TodoItem],
    updates: list[TodoItem]
) -> list[TodoItem]:
    """
    - 같은 ID의 Todo가 있으면 업데이트
    - 상태 전환은 VALID_TRANSITIONS 규칙 따름
    - 버전 자동 증가
    """

# Results Reducer: 결과 병합
def results_reducer(
    existing: dict[str, Any],
    new: dict[str, Any]
) -> dict[str, Any]:
    """
    - 기존 결과에 새 결과 병합
    - 같은 키는 덮어쓰기
    """
```

---

## 5. Error Contract

### 5.1 에러 카테고리 매핑

| Layer | Primary Errors | Secondary Errors | HTTP Status |
|-------|---------------|------------------|-------------|
| Cognitive | `VALIDATION_*`, `LLM_*` | `SYSTEM_*` | 400, 502 |
| Planning | `PLAN_*`, `LLM_*` | `VALIDATION_*` | 400, 500 |
| Execution | `EXECUTION_*`, `TOOL_*` | `LLM_*`, `HITL_*` | 500, 504 |
| Response | `LLM_*` | `SYSTEM_*` | 502, 500 |

### 5.2 주요 에러 코드 (ERROR_CODES.md 참조)

| Category | Code Range | 대표 에러 |
|----------|------------|-----------|
| VALIDATION | 1000-1999 | `VALIDATION_INVALID_INPUT`, `VALIDATION_MISSING_FIELD` |
| AUTH | 2000-2999 | `AUTH_TOKEN_EXPIRED`, `AUTH_FORBIDDEN` |
| SESSION | 3000-3999 | `SESSION_NOT_FOUND`, `SESSION_EXPIRED` |
| PLAN | 4000-4999 | `PLAN_NOT_FOUND`, `PLAN_DEPENDENCY_CYCLE` |
| EXECUTION | 5000-5999 | `EXECUTION_TODO_FAILED`, `EXECUTION_CANCELLED` |
| HITL | 6000-6999 | `HITL_TIMEOUT`, `HITL_REQUEST_EXPIRED` |
| TOOL | 7000-7999 | `TOOL_NOT_FOUND`, `TOOL_TIMEOUT` |
| LLM | 8000-8999 | `LLM_SERVICE_ERROR`, `LLM_CONTEXT_TOO_LONG` |
| SYSTEM | 9000-9999 | `SYSTEM_INTERNAL_ERROR`, `SYSTEM_MAINTENANCE` |

### 5.3 FE 에러 핸들링 가이드

```typescript
const errorHandlers: Record<string, Handler> = {
  // 인증 오류 → 로그인 리다이렉트
  "AUTH_TOKEN_EXPIRED": () => refreshTokenOrRedirect(),
  "AUTH_FORBIDDEN": () => showPermissionDenied(),

  // 세션 오류 → 새 세션 생성
  "SESSION_NOT_FOUND": () => createNewSession(),
  "SESSION_EXPIRED": () => createNewSession(),

  // HITL 오류 → 알림 표시
  "HITL_TIMEOUT": (error) => showNotification(
    `기본 동작 실행됨: ${error.details.default_action_taken}`
  ),

  // 실행 오류 → 재시도 옵션
  "EXECUTION_TODO_FAILED": (error) => showRetryDialog(error.details.todo_id),

  // LLM 오류 → 자동 재시도 (최대 3회)
  "LLM_SERVICE_ERROR": () => retryWithBackoff(),
  "LLM_TIMEOUT": () => retryWithBackoff(),

  // 기본 → 에러 메시지 표시
  "default": (error) => {
    showErrorNotification(error.message);
    if (error.recoverable) showRetryButton();
  }
};
```

---

## 6. Data Type Contract

### 6.1 Core Types

```typescript
// Intent Domain
type IntentDomain =
  | "beauty_analysis"      // 뷰티 분석
  | "content_generation"   // 콘텐츠 생성
  | "market_research"      // 시장 조사
  | "operation"            // 운영
  | "general";             // 일반

// Intent Category
type IntentCategory =
  | "review_analysis"      // 리뷰 분석
  | "sentiment_analysis"   // 감성 분석
  | "keyword_extraction"   // 키워드 추출
  | "trend_analysis"       // 트렌드 분석
  | "competitor_analysis"  // 경쟁사 분석
  | "report_generation"    // 리포트 생성
  | "video_generation";    // 영상 생성

// Todo Status (상태 머신)
type TodoStatus =
  | "pending"              // 대기 중
  | "in_progress"          // 실행 중
  | "completed"            // 완료
  | "failed"               // 실패
  | "blocked"              // 의존성 대기
  | "skipped"              // 건너뜀
  | "needs_approval"       // 승인 대기
  | "cancelled";           // 취소됨
```

### 6.2 상태 전환 규칙

```
┌─────────────────────────────────────────────────────────────┐
│                    Todo Status Transitions                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  pending ──→ in_progress ──→ completed (final)              │
│     │              │                                        │
│     │              └──→ failed ──→ pending (retry)          │
│     │                      │                                │
│     │                      └──→ skipped (final)             │
│     │                      └──→ cancelled (final)           │
│     │                                                       │
│     ├──→ blocked ──→ pending (unblocked)                    │
│     │                                                       │
│     ├──→ needs_approval ──→ pending (approved)              │
│     │                  └──→ cancelled (rejected)            │
│     │                  └──→ skipped                         │
│     │                                                       │
│     └──→ cancelled (final)                                  │
│     └──→ skipped (final)                                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 7. Tool Interface Contract

### 7.1 Tool 정의 스키마 (YAML)

```yaml
# tools/definitions/{tool_name}.yaml
name: sentiment_analyzer           # 필수: 고유 식별자
description: "ABSA 기반 감성 분석"   # 필수: 설명
version: "1.0.0"                   # 필수: 시맨틱 버전

parameters:                        # 필수: 입력 파라미터
  - name: reviews
    type: array
    required: true
    description: "분석할 리뷰 목록"
  - name: aspects
    type: array
    required: false
    default: ["texture", "scent", "moisturizing"]
    description: "분석할 속성"

outputs:                           # 필수: 출력 스키마
  - name: sentiment_scores
    type: object
    description: "속성별 감성 점수"

timeout_sec: 120                   # 선택: 타임아웃
max_retries: 3                     # 선택: 재시도 횟수
requires_approval: false           # 선택: HITL 승인 필요
```

### 7.2 Tool 실행 인터페이스

```python
class BaseTool(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """도구 고유 이름"""

    @property
    @abstractmethod
    def description(self) -> str:
        """도구 설명"""

    @abstractmethod
    async def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext
    ) -> ToolResult:
        """
        도구 실행

        Args:
            params: YAML에 정의된 parameters에 맞는 입력
            context: 실행 컨텍스트 (session_id, previous_results 등)

        Returns:
            ToolResult: success, data, error 포함
        """
```

---

## 8. Version Contract

### 8.1 버전 규칙

| 변경 유형 | 버전 증가 | 예시 |
|-----------|-----------|------|
| Breaking Change | Major (x.0.0) | 필수 필드 추가/제거, 타입 변경 |
| New Feature | Minor (0.x.0) | 선택 필드 추가, 새 엔드포인트 |
| Bug Fix | Patch (0.0.x) | 버그 수정, 문서 개선 |

### 8.2 하위 호환성 규칙

```
✅ 허용:
- 선택적 필드 추가
- 새로운 enum 값 추가 (클라이언트가 unknown 처리 필요)
- 새로운 엔드포인트 추가

❌ 금지 (Breaking Change):
- 필수 필드 추가/제거
- 필드 이름 변경
- 필드 타입 변경
- 기존 enum 값 제거
- 응답 구조 변경
```

### 8.3 Deprecation Policy

```
1. Deprecated 표시 (최소 2 버전 유지)
2. Warning 로그 출력
3. 문서에 대체 방법 명시
4. 최소 30일 후 제거
```

---

## 9. Validation Rules

### 9.1 입력 검증

| 필드 | 규칙 | 에러 코드 |
|------|------|-----------|
| `message` | 1-10000자, 빈 문자열 불가 | `VALIDATION_INVALID_INPUT` |
| `session_id` | UUID 형식 (optional) | `VALIDATION_INVALID_FORMAT` |
| `language` | "ko", "en" 중 하나 | `VALIDATION_INVALID_LANGUAGE` |

### 9.2 비즈니스 규칙

| 규칙 | 설명 | 에러 코드 |
|------|------|-----------|
| 동시 세션 제한 | 사용자당 최대 5개 | `SESSION_LIMIT_EXCEEDED` |
| 실행 시간 제한 | 최대 10분 | `EXECUTION_CANCELLED` |
| 재시도 제한 | Todo당 최대 3회 | `EXECUTION_MAX_RETRIES` |
| HITL 타임아웃 | 기본 5분 | `HITL_TIMEOUT` |

---

## 10. Change Log

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| 2.0 | 2026-02-17 | 전면 재작성, ERROR_CODES.md 통합, 필드명 통일 (message) |
| 1.0 | 2026-02-06 | 초기 버전 |

---

*Related: [API_SPEC.md](API_SPEC.md) | [DATA_MODELS.md](DATA_MODELS.md) | [ERROR_CODES.md](ERROR_CODES.md)*
