"""EventBus — 세션별 WebSocket 이벤트 라우팅

Executor 내부에서 발생하는 todo_start/todo_complete/progress 이벤트를
해당 세션의 WebSocket 연결로 전달.

사용:
  ws_stream.py:  EventBus.register(session_id, callback)
  executor.py:   await EventBus.emit(session_id, event)
  ws_stream.py:  EventBus.unregister(session_id)
"""

from __future__ import annotations

from typing import Any, Callable, Coroutine

from app.core.logging import get_logger

logger = get_logger(__name__)

# callback 타입: async function(event: dict) -> None
CallbackType = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


class EventBus:
    """글로벌 세션별 이벤트 라우팅."""

    _listeners: dict[str, CallbackType] = {}

    @classmethod
    def register(cls, session_id: str, callback: CallbackType) -> None:
        cls._listeners[session_id] = callback
        logger.debug("EventBus registered", session_id=session_id)

    @classmethod
    def unregister(cls, session_id: str) -> None:
        cls._listeners.pop(session_id, None)
        logger.debug("EventBus unregistered", session_id=session_id)

    @classmethod
    async def emit(cls, session_id: str, event: dict[str, Any]) -> None:
        cb = cls._listeners.get(session_id)
        if cb:
            try:
                await cb(event)
            except Exception as e:
                logger.warning("EventBus emit failed", session_id=session_id, error=str(e))
