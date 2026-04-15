"""ADALLPIN API v2 — FastAPI 엔트리 (Sandbox).

Phase 2 (Spike): 최소 ws_stream + health + dashboard 서빙.
Phase 3+: ConnectionManager/CallbackHandler 구조화 + HITL 채널 추가.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api_v2.middleware import setup_error_handlers
from api_v2.routes import health_router
from api_v2.ws_stream import router as ws_stream_router
from app.core.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.APP_NAME} (v2)",
        version="2.0.0-alpha",
        description="ADALLPIN API v2 — Sandbox 재설계 (Spike)",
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
    app.include_router(ws_stream_router)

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
