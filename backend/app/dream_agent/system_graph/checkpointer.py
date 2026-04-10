"""Checkpointer Setup

AsyncPostgresSaver 설정
Reference: docs/specs/DB_SCHEMA.md#Checkpointer
"""

import asyncio
import platform
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


# Windows에서 SelectorEventLoop 사용 필요
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@asynccontextmanager
async def get_checkpointer() -> AsyncGenerator[AsyncPostgresSaver, None]:
    """AsyncPostgresSaver 컨텍스트 매니저

    Usage:
        async with get_checkpointer() as checkpointer:
            graph = builder.compile(checkpointer=checkpointer)
            await graph.ainvoke(...)

    Yields:
        초기화된 AsyncPostgresSaver 인스턴스
    """
    logger.info("Initializing AsyncPostgresSaver...")

    async with AsyncPostgresSaver.from_conn_string(
        settings.CHECKPOINT_DB_URI
    ) as checkpointer:
        await checkpointer.setup()
        logger.info("AsyncPostgresSaver initialized successfully")
        yield checkpointer

    logger.info("Checkpointer connection closed")
