"""ADALLPIN API v2 — FastAPI 엔트리.

Checkpointer(AsyncPostgresSaver) + 4-Layer LangGraph 그래프를 lifespan에서 초기화.
PostgreSQL 연결 필수 — 실패 시 서버 시작 중단.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api_v2.middleware import setup_error_handlers
from api_v2.routes import health_router
from api_v2.ws_agent import router as ws_agent_router
from api_v2.ws_hitl import router as ws_hitl_router
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버 시작/종료 시 Checkpointer + Graph 초기화."""

    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
    from app.dream_agent.system_graph.builder import build_graph

    logger.info("Initializing Checkpointer (PostgreSQL)...")
    logger.info(f"  DB URI: {settings.CHECKPOINT_DB_URI[:50]}...")

    try:
        cm = AsyncPostgresSaver.from_conn_string(settings.CHECKPOINT_DB_URI)
        checkpointer = await cm.__aenter__()
        await checkpointer.setup()
        app.state.checkpointer = checkpointer
        app.state.graph = build_graph(checkpointer=checkpointer)
        logger.info("✅ Checkpointer connected + Graph compiled with PostgreSQL")
    except Exception as e:
        logger.error(f"❌ Checkpointer 연결 실패: {e}")
        logger.error("서버를 시작할 수 없습니다. 다음을 확인하세요:")
        logger.error("  1. PostgreSQL 서비스 실행 중인지")
        logger.error("  2. .env의 CHECKPOINT_DB_URI 설정")
        logger.error("  3. uv run python -m scripts.setup_checkpointer 실행")
        raise RuntimeError(f"Checkpointer 연결 실패: {e}")

    yield

    # 서버 종료 시 cleanup
    try:
        await cm.__aexit__(None, None, None)
        logger.info("Checkpointer connection closed")
    except Exception:
        pass


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.APP_NAME} (v2)",
        version="2.0.0-alpha",
        description="ADALLPIN API v2",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    setup_error_handlers(app)

    app.include_router(health_router)
    app.include_router(ws_agent_router)
    app.include_router(ws_hitl_router)

    # Dashboard 서빙
    dashboard_path = Path(__file__).parent.parent.parent / "dashboard"
    if dashboard_path.exists():
        app.mount(
            "/dashboard",
            StaticFiles(directory=str(dashboard_path), html=True),
            name="dashboard",
        )

        @app.get("/")
        async def read_root():
            index = dashboard_path / "index.html"
            if index.exists():
                return FileResponse(str(index))
            return {"message": "Dashboard not found"}

    return app


app = create_app()
