"""Sprint 13 테스트 공용 fixture.

pyproject.toml:
  pythonpath = ["backend"]
  asyncio_mode = "auto"
→ backend/ 루트에서 import 가능 + async 함수 자동 인식
"""

import pytest


@pytest.fixture
def fresh_conn_manager():
    """매 테스트마다 새 ConnectionManager — 싱글톤 간섭 차단."""
    from api_v2.connection_manager import ConnectionManager
    return ConnectionManager()


@pytest.fixture
def fresh_concurrency():
    """매 테스트마다 새 ConcurrencyManager."""
    from app.dream_agent.workflow_managers.concurrency_manager import ConcurrencyManager
    return ConcurrencyManager()
