"""WebSocket 멀티플렉싱 ConnectionManager (Sprint 13).

user_id 기반 연결 관리 + fan-out broadcast.
- 유저당 WS 여러 개 (탭 다중 지원)
- MAX_WS_CONNECTIONS_PER_USER 초과 차단
- 전송 실패 WS 자동 정리 (P2)
- asyncio 단일 스레드 atomic 활용 (P1)

명세서: docs/.claude/checkpointer/sprint13_test_t1_connection_manager_spec.md §2.1
"""

from typing import Any


# 기본 상한 — Sprint 13에서 settings.MAX_WS_CONNECTIONS_PER_USER 필드 추가 예정
_DEFAULT_MAX_CONNECTIONS = 5


class ConnectionManager:
    """user_id → [WebSocket, ...] 관리.

    DI 주입:
      ConnectionManager(max_connections=5)  # 테스트용 명시 주입
      ConnectionManager()                    # settings에서 조회 (프로덕션)
    """

    def __init__(self, max_connections: int | None = None):
        self._connections: dict[str, list[Any]] = {}
        self._max_connections = max_connections

    def _get_max(self) -> int:
        """DI 우선, None이면 settings, 없으면 기본값."""
        if self._max_connections is not None:
            return self._max_connections
        try:
            from app.core.config import settings
            return getattr(
                settings, "MAX_WS_CONNECTIONS_PER_USER", _DEFAULT_MAX_CONNECTIONS
            )
        except Exception:
            return _DEFAULT_MAX_CONNECTIONS

    async def connect(self, user_id: str, ws: Any) -> bool:
        """WS 등록. 성공 True, MAX 초과 시 close(1008) + False."""
        current = self._connections.get(user_id, [])
        if len(current) >= self._get_max():
            await ws.close(code=1008, reason="connection_limit_exceeded")
            return False
        self._connections.setdefault(user_id, []).append(ws)
        return True

    async def disconnect(self, user_id: str, ws: Any) -> None:
        """WS 제거. 없으면 no-op (idempotent). 빈 리스트면 key 삭제."""
        if user_id not in self._connections:
            return
        self._connections[user_id] = [
            w for w in self._connections[user_id] if w is not ws
        ]
        if not self._connections[user_id]:
            del self._connections[user_id]

    async def broadcast_to_user(self, user_id: str, message: dict) -> None:
        """user_id 모든 WS에 fan-out. 실패 WS 자동 disconnect.

        list(...) 복사본 순회 — send_json await 중 _connections 수정 안전 (P1).
        dead WS 즉시 disconnect로 다음 broadcast 낭비 방지 (P2).
        """
        dead = []
        for ws in list(self._connections.get(user_id, [])):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            await self.disconnect(user_id, ws)


# 싱글톤 — 프로덕션 기본
conn_manager = ConnectionManager()
