# WebSocket Protocol Specification — ADALLPIN POC

**Version**: 2.0.1 | **Date**: 2026-04-22 | **Status**: Active — POC (v2 architecture)
**기준 코드**: `backend/api_v2/ws_agent.py`, `backend/api_v2/ws_hitl.py`, `backend/api_v2/connection_manager.py`

> **v2.0 Breaking Change**: v1.3까지는 `/ws/stream` + `/ws/hitl` 2채널에 `workflow_started`/`todo_started`/`todo_completed`/`todo_failed`/`step_preview`/`session_paused`/`memory_compressed`/`control_ack` 등 풍부한 이벤트 세트를 명세했다. 실제 구현은 **`/ws/agent` + `/ws/hitl`** 이름에 **더 축소된 이벤트 세트**로 수렴되었다. 본 문서는 **현재 구현된 이벤트만 포함**하고, 미구현은 ⚠️ Sprint 예정으로 표시한다.
>
> v1 레거시 이벤트(workflow_started/todo_started/todo_completed/todo_failed/session_paused/session_resumed/session_deleted/memory_compressed/control_ack 등)는 삭제되었다. 과거 기록은 Change Log 및 Git 히스토리 v1.3 참고.

---

## 목차

1. [Overview — 멀티플렉싱 아키텍처](#1-overview--멀티플렉싱-아키텍처)
2. [채널 1: `/ws/agent`](#2-채널-1-wsagent)
3. [채널 2: `/ws/hitl`](#3-채널-2-wshitl)
4. [공통 메시지 포맷](#4-공통-메시지-포맷)
5. [Agent 채널 이벤트 상세](#5-agent-채널-이벤트-상세)
6. [HITL 채널 메시지 상세](#6-hitl-채널-메시지-상세)
7. [연결 관리](#7-연결-관리)
8. [시나리오](#8-시나리오)
9. [백엔드 구현](#9-백엔드-구현)
10. [프론트엔드 통합](#10-프론트엔드-통합)
11. [보안](#11-보안)

---

## 1. Overview — 멀티플렉싱 아키텍처

### 1.1 엔드포인트

| 채널 | 엔드포인트 | 방향 |
|------|-----------|------|
| Agent 이벤트 | `ws://host/ws/agent?user_id={id}` | Server → Client (주) |
| HITL 제어 | `ws://host/ws/hitl?user_id={id}` | 양방향 |

- `user_id`는 Query 파라미터. 현재 기본값 `"demo"` (`Settings.DEFAULT_USER_ID`).
- URL에 `session_id`/`thread_id` 없음 — 메시지 내부의 `session_id`/`thread_id`로 FE가 라우팅한다.

### 1.2 멀티플렉싱 원리 (user_id 기반 fan-out)

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (AE)                            │
│                                                                 │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐                  │
│  │  채팅방 A   │ │  채팅방 B   │ │  채팅방 C   │                  │
│  │ thread_A   │ │ thread_B   │ │ thread_C   │                  │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘                  │
│        └──────────────┼──────────────┘                          │
│                       │                                         │
│         ┌─────────────▼──────────────┐                          │
│         │   메시지 라우터 (FE)        │                          │
│         │   msg.session_id로 분배     │                          │
│         └─────────────┬──────────────┘                          │
│     /ws/agent (n개)   │   /ws/hitl (n개)                        │
└───────────────────────┼─────────────────────────────────────────┘
                        │
┌───────────────────────┼─────────────────────────────────────────┐
│                       │              Backend                     │
│         ┌─────────────▼──────────────┐                          │
│         │  ConnectionManager          │                          │
│         │  Dict[user_id, list[WS]]    │  ← fan-out broadcast     │
│         └─────────────┬──────────────┘                          │
│                       │                                         │
│    ┌──────────────────┼──────────────────┐                      │
│    ▼                  ▼                  ▼                      │
│  LangGraph          LangGraph          LangGraph               │
│  thread_A           thread_B           thread_C                │
└─────────────────────────────────────────────────────────────────┘
```

연결 상한은 `MAX_WS_CONNECTIONS_PER_USER = 5` (Settings). 초과 시 가장 오래된 연결 닫음.

---

## 2. 채널 1: `/ws/agent`

### 2.1 연결

```
ws://host/ws/agent?user_id=demo
```

연결 시 서버가 `connected` 이벤트를 1회 송신하며 부가 인증 메시지는 현재 없다 (⚠️ JWT는 Sprint 14 예정).

### 2.2 Client → Server 메시지

| type | data | 설명 |
|------|------|------|
| `query` | `{text: str, thread_id?: str}` | 자연어 쿼리 — agent 실행 트리거 |
| `ping` | — | heartbeat (서버 `pong`으로 응답) |

> ⚠️ **Sprint 14 예정**: `control_pause` / `control_resume` / `control_cancel` / `control_skip` 등 명시적 제어 명령은 현재 `/ws/hitl`에서 `pause`/`resume` 메시지로만 지원된다. agent 채널에는 없음.

### 2.3 Server → Client 이벤트 (현재 구현)

| type | 발생 시점 | 주요 data |
|------|---------|---------|
| `connected` | 연결 직후 1회 | `{session_id, user_id}` |
| `layer_start` | 각 레이어 진입 | `{layer}` |
| `layer_complete` | 각 레이어 완료 | `{layer, output}` |
| `todo_start` | Phase 내 Todo 실행 시작 | `{todo_id, tool, agent, task_type}` |
| `todo_complete` | Todo 실행 완료 | `{todo_id, tool, status, data_summary}` |
| `progress` | Phase 완료마다 | `{completed, total, percent, phase, phases_total}` |
| `complete` | 전체 workflow 성공 종료 | `{response: ResponsePayload}` |
| `error` | 예외 또는 halt | `{code, message, details?}` |
| `pong` | `ping`에 대한 응답 | — |

> ⚠️ **미구현 (Sprint 14~15 예정)**: `workflow_started`, `todo_failed` (현재는 `error`로 통합), `step_preview` (Tool별 미리보기 카드), `session_paused`/`session_resumed`/`session_deleted`, `memory_compressed`, `control_ack`, `token_stream` (response LLM 토큰 스트리밍).

---

## 3. 채널 2: `/ws/hitl`

### 3.1 연결

```
ws://host/ws/hitl?user_id=demo
```

### 3.2 Client → Server 메시지

| type | data | 설명 |
|------|------|------|
| `hitl_response` | `{request_id, action: "approve"\|"reject"\|"modify", value?, comment?}` | Plan 승인/거부/수정 응답 (interrupt resume) |
| `todo_modify` | `{request_id, todo_id, changes}` | Todo 수정 요청 |
| `todo_delete` | `{request_id, todo_id}` | Todo 삭제 |
| `todo_add` | `{request_id, new_todo}` | Todo 추가 |
| `pause` | `{session_id}` | 사용자 pause 요청 |
| `resume` | `{session_id}` | 재개 요청 |
| `ping` | — | heartbeat |

### 3.3 Server → Client 이벤트

| type | data | 설명 |
|------|------|------|
| `connected` | `{channel: "hitl", user_id}` | 연결 직후 1회 |
| `hitl_ack` | `{request_id, action, accepted: bool}` | Client → Server 메시지 처리 결과 |
| `pong` | — | ping 응답 |
| `error` | `{message}` | 오류 |

> ⚠️ **미구현 (Sprint 14 예정)**: `hitl_plan_review`/`hitl_approval_request`/`hitl_clarification_request`/`hitl_input_request` 서버 → 클라이언트 HITL 요청 이벤트는 현재 없다. 대신 `/ws/agent`에서 `interrupt()`가 발생하면 LangGraph 내부 상태에서 `graph_state.tasks[0].interrupts[0].value`를 조회하여 `plan_review` 또는 `execution_pause` payload를 얻는다. 이 통지 이벤트의 WebSocket 정식화는 Sprint 14 예정.

### 3.4 현재 HITL 흐름

```
/ws/agent 에서 astream 중 __interrupt__ 감지
  ↓
agent_v2 핸들러가 graph_state.tasks[0].interrupts[0].value 추출
  ↓
서버가 FE에 통지 (현재는 /ws/agent 상에서 interrupt 관련 데이터 포함한
                 layer_complete 또는 별도 통지 방식 — Sprint 14 정식화 예정)
  ↓
사용자가 /ws/hitl → hitl_response 송신
  ↓
ws_hitl 핸들러가 agent.astream(LGCommand(resume=...), config)로 재개
  ↓
/ws/agent 에서 다음 이벤트 재개
```

---

## 4. 공통 메시지 포맷

```typescript
interface BaseMessage {
  type:        string;       // 이벤트 타입
  session_id?: string;       // thread_id와 동일 값 (멀티플렉싱 라우팅 키)
  timestamp?:  string;       // ISO 8601
  data?:       any;
}
```

- 모든 서버 → 클라이언트 이벤트에 `session_id` 포함 (FE 라우팅용).
- `timestamp`는 `datetime.now(timezone.utc).isoformat()` 형식.

---

## 5. Agent 채널 이벤트 상세

### 5.1 `connected`

```json
{
  "type": "connected",
  "session_id": "thread_abc123",
  "user_id": "demo",
  "timestamp": "2026-04-22T10:00:00Z"
}
```

### 5.2 `layer_start` / `layer_complete`

```json
{
  "type": "layer_start",
  "session_id": "thread_abc123",
  "timestamp": "2026-04-22T10:00:01Z",
  "data": { "layer": "cognitive" }
}
```

```json
{
  "type": "layer_complete",
  "session_id": "thread_abc123",
  "timestamp": "2026-04-22T10:00:02Z",
  "data": {
    "layer": "cognitive",
    "output": {
      "structured_query": {
        "targets": { "brand": "블루밍글로우", "source": "naver" },
        "goal": { "type": "answer", "output_format": "text", "depth": "brief" },
        "tasks": [{ "id": "sentiment_analysis", "priority": 1 }],
        "meta": { "confidence": 0.92, "ambiguity": { "is_ambiguous": false } }
      }
    }
  }
}
```

`layer`가 `"planning"`인 경우 `output.plan` (Plan 전체 dict), `"execution"`인 경우 `output.execution_result`, `"response"`인 경우 `output.response`가 들어간다. 상세 스키마는 DATA_MODELS_poc v2.0 참조.

### 5.3 `todo_start` / `todo_complete`

```json
{
  "type": "todo_start",
  "session_id": "thread_abc123",
  "timestamp": "2026-04-22T10:00:10Z",
  "data": {
    "todo_id": "todo_001",
    "task_type": "data_collection",
    "agent": "collection_agent",
    "tool": "naver_collector"
  }
}
```

```json
{
  "type": "todo_complete",
  "session_id": "thread_abc123",
  "timestamp": "2026-04-22T10:00:40Z",
  "data": {
    "todo_id": "todo_001",
    "tool": "naver_collector",
    "status": "completed",
    "is_mock": false,
    "duration_ms": 30000
  }
}
```

### 5.4 `progress`

Phase 완료마다 1회.

```json
{
  "type": "progress",
  "session_id": "thread_abc123",
  "timestamp": "2026-04-22T10:00:45Z",
  "data": {
    "completed": 2,
    "total": 5,
    "percent": 40,
    "phase": 2,
    "phases_total": 4
  }
}
```

### 5.5 `complete`

전체 workflow 성공 종료.

```json
{
  "type": "complete",
  "session_id": "thread_abc123",
  "timestamp": "2026-04-22T10:02:00Z",
  "data": {
    "response": {
      "format": "text",
      "text": "블루밍글로우 리뷰 감성 분석 결과 — 긍정 60%, 중립 20%, 부정 20%",
      "summary": "전반적으로 긍정 우세",
      "next_actions": ["구체 키워드 분석", "부정 리뷰 원인 추정"],
      "attachments": [],
      "meta": {
        "tools_used": ["naver_collector", "format_normalizer", "text_preprocessor", "sentiment_analyzer"],
        "completed_todos": 4,
        "total_duration_ms": 12700
      }
    }
  }
}
```

### 5.6 `error`

```json
{
  "type": "error",
  "session_id": "thread_abc123",
  "timestamp": "2026-04-22T10:01:00Z",
  "data": {
    "code": "E3004",
    "message": "도구 실행 시간이 초과되었습니다.",
    "details": { "todo_id": "todo_001", "timeout_sec": 300 },
    "layer": "execution",
    "todo_id": "todo_001"
  }
}
```

**ErrorCode 체계** — `backend/app/core/errors.py`의 `ErrorCode` enum(25종, E1xxx~E5xxx)이 공식 소스다. 5개 카테고리:

| 카테고리 | 범위 | 대표 코드 |
|---------|------|---------|
| SESSION | E1xxx | SESSION_NOT_FOUND(E1001), SESSION_EXPIRED(E1002), SESSION_INVALID_STATE(E1003), SESSION_LIMIT_EXCEEDED(E1004) |
| LAYER | E2xxx | COGNITIVE_CLASSIFICATION_FAILED(E2001), COGNITIVE_AMBIGUOUS_INTENT(E2002), PLANNING_GENERATION_FAILED(E2101), PLANNING_VALIDATION_FAILED(E2102), PLANNING_CIRCULAR_DEPENDENCY(E2103), EXECUTION_FAILED(E2201), EXECUTION_TIMEOUT(E2202), RESPONSE_GENERATION_FAILED(E2301) |
| EXECUTION(Tool) | E3xxx | TOOL_NOT_FOUND(E3001), TOOL_PARAMETER_INVALID(E3002), TOOL_EXECUTION_ERROR(E3003), TOOL_TIMEOUT(E3004), TOOL_EXTERNAL_API_ERROR(E3005) |
| HITL | E4xxx | HITL_TIMEOUT(E4001), HITL_INVALID_ACTION(E4002), HITL_ALREADY_RESPONDED(E4003), HITL_CANCELLED(E4004) |
| SYSTEM | E5xxx | DATABASE_ERROR(E5001), LLM_API_ERROR(E5002), INTERNAL_ERROR(E5003), VALIDATION_ERROR(E5004), RATE_LIMIT_EXCEEDED(E5005) |

전체 25개 코드 목록과 한글 메시지 매핑은 [INTERFACE_CONTRACT_poc.md §7.3](INTERFACE_CONTRACT_poc.md#73-errorcode-25종) 참조.

> ⚠️ **interrupt 관련 에러 코드는 아직 공식 enum에 추가되지 않았다**. 현재 Checkpoint 복원 실패 등은 `INTERNAL_ERROR`(E5003)로 전파되며, 전용 코드(INTERRUPT_RESUME_FAILED 등) 추가는 Sprint 14 HITL 고도화 시 검토.

### 5.7 `pong`

```json
{
  "type": "pong",
  "timestamp": "2026-04-22T10:00:30Z"
}
```

---

## 6. HITL 채널 메시지 상세

### 6.1 Plan 승인/거부/수정 — `hitl_response`

Client → Server:

```json
{
  "type": "hitl_response",
  "data": {
    "request_id": "hitl_uuid_001",
    "action": "approve"
  }
}
```

Server → Client (ack):

```json
{
  "type": "hitl_ack",
  "timestamp": "2026-04-22T10:00:05Z",
  "data": {
    "request_id": "hitl_uuid_001",
    "action": "approve",
    "accepted": true
  }
}
```

### 6.2 Todo 수정 — `todo_modify` / `todo_delete` / `todo_add`

```json
// 수정
{
  "type": "todo_modify",
  "data": {
    "request_id": "hitl_uuid_002",
    "todo_id": "todo_003",
    "changes": { "tool_params": { "period": "30d" } }
  }
}

// 삭제
{
  "type": "todo_delete",
  "data": {
    "request_id": "hitl_uuid_003",
    "todo_id": "todo_003"
  }
}

// 추가
{
  "type": "todo_add",
  "data": {
    "request_id": "hitl_uuid_004",
    "new_todo": {
      "id": "todo_006",
      "task_type": "keyword_extraction",
      "tool": "keyword_extractor",
      "depends_on": ["todo_002"]
    }
  }
}
```

이들은 `hitl_manager.handle_todo_edit/delete/add()` → `todo_manager.calculate_cascade()`로 처리되며, 영향받는 downstream Todo의 `completed_todos`가 무효화된다 (Cascade 무효화). 서버는 `hitl_ack`으로 응답.

### 6.3 Pause / Resume

```json
{ "type": "pause",  "data": { "session_id": "thread_abc123" } }
{ "type": "resume", "data": { "session_id": "thread_abc123" } }
```

- `pause` 수신 → `hitl_manager.request_pause(session_id)` → 다음 Phase 직전 `execution_pause` interrupt 발생
- `resume` 수신 → LangGraph `Command(resume={...})` 전달 → 다음 Phase 실행

### 6.4 현재 interrupt payload (서버 내부)

interrupt 이벤트는 `/ws/agent` astream 결과에서 `__interrupt__` 감지로 추출되며, FE 통지 방식은 Sprint 14에서 정식화 예정이다.

**plan_review**:
```python
interrupt({
    "type": "plan_review",
    "plan": plan_dict,
    "message": f"{len(plan.todos)}개 Todo 실행 계획이 생성되었습니다.",
})
```

**execution_pause**:
```python
interrupt({
    "type": "execution_pause",
    "progress": hitl.get_progress_snapshot(session_id),
    # progress = { phases, current_phase, completed_todos, status, paused_at_phase }
})
```

> ⚠️ **Sprint 14 예정**: `approval` / `clarification` / `input` interrupt 타입 확장.

---

## 7. 연결 관리

### 7.1 Heartbeat

| 메시지 | 주기 / 타임아웃 |
|--------|----------------|
| Client `ping` → Server `pong` | 현재 구현 |
| Server `ping` → Client `pong` | ⚠️ 미구현 (FE 주도 heartbeat) |

### 7.2 재연결

현재 LangGraph Checkpointer는 AsyncPostgresSaver(Sprint 11)로 구현되어 있어, 동일 `thread_id`로 astream을 다시 호출하면 중단된 지점부터 재개된다. WebSocket 재연결 시 FE는 마지막 `thread_id`를 보존했다가 해당 `thread_id`로 resume.

> ⚠️ **Sprint 14 예정**: `resume` 메시지 기반 멀티세션 message buffer 재전송 로직.

### 7.3 Close Codes

현재 코드는 비정상 종료 시 WebSocket 표준 close code(1000/1011)를 사용한다.

| Code | 의미 |
|------|------|
| 1000 | 정상 종료 |
| 1011 | 서버 내부 오류 |

> ⚠️ **Sprint 14 예정**: `4401`(auth timeout)/`4403`(invalid origin)/`4408`(ping timeout)/`4500`(server error) 등 커스텀 코드 도입.

---

## 8. 시나리오

### 8.1 시나리오 A: 단순 분석 — "블루밍글로우 리뷰 감성 어때?"

```
Client → /ws/agent  query { text: "블루밍글로우 리뷰 감성 어때?" }

Server → Client (/ws/agent):
  connected       { session_id: "thread_001", user_id: "demo" }
  layer_start     { layer: "cognitive" }
  layer_complete  { layer: "cognitive", output: { structured_query: {...} } }
  layer_start     { layer: "planning" }
  layer_complete  { layer: "planning", output: { plan: { todos: [4개] } } }

  ← interrupt("plan_review") 발생 → FE 모달 표시

Client → /ws/hitl   hitl_response { request_id, action: "approve" }
Server → /ws/hitl   hitl_ack      { request_id, accepted: true }

Server → /ws/agent (재개):
  layer_start   { layer: "execution" }
  todo_start    { todo_id: "todo_001", tool: "naver_collector" }
  todo_complete { todo_id: "todo_001", status: "completed" }
  progress      { completed: 1, total: 4, phase: 1, phases_total: 4 }
  todo_start    { todo_id: "todo_002", tool: "format_normalizer" }
  todo_complete ...
  progress      { completed: 4, total: 4 }
  layer_complete { layer: "execution", output: { execution_result: {...} } }
  layer_start    { layer: "response" }
  layer_complete { layer: "response", output: { response: {...} } }
  complete       { response: { format: "text", text: "...", meta: {...} } }
```

### 8.2 시나리오 B: Cognitive 모호 — "분석해줘"

```
Client → /ws/agent  query { text: "분석해줘" }

Server → /ws/agent:
  connected       { session_id: "thread_002" }
  layer_start     { layer: "cognitive" }
  layer_complete  {
    layer: "cognitive",
    output: {
      structured_query: {
        targets: { brand: null },
        tasks: [],                                   // ← 비어있음
        meta: { confidence: 0.40,
                ambiguity: { is_ambiguous: true,
                             severity: "high",
                             clarification_question: "어떤 브랜드를 분석할까요?" },
                missing: ["target", "task_spec"] }
      }
    }
  }
  // Planning/Execution 스킵
  layer_start     { layer: "response" }
  layer_complete  { layer: "response",
                    output: { response: {
                      format: "text",
                      text: "어떤 브랜드/제품의 리뷰를 어느 기간 동안 분석할까요?"
                    } } }
  complete        { response: { format: "text", ... } }
```

### 8.3 시나리오 C: Execution Pause / Resume

```
Server → /ws/agent:
  layer_start     { layer: "execution" }
  todo_complete   { todo_id: "todo_001" }
  progress        { completed: 1, total: 4, phase: 1, phases_total: 4 }

Client → /ws/hitl   pause { session_id: "thread_003" }
Server → /ws/hitl   hitl_ack { action: "pause", accepted: true }

  ← 다음 Phase 직전 interrupt("execution_pause") 발생

Client → /ws/hitl   resume { session_id: "thread_003" }
Server → /ws/hitl   hitl_ack { action: "resume", accepted: true }

Server → /ws/agent (재개):
  todo_start      { todo_id: "todo_002" }
  ...
```

### 8.4 시나리오 D: Todo 수정 (Cascade 무효화)

```
interrupt("execution_pause") 상태에서:

Client → /ws/hitl   todo_modify { todo_id: "todo_003",
                                   changes: { tool_params: { period: "30d" } } }
Server:
  hitl_manager.handle_todo_edit → todo_manager.calculate_cascade
  → completed_todos에서 todo_004, todo_005 invalidate
  → phases 재구성
Server → /ws/hitl   hitl_ack { request_id, accepted: true }

Client → /ws/hitl   resume { session_id: ... }

Server → /ws/agent (재개, todo_003부터 재실행):
  todo_start      { todo_id: "todo_003" }
  ...
```

### 8.5 시나리오 E: interrupt resume 실패

```
Client → /ws/hitl   hitl_response { request_id, action: "approve" }
Server: LangGraph Command(resume) 호출 → Checkpoint 미발견

Server → /ws/agent:
  error {
    code: "E5003",                    // INTERNAL_ERROR (현재 공식 코드)
    message: "내부 서버 오류가 발생했습니다.",
    details: {
      hitl_request_id: "hitl_uuid_001",
      stage: "plan_review",
      reason: "checkpoint_not_found"
    },
    layer: "execution"
  }
```

> ⚠️ interrupt resume 실패 전용 ErrorCode는 현재 미정의. 공식 enum 확장은 Sprint 14 예정.

---

## 9. 백엔드 구현

### 9.1 ConnectionManager — user_id 기반 fan-out

```python
# backend/api_v2/connection_manager.py
class ConnectionManager:
    _connections: dict[str, list[Any]] = {}   # user_id → list[WebSocket]

    async def connect(self, user_id: str, websocket):
        self._connections.setdefault(user_id, []).append(websocket)

    async def disconnect(self, user_id: str, websocket):
        if user_id in self._connections:
            self._connections[user_id] = [
                w for w in self._connections[user_id] if w is not websocket
            ]

    async def broadcast_to_user(self, user_id: str, message: dict):
        dead = []
        for ws in self._connections.get(user_id, []):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            await self.disconnect(user_id, ws)
```

### 9.2 `/ws/agent` 핸들러 (골격)

```python
# backend/api_v2/ws_agent.py
@router.websocket("/ws/agent")
async def ws_agent(websocket: WebSocket, user_id: str = Query("demo")):
    await websocket.accept()
    await conn_manager.connect(user_id, websocket)
    await websocket.send_json({
        "type": "connected",
        "session_id": None,
        "user_id": user_id,
        "timestamp": now_iso(),
    })

    try:
        while True:
            msg = await websocket.receive_json()
            msg_type = msg.get("type")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "timestamp": now_iso()})
                continue

            if msg_type == "query":
                query_text = msg["text"]
                thread_id = msg.get("thread_id") or make_thread_id(None, None)
                await _run_agent(websocket, user_id, thread_id, query_text)

    except WebSocketDisconnect:
        await conn_manager.disconnect(user_id, websocket)


async def _run_agent(websocket, user_id, thread_id, query_text):
    initial_state = {
        "session_id": thread_id,
        "user_input": query_text,
        "language": "ko",
    }
    config = {"configurable": {"thread_id": thread_id}}

    try:
        async for chunk in agent.astream(initial_state, config=config):
            # LangGraph의 노드별 출력에서 layer_start/complete/todo 이벤트 유도
            await _emit_events_from_chunk(websocket, thread_id, chunk)

            if "__interrupt__" in chunk:
                # FE에 interrupt 발생 통지 (현재 구현 상세는 코드 참조)
                ...

        await websocket.send_json({
            "type": "complete",
            "session_id": thread_id,
            "timestamp": now_iso(),
            "data": {"response": final_response_dict},
        })
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "session_id": thread_id,
            "timestamp": now_iso(),
            "data": {"code": "INTERNAL_ERROR", "message": str(e)},
        })
```

### 9.3 `/ws/hitl` 핸들러 (골격)

```python
# backend/api_v2/ws_hitl.py
@router.websocket("/ws/hitl")
async def ws_hitl(websocket: WebSocket, user_id: str = Query("demo")):
    await websocket.accept()
    await hitl_conn_manager.connect(user_id, websocket)
    await websocket.send_json({
        "type": "connected",
        "channel": "hitl",
        "user_id": user_id,
        "timestamp": now_iso(),
    })

    try:
        while True:
            msg = await websocket.receive_json()
            msg_type = msg.get("type")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "timestamp": now_iso()})
                continue

            if msg_type == "hitl_response":
                data = msg["data"]
                action = data["action"]
                request_id = data["request_id"]
                # LangGraph resume
                accepted = await _resume_graph(request_id, action, data)
                await websocket.send_json({
                    "type": "hitl_ack",
                    "timestamp": now_iso(),
                    "data": {"request_id": request_id, "action": action,
                             "accepted": accepted},
                })

            elif msg_type in ("todo_modify", "todo_delete", "todo_add"):
                await _handle_todo_edit(websocket, msg_type, msg["data"])

            elif msg_type == "pause":
                hitl_manager.request_pause(msg["data"]["session_id"])
                await _send_ack(websocket, msg["data"].get("request_id"),
                                "pause", True)

            elif msg_type == "resume":
                hitl_manager.request_resume(msg["data"]["session_id"])
                await _send_ack(websocket, msg["data"].get("request_id"),
                                "resume", True)

    except WebSocketDisconnect:
        await hitl_conn_manager.disconnect(user_id, websocket)
```

### 9.4 Callback / 이벤트 발송 패턴

각 stage 안에서 emit 콜백을 통해 이벤트를 보낸다. `execution_stage`의 경우 Phase별로 `todo_start` / `todo_complete` / `progress`를 연속 발송한다.

```python
# backend/app/dream_agent/execution/execution_stage.py (골격)
await emit("layer_start", {"layer": "execution"})

for phase_idx, phase in enumerate(phases):
    for todo in phase:
        await emit("todo_start", {
            "todo_id": todo.id, "tool": todo.tool,
            "agent": todo.agent, "task_type": todo.task_type,
        })

    results = await execute_phase(phase, context, previous_results)

    for todo, result in zip(phase, results):
        await emit("todo_complete", {
            "todo_id": todo.id, "tool": todo.tool,
            "status": result.status, "is_mock": result.is_mock,
            "duration_ms": result.duration_ms,
        })

    await emit("progress", {
        "completed": sum(len(p) for p in phases[:phase_idx+1]),
        "total": sum(len(p) for p in phases),
        "percent": int((phase_idx+1)/len(phases)*100),
        "phase": phase_idx+1, "phases_total": len(phases),
    })

await emit("layer_complete", {"layer": "execution",
                              "output": {"execution_result": result.model_dump()}})
```

---

## 10. 프론트엔드 통합

### 10.1 메시지 라우터 (예시)

```typescript
const agentWs = new WebSocket(`ws://host/ws/agent?user_id=${userId}`);
const hitlWs  = new WebSocket(`ws://host/ws/hitl?user_id=${userId}`);

agentWs.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.type === "pong") return;

  const sessionId = msg.session_id;
  const handler = agentHandlers[msg.type];
  if (handler) handler(sessionId, msg.data);

  if (sessionId && sessionId !== currentActiveThreadId) {
    store.dispatch(incrementUnreadBadge(sessionId));
  }
};
```

### 10.2 Agent 핸들러 맵

```typescript
const agentHandlers = {
  connected:      (sid, d) => {},
  layer_start:    (sid, d) => store.dispatch(setLayerStart({ sessionId: sid, ...d })),
  layer_complete: (sid, d) => store.dispatch(setLayerComplete({ sessionId: sid, ...d })),
  todo_start:     (sid, d) => store.dispatch(updateTodo({ sessionId: sid, ...d })),
  todo_complete:  (sid, d) => store.dispatch(updateTodo({ sessionId: sid, ...d })),
  progress:       (sid, d) => store.dispatch(setProgress({ sessionId: sid, ...d })),
  complete:       (sid, d) => store.dispatch(setComplete({ sessionId: sid, ...d })),
  error:          (sid, d) => { store.dispatch(addError({ sessionId: sid, ...d }));
                                showToast(`오류: ${d.message}`); },
};
```

### 10.3 HITL 핸들러 맵

```typescript
const hitlHandlers = {
  connected: (d) => {},
  hitl_ack:  (d) => { if (!d.accepted) showToast("HITL 응답 실패"); },
  error:     (d) => showToast(`HITL 오류: ${d.message}`),
};
```

### 10.4 Redux 구조 (멀티세션)

```typescript
interface AppState {
  sessions: {
    [threadId: string]: {
      status: "cognitive" | "planning" | "execution" | "response" | "complete" | "error";
      structuredQuery: StructuredQuery | null;
      plan: Plan | null;
      executionResult: ExecutionResult | null;
      response: ResponsePayload | null;
      progress: { completed: number; total: number; phase: number; phases_total: number } | null;
      errors: Array<{ code: string; message: string }>;
      unreadCount: number;
    };
  };
  activeThreadId: string | null;
}
```

### 10.5 방 전환 시 로딩 전략 (Sprint 15)

> ⚠️ **Sprint 15 예정** — 채팅방 CRUD REST API 도입 후 방별 히스토리(`GET /api/v1/conversations/{id}/turns`)를 캐싱하는 전략을 적용한다.

---

## 11. 보안

### 11.1 현재 적용 중

| 항목 | 상태 | 위치 |
|------|------|------|
| user_id 기반 채널 멀티플렉싱 | ✅ | ConnectionManager |
| WS 연결 수 제한 (AE당) | ✅ `MAX_WS_CONNECTIONS_PER_USER=5` | Settings |
| 동시 실행 쿼리 수 제한 | ✅ `MAX_CONCURRENT_TURNS_PER_USER=3` | ConcurrencyManager |

### 11.2 Sprint 14 예정

| 항목 | 상태 |
|------|------|
| JWT 인증 (auth 메시지) | ⚠️ Sprint 14 |
| session_id(=thread_id) 소유권 검증 | ⚠️ Sprint 14 — user_id ↔ thread_id 매핑 확정 후 |
| Origin 검증 (CSRF) | ⚠️ Sprint 14 |
| 메시지 입력 검증 (크기/XSS/UUID 형식) | ⚠️ Sprint 14 |
| 커스텀 close code (4401/4403/4408/4500) | ⚠️ Sprint 14 |
| Rate limiting | ⚠️ Sprint 14+ |
| WSS (TLS) | 인프라 레벨 (배포 시) |

### 11.3 현재 user_id 처리

```python
@router.websocket("/ws/agent")
async def ws_agent(websocket: WebSocket, user_id: str = Query("demo")):
    # 현재는 Query 파라미터로만 user_id 식별
    # Sprint 14에서 JWT 검증 + session 소유권 체크 추가 예정
```

---

## Change Log

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| 1.0 | 2026-04-06 | POC 초판. 멀티플렉싱, step_preview, memory_compressed, HITL 큐잉, 멀티세션 resume |
| 1.2 | 2026-04-22 | `plan_generated` payload에서 `plan.strategy` 제거. Todo payload에 `agent` 필드 추가. `todo.layer`/`retry_count`/`max_retries` 제거. |
| 1.3 | 2026-04-22 | `layer_complete` 확장(category/reclassification_count 등), 시나리오 C/D/E 추가. |
| **2.0.1** | **2026-04-22** | **v2.0 코드 정합성 정정.** §5.6 error 이벤트의 `code` 값을 **실제 `backend/app/core/errors.py`의 ErrorCode(25종, E1xxx~E5xxx)**로 교체 — v2.0에서 "문자열 키워드 관례 + Sprint 14 enum 도입 예정"이라 잘못 주장했던 부분 정정. ErrorCategory 5종(SESSION/LAYER/EXECUTION/HITL/SYSTEM) 표 추가. §8.5 시나리오 E interrupt 실패 에러를 공식 `E5003 INTERNAL_ERROR`로 정정. |
| **2.0** | **2026-04-22** | **v2 아키텍처 전면 재작성 (Breaking).** 실제 구현과 1:1 매핑. **삭제**: `/ws/stream` 엔드포인트명, `workflow_started`/`todo_started`/`todo_completed`/`todo_failed`/`step_preview`/`token_stream`/`session_paused`/`session_resumed`/`session_deleted`/`memory_compressed`/`control_ack`/`screen_context` 이벤트, `hitl_plan_review`/`hitl_approval_request`/`hitl_clarification_request`/`hitl_input_request`/`hitl_timeout` 서버→클라이언트 HITL 요청 이벤트, `resume` 메시지 기반 멀티세션 버퍼 재전송 스펙, 커스텀 close code 4401~4500, Origin 검증/JWT/메시지 검증 상세 구현(Sprint 14로 이동). **신규/교체**: §2 `/ws/agent` (현재 이벤트: connected/layer_start/layer_complete/todo_start/todo_complete/progress/complete/error/pong), §3 `/ws/hitl` (현재 메시지: hitl_response/todo_modify/todo_delete/todo_add/pause/resume/ping, 응답: connected/hitl_ack/pong/error), §5 각 이벤트 JSON 예시를 실제 payload(structured_query/plan/execution_result/response 기반)로 교체, §6 interrupt 2종(plan_review/execution_pause) 명시 + 나머지 3종은 ⚠️ Sprint 14 예정, §7 연결 관리는 현재 수준만 명시 + Sprint 14 예정 항목 분리, §8 시나리오를 v2 흐름으로 재작성 (A 단순분석/B 모호/C 일시정지/D Todo수정 cascade/E interrupt resume 실패), §9 ConnectionManager `Dict[user_id, list[WS]]` fan-out 실제 구현 명시, §11 보안은 현재/Sprint 14 예정 2개 섹션으로 분리. |

---

*Related: [DATA_MODELS_poc.md](DATA_MODELS_poc.md) v2.0 | [INTERFACE_CONTRACT_poc.md](INTERFACE_CONTRACT_poc.md) v2.0*
