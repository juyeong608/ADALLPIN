"""서버 실행 스크립트

Windows에서 psycopg async 호환을 위해
SelectorEventLoop 정책을 설정한 후 uvicorn을 시작합니다.

사용법:
    python run_server.py
"""

import asyncio
import sys
from pathlib import Path

# backend 폴더를 Python path에 추가
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

# Windows: psycopg async는 SelectorEventLoop 필요
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

from app.core.config import settings

if __name__ == "__main__":
    print(f"\n  ADALLPIN server starting at http://localhost:{settings.PORT}\n")
    print(f"  Debug mode: {settings.DEBUG}")
    print(f"  Backend path: {backend_path}")
    uvicorn.run(
        "api.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        reload_dirs=[str(backend_path)] if settings.DEBUG else None,
        log_level="debug",  # debug로 변경하여 더 많은 로그 출력
    )
