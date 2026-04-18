"""WebSocket 스트림 엔드포인트 (Spike).

명세 §2 `/ws/agent` 간소화 버전:
- user_id 쿼리 받음 (POC: demo 기본값)
- 클라에서 `{"type":"start","message":"..."}` 수신
- session_id는 매 실행마다 서버가 생성
- 이벤트 5종: connected / layer_start / layer_complete / complete / error

Phase 3+에서 ConnectionManager/CallbackHandler/hitl 채널로 확장.

Sprint 5에서 4-Layer v2 그래프로 전환 (Cognitive→Planning→Execution→Response, StructuredQuery 기반).
"""

from __future__ import annotations

import json
import math
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.logging import get_logger
from app.dream_agent.system_graph.builder import build_graph

router = APIRouter()
logger = get_logger(__name__)


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _json_safe(obj):
    """재귀적으로 JSON 직렬화 가능한 형태로 변환.

    pandas NaN/Infinity는 표준 JSON이 아니므로 None으로 치환 (브라우저 JSON.parse 호환).
    """
    if obj is None:
        return None
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (str, int)):
        return obj
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_json_safe(item) for item in obj]
    if hasattr(obj, "model_dump"):
        try:
            return _json_safe(obj.model_dump(mode="json"))
        except Exception:
            pass
    return str(obj)


async def _safe_send(websocket: WebSocket, message: dict) -> None:
    """NaN-safe 송신. allow_nan=False로 엄격 JSON (브라우저 호환)."""
    safe_message = _json_safe(message)
    text = json.dumps(safe_message, ensure_ascii=False, allow_nan=False)
    await websocket.send_text(text)


def _get_graph(app=None):
    """lifespan에서 초기화된 그래프 반환. 없으면 in-memory fallback (테스트용)."""
    if app and hasattr(app, "state") and hasattr(app.state, "graph"):
        return app.state.graph
    # fallback: Sprint 테스트 스크립트 등에서 app 없이 호출 시
    logger.warning("Graph without checkpointer (fallback)")
    return build_graph()


@router.websocket("/ws/agent")
async def stream_endpoint(
    websocket: WebSocket,
    user_id: str = Query("demo"),
) -> None:
    """스트림 채널 (명세 §2 간소화).

    흐름:
      1. accept + `connected` 전송
      2. 클라 메시지 수신 loop
      3. `{"type":"start", ...}` 오면 에이전트 실행
      4. astream으로 노드별 `layer_start/complete` 송신
      5. 종료 시 `complete`, 예외 시 `error`
    """
    await websocket.accept()
    session_id = f"sess_{uuid.uuid4().hex[:8]}"

    await _safe_send(websocket, {
        "type": "connected",
        "session_id": session_id,
        "user_id": user_id,
        "timestamp": _iso_now(),
    })
    logger.info("ws_agent connected", user_id=user_id, session_id=session_id)

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "start":
                await _run_agent(websocket, session_id, user_id, data, app=websocket.app)
                session_id = f"sess_{uuid.uuid4().hex[:8]}"
            elif msg_type == "ping":
                await _safe_send(websocket, {"type": "pong", "timestamp": _iso_now()})
            else:
                logger.warning("ws_agent unknown type", type=msg_type, session_id=session_id)

    except WebSocketDisconnect:
        logger.info("ws_agent disconnected", user_id=user_id)
    except Exception as e:
        logger.exception("ws_agent error", user_id=user_id, session_id=session_id)
        try:
            await _safe_send(websocket, {
                "type": "error",
                "session_id": session_id,
                "timestamp": _iso_now(),
                "data": {
                    "code": "INTERNAL_ERROR",
                    "message": str(e),
                },
            })
        except Exception:
            pass


async def _run_agent(
    websocket: WebSocket,
    session_id: str,
    user_id: str,
    data: dict,
    app=None,
) -> None:
    """에이전트 astream 실행 + 레이어 이벤트 송신."""
    message = data.get("message", "")
    language = data.get("language", "ko")

    if not message:
        await _safe_send(websocket, {
            "type": "error",
            "session_id": session_id,
            "timestamp": _iso_now(),
            "data": {"code": "EMPTY_MESSAGE", "message": "message is empty"},
        })
        return

    logger.info(
        "ws_agent agent run start",
        session_id=session_id,
        user_id=user_id,
        length=len(message),
    )

    # CallbackManager 등록 — Executor 내부에서 todo_start/complete/progress 이벤트 수신
    from app.dream_agent.workflow_managers.callback_manager import get_callback_manager
    cb_manager = get_callback_manager()
    cb_manager.register(session_id, lambda evt: _safe_send(websocket, evt))

    try:
        agent = _get_graph(app=app)
        initial_state = {
            "user_input": message,
            "language": language,
            "session_id": session_id,
        }
        # POC: in-memory (checkpointer 없음). thread_id만 전달 (무해).
        config = {"configurable": {"thread_id": session_id}}

        final_state: dict = {}

        async for chunk in agent.astream(initial_state, config=config):
            for node_name, node_output in chunk.items():
                if node_name == "__end__":
                    continue

                # v2 노드명은 이미 cognitive/planning/execution/response (suffix 없음)
                layer = node_name

                await _safe_send(websocket, {
                    "type": "layer_start",
                    "session_id": session_id,
                    "timestamp": _iso_now(),
                    "data": {"layer": layer},
                })

                safe_output = _json_safe(node_output) if node_output else {}

                await _safe_send(websocket, {
                    "type": "layer_complete",
                    "session_id": session_id,
                    "timestamp": _iso_now(),
                    "data": {"layer": layer, "output": safe_output},
                })

                if isinstance(node_output, dict):
                    final_state.update(node_output)

        # v2 최종 응답 추출 (필드명 변경: response_result → response, execution_results → execution_result)
        response_payload = final_state.get("response", {}) if final_state else {}
        execution_result = final_state.get("execution_result", {}) if final_state else {}
        structured_query = final_state.get("structured_query", {}) if final_state else {}
        plan = final_state.get("plan", {}) if final_state else {}

        await _safe_send(websocket, {
            "type": "complete",
            "session_id": session_id,
            "timestamp": _iso_now(),
            "data": {
                "status": "success",
                # 기존 대시보드 호환: 최상위 `result`에 ResponsePayload 전달
                "result": _json_safe(response_payload),
                # 레이어별 산출물도 함께 전달 (Layer Inspector가 사용)
                "structured_query": _json_safe(structured_query),
                "plan": _json_safe(plan),
                "execution_result": _json_safe(execution_result),
                # 구버전 호환성 (대시보드가 execution_results 복수형 참조하는 경우)
                "execution_results": _json_safe(execution_result),
            },
        })
        logger.info("ws_agent agent run complete", session_id=session_id)

    except Exception as e:
        logger.exception("agent run failed", session_id=session_id)
        await _safe_send(websocket, {
            "type": "error",
            "session_id": session_id,
            "timestamp": _iso_now(),
            "data": {
                "code": "AGENT_ERROR",
                "message": str(e),
            },
        })
    finally:
        cb_manager.unregister(session_id)
