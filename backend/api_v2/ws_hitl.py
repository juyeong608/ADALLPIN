"""WebSocket HITL 엔드포인트.

/ws/hitl — 사용자의 HITL 응답(approve/reject/modify)을 수신하는 채널.
/ws/agent와 분리: agent는 이벤트 발송, hitl은 사용자 명령 수신.

메시지 타입:
  수신 (브라우저 → 서버):
    - hitl_response: Plan 승인/거부/수정 응답 (request_id 기반)
    - pause:         Execution 중 일시중단 요청
    - resume:        Execution 재개 요청
    - todo_modify:   Plan review / Execution pause 중 Todo 수정
    - todo_delete:   Todo 삭제
    - todo_add:      Todo 추가 (Execution pause 중만)
    - ping:          keepalive

  발신 (서버 → 브라우저):
    - connected:     연결 확인
    - hitl_ack:      응답 처리 확인
    - error:         에러
    - pong:          keepalive 응답
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


async def _safe_send(websocket: WebSocket, message: dict[str, Any]) -> None:
    text = json.dumps(message, ensure_ascii=False, default=str)
    await websocket.send_text(text)


@router.websocket("/ws/hitl")
async def hitl_endpoint(
    websocket: WebSocket,
    user_id: str = Query("demo"),
) -> None:
    """HITL 명령 채널.

    사용자가 Plan 승인/거부/수정 등 HITL 응답을 보내는 전용 WebSocket.
    hitl_manager.submit_response()를 호출해서 ws_agent의 대기를 해제.
    """
    await websocket.accept()

    await _safe_send(websocket, {
        "type": "connected",
        "channel": "hitl",
        "user_id": user_id,
        "timestamp": _iso_now(),
    })
    logger.info("ws_hitl connected", user_id=user_id)

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "hitl_response":
                await _handle_hitl_response(websocket, data)

            elif msg_type == "todo_modify":
                await _handle_todo_modify(websocket, data)

            elif msg_type == "todo_delete":
                await _handle_todo_delete(websocket, data)

            elif msg_type == "todo_add":
                await _handle_todo_add(websocket, data)

            elif msg_type == "pause":
                await _handle_pause(websocket, data)

            elif msg_type == "resume":
                await _handle_resume(websocket, data)

            elif msg_type == "ping":
                await _safe_send(websocket, {"type": "pong", "timestamp": _iso_now()})

            else:
                logger.warning("ws_hitl unknown type", type=msg_type)

    except WebSocketDisconnect:
        logger.info("ws_hitl disconnected", user_id=user_id)
    except Exception as e:
        logger.exception("ws_hitl error", error=str(e))
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": str(e)},
        })


async def _handle_hitl_response(websocket: WebSocket, data: dict) -> None:
    """hitl_response 처리 — hitl_manager.submit_response() 호출."""
    from app.dream_agent.workflow_managers.hitl_manager import get_hitl_manager

    payload = data.get("data", {})
    request_id = payload.get("request_id")
    action = payload.get("action")  # "approve" / "reject" / "modify"
    value = payload.get("value")
    comment = payload.get("comment")

    if not request_id or not action:
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": "request_id와 action은 필수입니다."},
        })
        return

    hitl = get_hitl_manager()
    success = hitl.submit_response(
        request_id=request_id,
        action=action,
        value=value,
        comment=comment,
    )

    await _safe_send(websocket, {
        "type": "hitl_ack",
        "timestamp": _iso_now(),
        "data": {
            "request_id": request_id,
            "action": action,
            "accepted": success,
        },
    })
    logger.info("ws_hitl response submitted", request_id=request_id, action=action)


async def _handle_todo_modify(websocket: WebSocket, data: dict) -> None:
    """todo_modify 처리.

    두 케이스:
      - Execution pause 중: hitl_manager.handle_todo_edit (progress 기반 + cascade 무효화)
      - Plan review 중:     기존 pending_request 기반 (간단 수정)
    """
    from app.dream_agent.workflow_managers.hitl_manager import get_hitl_manager
    from app.dream_agent.workflow_managers.todo_manager import get_todo_manager

    payload = data.get("data", {})
    session_id = payload.get("session_id")
    todo_id = payload.get("todo_id")
    changes = payload.get("changes", {})

    if not todo_id or not session_id:
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": "session_id와 todo_id는 필수입니다."},
        })
        return

    hitl = get_hitl_manager()

    # Execution pause 케이스 (progress 존재 + paused 상태)
    progress = hitl.get_progress(session_id)
    if progress and progress.status == "paused":
        result = hitl.handle_todo_edit(session_id, todo_id, changes)
        await _safe_send(websocket, {
            "type": "hitl_ack",
            "timestamp": _iso_now(),
            "data": {"action": "todo_modify", "todo_id": todo_id, **result,
                     "plan": progress.plan},
        })
        return

    # Plan review 케이스 (pending_request.data 수정)
    request = hitl.get_pending_request(session_id)
    plan = request.data if request else {}
    if not plan:
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": "수정할 Plan이 없습니다. HITL 대기 중이 아닙니다."},
        })
        return

    tm = get_todo_manager()
    plan = tm.modify_todo(plan, todo_id, changes)
    issues = tm.validate(plan)
    if request:
        request.data = plan

    await _safe_send(websocket, {
        "type": "hitl_ack",
        "timestamp": _iso_now(),
        "data": {
            "action": "todo_modify", "todo_id": todo_id,
            "plan": plan, "issues": issues,
        },
    })


async def _handle_todo_delete(websocket: WebSocket, data: dict) -> None:
    """todo_delete — Execution pause / Plan review 분기."""
    from app.dream_agent.workflow_managers.hitl_manager import get_hitl_manager
    from app.dream_agent.workflow_managers.todo_manager import get_todo_manager

    payload = data.get("data", {})
    session_id = payload.get("session_id")
    todo_id = payload.get("todo_id")

    if not todo_id or not session_id:
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": "session_id와 todo_id는 필수입니다."},
        })
        return

    hitl = get_hitl_manager()

    progress = hitl.get_progress(session_id)
    if progress and progress.status == "paused":
        result = hitl.handle_todo_delete(session_id, todo_id)
        await _safe_send(websocket, {
            "type": "hitl_ack",
            "timestamp": _iso_now(),
            "data": {"action": "todo_delete", "todo_id": todo_id, **result,
                     "plan": progress.plan},
        })
        return

    request = hitl.get_pending_request(session_id)
    plan = request.data if request else {}
    if not plan:
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": "삭제할 Plan이 없습니다. HITL 대기 중이 아닙니다."},
        })
        return

    tm = get_todo_manager()
    plan = tm.delete_todo(plan, todo_id)
    issues = tm.validate(plan)
    if request:
        request.data = plan

    await _safe_send(websocket, {
        "type": "hitl_ack",
        "timestamp": _iso_now(),
        "data": {
            "action": "todo_delete", "todo_id": todo_id,
            "plan": plan, "issues": issues,
        },
    })


async def _handle_todo_add(websocket: WebSocket, data: dict) -> None:
    """todo_add — Execution pause 중에만 지원."""
    from app.dream_agent.workflow_managers.hitl_manager import get_hitl_manager

    payload = data.get("data", {})
    session_id = payload.get("session_id")
    new_todo = payload.get("new_todo", {})
    after_todo_id = payload.get("after_todo_id")

    if not session_id or not new_todo:
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": "session_id와 new_todo는 필수입니다."},
        })
        return

    hitl = get_hitl_manager()
    progress = hitl.get_progress(session_id)
    if not progress or progress.status != "paused":
        await _safe_send(websocket, {
            "type": "error",
            "timestamp": _iso_now(),
            "data": {"message": "Pause 상태에서만 Todo 추가가 가능합니다."},
        })
        return

    result = hitl.handle_todo_add(session_id, new_todo, after_todo_id=after_todo_id)
    await _safe_send(websocket, {
        "type": "hitl_ack",
        "timestamp": _iso_now(),
        "data": {"action": "todo_add", **result, "plan": progress.plan},
    })


async def _handle_pause(websocket: WebSocket, data: dict) -> None:
    """pause — hitl_manager.request_pause. execution_stage가 다음 Phase 전에 감지."""
    from app.dream_agent.workflow_managers.hitl_manager import get_hitl_manager

    payload = data.get("data", {})
    session_id = payload.get("session_id", "")

    hitl = get_hitl_manager()
    hitl.request_pause(session_id, reason="user_request")

    await _safe_send(websocket, {
        "type": "hitl_ack",
        "timestamp": _iso_now(),
        "data": {"action": "pause", "session_id": session_id, "accepted": True},
    })


async def _handle_resume(websocket: WebSocket, data: dict) -> None:
    """resume — hitl_manager.request_resume."""
    from app.dream_agent.workflow_managers.hitl_manager import get_hitl_manager

    payload = data.get("data", {})
    session_id = payload.get("session_id", "")

    hitl = get_hitl_manager()
    hitl.request_resume(session_id)

    await _safe_send(websocket, {
        "type": "hitl_ack",
        "timestamp": _iso_now(),
        "data": {"action": "resume", "session_id": session_id, "accepted": True},
    })
