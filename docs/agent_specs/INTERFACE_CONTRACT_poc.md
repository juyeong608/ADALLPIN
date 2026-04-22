# Interface Contract — ADALLPIN POC

**Version**: 2.0.1 | **Date**: 2026-04-22 | **Status**: Active — POC (v2 architecture)
**기준 코드**: `backend/api_v2/`, `backend/app/dream_agent/` (Sprint 0~13 Foundation 반영)

> **v2.0 Breaking Change**: v1.3까지는 "Intent/Plan/Execution/Response" 추상 레이어 기반으로 REST API와 계약을 정의했다. 실제 코드는 Sprint 6~13을 거치며 **`/ws/agent` + `/ws/hitl` WebSocket 중심 + StructuredQuery 기반**으로 수렴되었고, 대부분의 REST API는 Sprint 15 예정이다. 본 문서는 **현재 구현된 것**과 **예정된 것**을 구분해 명시한다.
>
> v1 레거시 필드/엔드포인트(`/api/v1/agent/run`, `create_initial_state`, cognitive_result/planning_result/execution_results/response_result 반환 스펙 등)는 삭제되었다. 과거 기록은 Change Log 및 Git 히스토리 v1.3 참고.

---

## 목차

1. [개요](#1-개요)
2. [WebSocket 엔드포인트 (현재 구현)](#2-websocket-엔드포인트-현재-구현)
3. [REST API (Sprint 15 예정)](#3-rest-api-sprint-15-예정)
4. [Layer Contract](#4-layer-contract)
5. [AgentState Contract](#5-agentstate-contract)
6. [HITL Contract](#6-hitl-contract)
7. [Error Contract](#7-error-contract)
8. [Validation Rules](#8-validation-rules)
9. [화면-에이전트 연결 매트릭스](#9-화면-에이전트-연결-매트릭스)

---

## 1. 개요

ADALLPIN POC의 **FE ↔ BE 인터페이스 계약**을 정의한다. 본 문서의 모든 타입/Enum은 [DATA_MODELS_poc.md](DATA_MODELS_poc.md) v2.0을 참조한다.

### 1.1 현재 구현 상태 (Sprint 0~13 Foundation)

| 영역 | 상태 | 위치 |
|------|------|------|
| `/ws/agent` (Agent 이벤트 WebSocket) | ✅ 구현 | `backend/api_v2/ws_agent.py` |
| `/ws/hitl` (HITL 제어 WebSocket) | ✅ 구현 | `backend/api_v2/ws_hitl.py` |
| Health check | ✅ 구현 | `backend/api_v2/routes/health.py` |
| ConnectionManager (user_id 기반 fan-out) | ✅ 구현 | `backend/api_v2/connection_manager.py` |
| ConcurrencyManager | ✅ 구현 | `backend/app/dream_agent/workflow_managers/concurrency_manager.py` |
| thread_id helpers | ✅ 구현 | `backend/api_v2/thread_id.py` |
| REST API (chat sessions / agent run / HITL / memory) | ⚠️ Sprint 15 예정 | — |

### 1.2 POC 제외 / 예정 항목

| 항목 | 상태 |
|------|------|
| fallback | POC 제외 (영구) |
| fail 재시도 | POC 제외 — failed 즉시 halt |
| 실시간 모니터링 (anomaly_detector) | POC 제외 |
| 예산 재배치 API | ⚠️ Sprint 14+ |
| Plan 롤백 | POC 제외 |
| Rate Limiting | ⚠️ Sprint 14+ |
| Multi-user 인증/인가 (JWT) | ⚠️ Sprint 14 — 현재 user_id Query 파라미터만 사용 |
| REST API (chat sessions/메시지/HITL/메모리/미리보기) | ⚠️ Sprint 15 |
| StepPreview (Tool별 상세 미리보기) | ⚠️ Sprint 15 |

---

## 2. WebSocket 엔드포인트 (현재 구현)

> 엔드포인트 상세 메시지 스펙은 [WEBSOCKET_PROTOCOL_poc.md](WEBSOCKET_PROTOCOL_poc.md) v2.0 참조.

### 2.1 `/ws/agent` — Agent 이벤트 스트리밍

```
ws://host/ws/agent?user_id={uuid}
```

- **방향**: Server → Client (주)
- **Client → Server 메시지**: `query` (자연어 입력), `ping`
- **Server → Client 이벤트**: `connected`, `layer_start`, `layer_complete`, `todo_start`, `todo_complete`, `progress`, `error`, `complete`, `pong`
- **구현**: `backend/api_v2/ws_agent.py` @ `@router.websocket("/ws/agent")`
- **인증**: 현재 user_id Query 파라미터만 (기본값 `"demo"`). JWT는 ⚠️ Sprint 14 예정.

### 2.2 `/ws/hitl` — HITL 제어

```
ws://host/ws/hitl?user_id={uuid}
```

- **방향**: 양방향
- **Client → Server 메시지**: `hitl_response` (Plan approve/reject/modify), `todo_modify`, `todo_delete`, `todo_add`, `pause`, `resume`, `ping`
- **Server → Client 이벤트**: `connected`, `hitl_ack`, `pong`, `error`
- **구현**: `backend/api_v2/ws_hitl.py` @ `@router.websocket("/ws/hitl")`

### 2.3 멀티플렉싱 구조

user_id 기반 **fan-out**. ConnectionManager는 `Dict[user_id, list[WebSocket]]`로 다중 연결을 허용하여, 같은 사용자의 모든 연결에 이벤트가 broadcast된다.

```python
# backend/api_v2/connection_manager.py
_connections: dict[str, list[Any]] = {}   # user_id → list[WebSocket]

async def broadcast_to_user(user_id: str, message: dict):
    for ws in _connections.get(user_id, []):
        try: await ws.send_json(message)
        except: ...  # dead 자동 정리
```

### 2.4 동시 실행 상한

`ConcurrencyManager`가 `MAX_CONCURRENT_TURNS_PER_USER`(기본 3) 초과 시 새 query를 거절한다. `MAX_WS_CONNECTIONS_PER_USER`(기본 5)로 WebSocket 연결 수 제한.

---

## 3. REST API (Sprint 15 예정)

> ⚠️ **현재 미구현**. 아래 계약은 Sprint 15 Memory/Session 도입 시 확정 예정이다.
> Sprint 15 이전에는 모든 agent 실행과 HITL 상호작용이 WebSocket으로만 이루어진다.

### 3.1 계획된 엔드포인트 목록

| Method | Path | 용도 | 목표 Sprint |
|--------|------|------|-------------|
| POST | `/api/v1/conversations` | 채팅방 생성 | Sprint 15 |
| GET | `/api/v1/conversations` | 채팅방 목록 | Sprint 15 |
| DELETE | `/api/v1/conversations/{id}` | 채팅방 삭제 | Sprint 15 |
| GET | `/api/v1/conversations/{id}/turns` | 대화 턴 히스토리 | Sprint 15 |
| POST | `/api/v1/agent/run` | 동기 agent 실행 | Sprint 14+ (선택) |
| GET | `/api/v1/memory/long-term` | 장기 기억 목록 | Sprint 15 |
| GET | `/api/v1/memory/long-term/{id}` | 장기 기억 상세 | Sprint 15 |

> 필드 스펙은 Sprint 15 설계 단계에서 확정. `conversations` 테이블/`turns` 테이블 스키마는 [DATA_MODELS_poc.md §ERD 확장 계획](DATA_MODELS_poc.md#erd-확장-계획-sprint-15) 참고.

### 3.2 현재 동작 방식 (Sprint 15 이전)

WebSocket `query` 메시지가 agent 실행을 트리거하며, `thread_id`는 `backend/api_v2/thread_id.py`의 `make_thread_id()`로 생성된다:

```python
# backend/api_v2/thread_id.py
def make_thread_id(conversation_id: str | None, turn_id: str | None) -> str:
    """
    현재: 단일 thread_id 반환 (Sprint 13 재설계에서 conversation_id_turn_id로 합성 예정).
    """
```

---

## 4. Layer Contract

4-Layer 파이프라인은 LangGraph StateGraph로 구성되며, 각 레이어는 `Command[Any]`를 반환한다.

### 4.1 Layer 데이터 흐름

```
사용자 자연어
    │
    ▼ cognitive_stage()
    │
    └─→ AgentState.structured_query (StructuredQuery)
         │
         ▼ planning_stage()  (tasks 비어있으면 skip → response)
         │
         └─→ AgentState.plan (Plan) + interrupt("plan_review")
              │
              ▼ execution_stage()  (PM: hitl_manager)
              │
              └─→ AgentState.execution_result (ExecutionResult)
                  AgentState.execution_progress (ExecutionProgress)
                   │
                   ▼ response_stage()
                   │
                   └─→ AgentState.response (ResponsePayload)
```

### 4.2 Cognitive Layer I/O

```python
# backend/app/dream_agent/cognitive/cognitive_stage.py
async def cognitive_stage(state: AgentState) -> Command[Any]:
    """자연어 → StructuredQuery 번역.

    내부 흐름 (cognitive.yaml 단일 LLM 호출):
      - 입력 정규화 (오타/은어/용어 정규화 — 프롬프트 내부 처리)
      - 의도 분류 (GoalType/TaskType)
      - 엔티티 추출 (brand/product/source/period/keywords)
      - 모호성 판정 (Ambiguity)
      - Pydantic 검증 (StructuredQuery 파싱)
      - 대화 컨텍스트 주입 (history_injector.build_context_summary, Sprint 13)
    """
```

**반환**:
- 정상: `Command(update={"structured_query": sq.model_dump()}, goto="planning")`
- 모호/factual (`tasks=[]`): `Command(update={"structured_query": ...}, goto="response")`
- 파싱 실패: `Command(update={"error": "..."}, goto="__end__")`

### 4.3 Planning Layer I/O

```python
# backend/app/dream_agent/planning/planning_stage.py
async def planning_stage(state: AgentState) -> Command[Any]:
    """StructuredQuery → Plan 매핑.

    내부: Planner.plan() — 3-stage LLM 호출
      Stage 1: team_selector  (planning_stage1_team.yaml)
      Stage 2: agent_selector (planning_stage2_agent.yaml)
      Stage 3: todo_builder   (planning_stage3_todo.yaml)

    생성 후 interrupt({"type": "plan_review", "plan": plan_dict, ...}) 호출.
    사용자 approve 시 다음으로 진행.
    """
```

**반환**:
- tasks 비어있음: `Command(goto="response")` (입력에서 skip)
- 정상: `Command(update={"plan": plan.model_dump()}, goto="execution")`
- 생성 실패: `Command(update={"error": "..."}, goto="__end__")`

### 4.4 Execution Layer I/O (PM 패턴)

```python
# backend/app/dream_agent/execution/execution_stage.py
async def execution_stage(state: AgentState) -> Command[Any]:
    """Plan → ExecutionResult (PM 패턴).

    hitl_manager(PM)가 진행을 지시, executor.execute_phase가 실제 실행.

    흐름:
      1. hitl.create_progress(session_id, plan) — 또는 restore_progress (재시작)
      2. while get_remaining_phases():
         - hitl.should_continue() → "pause"면 interrupt("execution_pause")
         - execute_phase(todos, context, previous_results)
         - hitl.report_phase_complete(session_id, results)
         - callback: todo_start/todo_complete/progress 이벤트 emit
      3. hitl.get_execution_result() → ExecutionResult 조립
      4. halt 감지 시 즉시 goto="__end__"
    """
```

**입력 단위**: 매 Phase마다 `ready_todos` 묶음 단위로 `execute_phase(todos, context)` 호출. DAG 형태에 따라 1개(SINGLE)/N개(PARALLEL/FAN_OUT)/직렬 체인(SEQUENTIAL)이 자동 결정된다.

**전략 자동 결정**: Plan에는 `strategy` 필드가 없다. Execution이 `build_phases()`로 위상 정렬 후 Phase 안의 Todo들을 `asyncio.gather()`로 동시 실행. SWARM을 만나면 SEQUENTIAL 폴백 + 경고 trace.

**에러 정책**: Todo 실패 시 즉시 halt. 재시도 없음. `execution_result.halted_at` + `halt_reason` 기록.

### 4.5 Response Layer I/O

```python
# backend/app/dream_agent/response/response_stage.py
async def response_stage(state: AgentState) -> Command[Any]:
    """ExecutionResult + StructuredQuery → ResponsePayload.

    내부:
      - result_aggregator: todo_id별 data 핵심 키 추출 (크기 제한)
      - response_formatter (response.yaml LLM):
          goal.output_format별 스타일
          (text=brief 1~3문장 / pdf=본문+첨부 / image=개수+컨셉 / error=실패사유)
      - 정직성 원칙: 데이터 공백/실패 Tool 숨기지 않음
    """
```

**반환**: `Command(update={"response": payload.model_dump()}, goto="__end__")`

**입력 케이스**:
1. 정상 — execution_result.todos가 채워짐
2. Cognitive skip — structured_query.tasks가 비어 명확화 질문 생성
3. Factual — FACTUAL_LOOKUP 단독 → LLM 직답
4. Error — halt된 경우 format=ERROR

---

## 5. AgentState Contract

`AgentState`는 LangGraph `TypedDict(total=False)` — 모든 필드 optional. 각 레이어가 자신의 필드만 업데이트하고 Command로 hand-off.

### 5.1 초기 State (WebSocket 진입 시)

```python
# backend/api_v2/ws_agent.py — query 메시지 수신 시
initial_state = {
    "session_id": thread_id,
    "user_input": query_text,
    "language": "ko",
}
config = {"configurable": {"thread_id": thread_id}}

async for chunk in agent.astream(initial_state, config=config):
    # layer_start / layer_complete / interrupt / complete / error emit
    ...
```

> v1의 `create_initial_state()` 헬퍼는 v2에서 **제거됨**. LangGraph `astream()`에 dict를 직접 전달한다.

### 5.2 필드 정의

[DATA_MODELS_poc.md §12 AgentState](DATA_MODELS_poc.md#12-agentstate) 참조.

요약:
- `user_input` / `language` / `session_id` — 입력
- `structured_query` — Cognitive 산출
- `plan` — Planning 산출
- `execution_result` / `execution_progress` — Execution 산출
- `response` — Response 산출
- `error` / `trace` / `hitl_pending` — 횡단

### 5.3 세션/대화 모델 (Sprint 13~15 예정)

현재 `session_id`는 **단일 쿼리(turn) 단위**이며, LangGraph Checkpointer의 `thread_id`와 동일하다. Sprint 13/15에서 아래로 확장 예정:

| 필드 | 의미 | Sprint |
|------|------|--------|
| `user_id` | 멀티 유저 식별 | 13 Foundation (코드 완료) / 통합 I6~I12 진행 중 |
| `conversation_id` | 채팅방 단위 | 13 재설계 |
| `turn_id` | 쿼리 단위 | 13 재설계 |
| `conversation_history` | 최근 N턴 요약 (Cognitive 주입) | 15 MemoryManager |

---

## 6. HITL Contract

### 6.1 interrupt 타입 2종 (현재 구현)

v2 코드의 interrupt는 **2종만 구현**되어 있다. `backend/app/dream_agent/workflow_managers/hitl_manager/manager.py`의 `HITLManager`가 PM 역할을 담당한다.

| type | 발생 시점 | payload |
|------|----------|---------|
| `plan_review` | Planning 종료 직후 | `{type, plan: plan_dict, message}` |
| `execution_pause` | Execution Phase 사이 (사용자 pause 요청 시) | `{type, progress: snapshot}` |

### 6.2 Resume (사용자 응답)

```python
# ws_hitl에서 hitl_response 수신 → LangGraph Command(resume) 전달
async for chunk in agent.astream(
    LGCommand(resume={"action": "approve"}),   # 또는 "reject" / "modify"
    config=config,
):
    ...
```

### 6.3 자동 우회 (Sprint 12)

사용자가 Cognitive/Planning 중 pause를 누르면 `plan_review`를 자동 approve하고, 다음 Phase 직전 `execution_pause`로 멈춘다.

### 6.4 Todo 수정 흐름 (Cascade 무효화)

```
ws_hitl.todo_modify / todo_delete / todo_add 수신
    ↓
hitl.handle_todo_edit/delete/add(session_id, ...)
    ↓
todo_manager.calculate_cascade(plan, edited_todo_id)
    ↓
completed_todos에서 invalidated 제거 → phases 재구성
    ↓
사용자 승인 → execution_pause에서 resume
```

### 6.5 Sprint 14 예정 HITL 확장

| interrupt type | 용도 | 상태 |
|----------------|------|------|
| `approval` | 개별 Todo 실행 전 승인 (`requires_approval=true`인 Tool) | ⚠️ Sprint 14 |
| `clarification` | Cognitive 모호성 → 재질의 | ⚠️ Sprint 14 |
| `input` | 사용자 추가 입력 요청 (기간, 채널 선택 등) | ⚠️ Sprint 14 |
| `todo_edit_nl` | 자연어로 Todo 수정 (plan_editor LLM) | ⚠️ Sprint 14 |

---

## 7. Error Contract

### 7.1 에러 전파 방식

v2 코드는 **`backend/app/core/errors.py`에 공식 ErrorCode/ErrorCategory enum을 정의**하고 있으며, 레이어 내부에서는 `AgentError` 및 5개 하위 예외(`SessionError`/`LayerError`/`ExecutionError`/`HITLError`/`SystemError`)를 raise한다. WebSocket 핸들러가 catch하여 `{"type": "error", "data": {"code": "E____", "message": ..., "details": ...}}` 이벤트로 변환한다.

```python
# backend/app/core/errors.py
from app.core.errors import ErrorCode, AgentError

raise AgentError(
    code=ErrorCode.TOOL_TIMEOUT,
    details={"todo_id": todo.id, "timeout_sec": tool_spec.timeout_sec},
)
# → to_detail() → ErrorDetail(code="E3004", message="도구 실행 시간이 초과되었습니다.", ...)
```

### 7.2 ErrorCategory (5종)

```python
class ErrorCategory(str, Enum):
    SESSION   = "SESSION"      # E1xxx
    LAYER     = "LAYER"        # E2xxx
    EXECUTION = "EXECUTION"    # E3xxx  (Tool 실행)
    HITL      = "HITL"         # E4xxx
    SYSTEM    = "SYSTEM"       # E5xxx
```

### 7.3 ErrorCode (25종)

| 코드 | 이름 | 카테고리 |
|------|------|---------|
| E1001 | SESSION_NOT_FOUND | SESSION |
| E1002 | SESSION_EXPIRED | SESSION |
| E1003 | SESSION_INVALID_STATE | SESSION |
| E1004 | SESSION_LIMIT_EXCEEDED | SESSION |
| E2001 | COGNITIVE_CLASSIFICATION_FAILED | LAYER |
| E2002 | COGNITIVE_AMBIGUOUS_INTENT | LAYER |
| E2101 | PLANNING_GENERATION_FAILED | LAYER |
| E2102 | PLANNING_VALIDATION_FAILED | LAYER |
| E2103 | PLANNING_CIRCULAR_DEPENDENCY | LAYER |
| E2201 | EXECUTION_FAILED | LAYER |
| E2202 | EXECUTION_TIMEOUT | LAYER |
| E2203 | EXECUTION_ALL_RETRIES_EXHAUSTED | LAYER |
| E2301 | RESPONSE_GENERATION_FAILED | LAYER |
| E3001 | TOOL_NOT_FOUND | EXECUTION |
| E3002 | TOOL_PARAMETER_INVALID | EXECUTION |
| E3003 | TOOL_EXECUTION_ERROR | EXECUTION |
| E3004 | TOOL_TIMEOUT | EXECUTION |
| E3005 | TOOL_EXTERNAL_API_ERROR | EXECUTION |
| E4001 | HITL_TIMEOUT | HITL |
| E4002 | HITL_INVALID_ACTION | HITL |
| E4003 | HITL_ALREADY_RESPONDED | HITL |
| E4004 | HITL_CANCELLED | HITL |
| E5001 | DATABASE_ERROR | SYSTEM |
| E5002 | LLM_API_ERROR | SYSTEM |
| E5003 | INTERNAL_ERROR | SYSTEM |
| E5004 | VALIDATION_ERROR | SYSTEM |
| E5005 | RATE_LIMIT_EXCEEDED | SYSTEM |

각 코드의 한글 메시지 매핑은 `errors.py`의 `ERROR_MESSAGES` dict 참조.

### 7.4 ErrorDetail 직렬화

```python
class ErrorDetail(BaseModel):
    code: str                   # "E3004" 등 코드 문자열
    message: str                # ERROR_MESSAGES의 한글
    details: Optional[dict] = None
    layer: Optional[str] = None     # "cognitive"/"planning"/"execution"/"response"
    todo_id: Optional[str] = None
```

WebSocket `error` 이벤트의 `data` 필드는 이 구조를 그대로 직렬화한 것이다.

### 7.5 WS catch-all 처리

위 공식 ErrorCode로 매핑되지 않는 예외는 `ws_agent.py` catch-all에서 `ErrorCode.INTERNAL_ERROR` (E5003)로 변환되어 전송된다.

### 7.3 에러 응답 포맷 (WebSocket)

```typescript
interface WsErrorEvent {
  type: "error";
  session_id: string;
  timestamp: string;        // ISO 8601
  data: {
    code: string;
    message: string;
    details?: object;       // 선택 (예: {hitl_request_id, stage, reason})
  };
}
```

---

## 8. Validation Rules

### 8.1 현재 적용 중

| 규칙 | 값 | 소스 |
|------|---|------|
| 사용자당 동시 실행 쿼리 | `MAX_CONCURRENT_TURNS_PER_USER = 3` | `Settings` |
| 사용자당 WebSocket 연결 | `MAX_WS_CONNECTIONS_PER_USER = 5` | `Settings` |
| 대화 히스토리 기본/최대 | `DEFAULT_HISTORY_LIMIT = 3`, `MAX_HISTORY_LIMIT = 10` | `Settings` |
| 채팅방 제목 길이 | `TITLE_MAX_LENGTH = 15` | `Settings` |
| HITL 타임아웃 | `HITL_TIMEOUT_SEC = 300` | `Settings` |
| Execution 타임아웃 | `EXECUTION_TIMEOUT_SEC = 300` | `Settings` |
| Execution 최대 병렬 | `EXECUTION_MAX_PARALLEL = 5` | `Settings` |

### 8.2 Sprint 14/15 예정

| 필드 | 규칙 | Sprint |
|------|------|--------|
| `user_input` | 1~10,000자, strip 후 빈 문자열 불가 | 14 (Pydantic 스키마 도입 시) |
| `language` | `"ko"`/`"en"`/`"ja"` | 14 |
| `conversation_id` / `turn_id` | UUID v4 | 13 재설계 |
| 채팅방 수 제한 | user_id당 10개 | 15 |
| 메시지 길이 | 1~10,000자 | 15 |
| session 소유권 | `conversations.user_id == user_id` 검증 | 14 (auth) |

---

## 9. 화면-에이전트 연결 매트릭스

> FE 화면의 버튼/트리거가 어떤 에이전트를 호출하는지 정의. 실제 라우팅은 Planning의 3-stage LLM이 수행한다.

| 화면 | 버튼/트리거 | 예상 경로 | 핵심 TaskType |
|------|------------|-----------|-----------------|
| 대시보드 | "전체 분석 업데이트" | analysis_team (collection+preprocessing+analysis) | DATA_COLLECTION + SENTIMENT_ANALYSIS |
| 대시보드 | "상세 분석 보기" | analysis_team | TREND_ANALYSIS |
| ROAS분석 | "상세 분석 시작" | analysis_team | TREND_ANALYSIS + INSIGHT_GENERATION |
| 소재분석 | "AI 소재 생성" | analysis + creative_team | SENTIMENT + IMAGE_GENERATION |
| 소재분석 | "A/B 테스트 시작" | analysis_team | CAUSAL_ANALYSIS |
| 소재분석 | "영상 스토리보드" | analysis + creative_team | VIDEO_STORYBOARD |
| 트렌드분석 | "소재 기획 시작" | analysis + creative_team | TREND_ANALYSIS + IMAGE_GENERATION |
| 비용최적화 | "AI 예산 재배분" | analysis_team | BUDGET_OPTIMIZATION |
| 리포트 | "생성" | analysis + report_agent + pdf_agent | REPORT_GENERATION |
| 채팅 | 자유 대화 | 전체 (Planning 결정) | — |

> 상세 Tool 구성은 [execution_agent_function_list_v0.4.md](execution_agent_function_list_v0.4.md) (실제 v0.6) 참조.

---

## Change Log

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| 1.0 | 2026-04-06 | POC 초판. 멀티채팅세션, 메모리, 미리보기, 멀티플렉싱 WS |
| 1.1 | 2026-04-10 | §12 화면-에이전트 연결 매트릭스 추가 |
| 1.2 | 2026-04-22 | §8.4 Execution Layer I/O 갱신 — ready_todos 단위, determine_strategy 자동 결정 |
| 1.3 | 2026-04-22 | Cognitive V3 / Planning V3 반영 — 입력 정규화/validator/재분류 루프/clarifier, Planning 3단계 생성/validator 재생성 루프 |
| **2.0.1** | **2026-04-22** | **v2.0 코드 정합성 정정.** §7 Error Contract를 **실제 `backend/app/core/errors.py`의 ErrorCategory(5종) + ErrorCode(25종, E1xxx~E5xxx) + AgentError/ErrorDetail**로 교체. v2.0에서 "enum 없음 / Sprint 14 예정"이라 잘못 주장했던 부분 정정 — 이미 공식 enum이 완전 구현되어 있음. WS error 이벤트 `data`의 구조(code/message/details/layer/todo_id)를 ErrorDetail 직렬화 결과로 명시. |
| **2.0** | **2026-04-22** | **v2 아키텍처 전면 재작성 (Breaking).** 코드와 1:1 매핑이 목표. **삭제**: `/api/v1/chat/sessions` REST 엔드포인트 전체, `POST /api/v1/agent/run` 동기 실행, HITL REST 5종, 메모리 REST, 미리보기 REST, `create_initial_state()` 헬퍼 참조, v1 Cognitive/Planning/Execution/Response I/O (Intent/CognitiveInput/CognitiveOutput/PlanningInput). **신규/교체**: §2 `/ws/agent` + `/ws/hitl` 2채널 현재 구현 명시, §3 REST는 Sprint 15 예정 표로 정리, §4 Layer Contract v2(cognitive_stage→structured_query, planning_stage 3-stage + plan_review interrupt, execution_stage PM 패턴 + execution_pause interrupt, response_stage), §5 AgentState 초기화를 `astream(dict, config)` 직접 주입 방식으로, §6 HITL interrupt 2종(plan_review/execution_pause) 구현 명시, `approval`/`clarification`/`input`/`todo_edit_nl`은 ⚠️ Sprint 14 예정, §7 Error Contract 문자열 키워드 관례 + Sprint 14 enum화 예정, §8 Validation 실제 Settings 7개 필드 + Sprint 14/15 예정. §9 화면-에이전트 매트릭스를 TaskType 기준으로 재정리. |

---

*Related: [DATA_MODELS_poc.md](DATA_MODELS_poc.md) v2.0 | [WEBSOCKET_PROTOCOL_poc.md](WEBSOCKET_PROTOCOL_poc.md) v2.0*
