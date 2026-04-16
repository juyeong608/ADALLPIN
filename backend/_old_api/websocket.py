"""WebSocket Management

Handles WebSocket connections and message formatting.
"""

import json
from typing import Any, Dict, Optional
from fastapi import WebSocket
from app.core.logging import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """WebSocket connection manager"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        """Accept and register a WebSocket connection"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        logger.info(f"WebSocket connected: {session_id}")

    def disconnect(self, session_id: str) -> None:
        """Remove a WebSocket connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            logger.info(f"WebSocket disconnected: {session_id}")

    async def send_message(self, session_id: str, message: Dict[str, Any]) -> None:
        """Send a message to a specific session"""
        if session_id in self.active_connections:
            try:
                await self.active_connections[session_id].send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to {session_id}: {e}")
                self.disconnect(session_id)

    async def broadcast(self, message: Dict[str, Any]) -> None:
        """Broadcast a message to all connected clients"""
        for session_id in list(self.active_connections.keys()):
            await self.send_message(session_id, message)


# Global connection manager instance
_connection_manager = ConnectionManager()


def get_connection_manager() -> ConnectionManager:
    """Get the global connection manager instance"""
    return _connection_manager


# WebSocket message creators
def create_layer_start(layer: str, session_id: str) -> Dict[str, Any]:
    """Create a layer start message"""
    return {
        "type": "layer_start",
        "layer": layer,
        "session_id": session_id,
    }


def create_layer_complete(layer: str, output: Any, session_id: str) -> Dict[str, Any]:
    """Create a layer complete message"""
    return {
        "type": "layer_complete",
        "layer": layer,
        "output": output,
        "session_id": session_id,
    }


def create_complete(result: Any, session_id: str) -> Dict[str, Any]:
    """Create a completion message"""
    return {
        "type": "complete",
        "result": result,
        "session_id": session_id,
    }


def create_error(error: str, session_id: str) -> Dict[str, Any]:
    """Create an error message"""
    return {
        "type": "error",
        "error": error,
        "session_id": session_id,
    }


def create_hitl_request(
    request_type: str,
    message: str,
    options: Optional[list] = None,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a HITL request message"""
    return {
        "type": "hitl_request",
        "request_type": request_type,
        "message": message,
        "options": options or [],
        "session_id": session_id,
    }


class WebSocketHandler:
    """WebSocket message handler"""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.connection_manager = get_connection_manager()

    async def send_layer_update(self, layer: str, status: str, output: Optional[Any] = None) -> None:
        """Send layer update message"""
        message = {
            "type": "layer_update",
            "layer": layer,
            "status": status,
            "output": output,
            "session_id": self.session_id,
        }
        await self.connection_manager.send_message(self.session_id, message)

    async def send_task_update(self, task_id: str, status: str, result: Optional[Any] = None) -> None:
        """Send task update message"""
        message = {
            "type": "task_update",
            "task_id": task_id,
            "status": status,
            "result": result,
            "session_id": self.session_id,
        }
        await self.connection_manager.send_message(self.session_id, message)

    async def send_log(self, message: str, level: str = "info") -> None:
        """Send log message"""
        log_message = {
            "type": "log",
            "message": message,
            "level": level,
            "session_id": self.session_id,
        }
        await self.connection_manager.send_message(self.session_id, log_message)


def get_websocket_handler(session_id: str) -> WebSocketHandler:
    """Get a WebSocket handler for a session"""
    return WebSocketHandler(session_id)