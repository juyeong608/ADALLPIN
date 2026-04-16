"""FastAPI Application

Main application entry point
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from api.middleware import setup_error_handlers
from api.routes import agent_router, health_router, hitl_router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler

    Startup: Initialize resources
    Shutdown: Cleanup resources
    """
    # === Startup ===
    logger.info(
        "Starting application",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )

    # Setup logging
    setup_logging()

    # Note: Checkpointer is now managed per-request via context manager
    # See: system_graph/checkpointer.py

    yield

    # === Shutdown ===
    logger.info("Shutting down application")
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Create FastAPI application"""

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="ADALLPIN — 4-Layer Hand-off Architecture AI Agent for Performance Marketing",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Error handlers
    setup_error_handlers(app)

    # Include routers
    app.include_router(health_router)
    app.include_router(agent_router, prefix="/api")
    app.include_router(hitl_router, prefix="/api")

    # Static files - frontend dashboard (legacy)
    frontend_path = Path(__file__).parent.parent.parent / "frontend"
    if frontend_path.exists():
        app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

    # POC Dashboard (단일 HTML, 의존성 0)
    dashboard_path = Path(__file__).parent.parent.parent / "dashboard"
    if dashboard_path.exists():
        app.mount("/dashboard", StaticFiles(directory=str(dashboard_path), html=True), name="dashboard")

    @app.get("/")
    async def read_root():
        # POC dashboard 우선
        dashboard_index = dashboard_path / "index.html"
        if dashboard_index.exists():
            return FileResponse(str(dashboard_index))
        legacy = frontend_path / "dashboard.html"
        if legacy.exists():
            return FileResponse(str(legacy))
        return {"message": "Dashboard not found"}

    return app


# Application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
