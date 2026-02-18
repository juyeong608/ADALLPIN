"""
Checkpoint Database Setup Script

PostgreSQL 데이터베이스 생성 및 LangGraph AsyncPostgresSaver 테이블 셋업.

사용법:
<<<<<<< HEAD
    cd backend
    uv run python -m scripts.setup_checkpointer
=======
    python -m backend.scripts.setup_checkpointer
>>>>>>> 0d7a9f13f6cde93a044028558d685aa66fe9feed

참고:
    - langgraph-checkpoint-postgres 3.0+ 기준
    - https://pypi.org/project/langgraph-checkpoint-postgres/
"""

import asyncio
import sys
import platform
from pathlib import Path
<<<<<<< HEAD
=======
from urllib.parse import urlparse
>>>>>>> 0d7a9f13f6cde93a044028558d685aa66fe9feed

# Windows 호환성: SelectorEventLoop 사용 (psycopg async 요구사항)
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import psycopg
from psycopg import sql
<<<<<<< HEAD
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

# 프로젝트 루트를 path에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# .env에서 설정 로드 시도
try:
    from app.core.config import settings
    CHECKPOINT_DB_URI = settings.CHECKPOINT_DB_URI
except ImportError:
    CHECKPOINT_DB_URI = None


# ========================================
# 기본 설정 (환경변수 없을 때 사용)
# ========================================
POSTGRES_HOST = "localhost"
POSTGRES_PORT = 5432
POSTGRES_USER = "postgres"
POSTGRES_PASSWORD = "root1234"  # 기본값 - 실제 환경에 맞게 수정
DATABASE_NAME = "dream_agent"

# 연결 문자열
ADMIN_CONN_STRING = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/postgres"

if CHECKPOINT_DB_URI is None:
    CHECKPOINT_DB_URI = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{DATABASE_NAME}"

=======
from dotenv import load_dotenv
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

# 프로젝트 루트를 path에 추가
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# .env 파일 로드
load_dotenv(project_root / ".env")

import os

# ========================================
# .env에서 설정 읽기
# ========================================
CHECKPOINT_DB_URI = os.getenv(
    "CHECKPOINT_DB_URI",
    "postgresql://postgres:postgres@localhost:5432/dream_agent",
)

# URI에서 호스트/포트/유저/DB명 파싱
_parsed = urlparse(CHECKPOINT_DB_URI)
POSTGRES_HOST = _parsed.hostname or "localhost"
POSTGRES_PORT = _parsed.port or 5432
POSTGRES_USER = _parsed.username or "postgres"
POSTGRES_PASSWORD = _parsed.password or ""
DATABASE_NAME = (_parsed.path or "/dream_agent").lstrip("/")

# admin 연결 문자열 (postgres 기본 DB에 연결하여 CREATE DATABASE 수행)
ADMIN_CONN_STRING = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/postgres"

>>>>>>> 0d7a9f13f6cde93a044028558d685aa66fe9feed

def create_database():
    """
    dream_agent 데이터베이스 생성 (동기 작업).

    PostgreSQL에서 CREATE DATABASE는 트랜잭션 내에서 실행할 수 없으므로
    autocommit 모드로 실행해야 합니다.
    """
    print(f"[1/3] PostgreSQL에 연결 중... ({POSTGRES_HOST}:{POSTGRES_PORT})")

    try:
        # autocommit=True 필수 (CREATE DATABASE는 트랜잭션 내에서 실행 불가)
        with psycopg.connect(ADMIN_CONN_STRING, autocommit=True) as conn:
            with conn.cursor() as cur:
                # 데이터베이스 존재 여부 확인
                cur.execute(
                    "SELECT 1 FROM pg_database WHERE datname = %s",
                    (DATABASE_NAME,)
                )
                exists = cur.fetchone()

                if exists:
                    print(f"      데이터베이스 '{DATABASE_NAME}'가 이미 존재합니다.")
                else:
                    # 데이터베이스 생성
                    cur.execute(
                        sql.SQL("CREATE DATABASE {}").format(
                            sql.Identifier(DATABASE_NAME)
                        )
                    )
                    print(f"      데이터베이스 '{DATABASE_NAME}' 생성 완료!")

    except psycopg.OperationalError as e:
        print(f"      오류: PostgreSQL 연결 실패 - {e}")
        print("      PostgreSQL 서버가 실행 중인지 확인하세요.")
        sys.exit(1)


async def setup_checkpoint_tables():
    """
    AsyncPostgresSaver에 필요한 체크포인트 테이블 생성.

    LangGraph checkpoint-postgres 3.0+에서는 .setup() 메서드를 호출하여
    필요한 테이블을 자동 생성합니다.

    Note: from_conn_string()을 사용하면 autocommit이 올바르게 설정되어
    CREATE INDEX CONCURRENTLY 문제를 피할 수 있습니다.
    """
    print(f"\n[2/3] 체크포인트 테이블 생성 중...")
<<<<<<< HEAD
    print(f"      연결 URI: {CHECKPOINT_DB_URI[:50]}...")
=======
    print(f"      연결: {DATABASE_NAME}@{POSTGRES_HOST}")
>>>>>>> 0d7a9f13f6cde93a044028558d685aa66fe9feed

    try:
        # from_conn_string을 사용하여 autocommit 설정이 올바르게 적용되도록 함
        async with AsyncPostgresSaver.from_conn_string(CHECKPOINT_DB_URI) as checkpointer:
            # 테이블 생성 (.setup() 호출)
            await checkpointer.setup()

            print("      체크포인트 테이블 생성 완료!")
            print("      - checkpoint_migrations")
            print("      - checkpoints")
            print("      - checkpoint_blobs")
            print("      - checkpoint_writes")

    except Exception as e:
        print(f"      오류: 테이블 생성 실패 - {e}")
        raise


def print_env_config():
    """
<<<<<<< HEAD
    .env 파일에 추가할 설정 출력.
    """
    print(f"\n[3/3] .env 파일에 다음 설정을 확인/추가하세요:")
    print("=" * 60)
    print(f"# Checkpoint Database (LangGraph AsyncPostgresSaver)")
    print(f"CHECKPOINT_DB_URI={CHECKPOINT_DB_URI}")
=======
    현재 사용된 .env 설정 출력.
    """
    print(f"\n[3/3] 현재 .env 설정:")
    print("=" * 60)
    print(f"  CHECKPOINT_DB_URI={CHECKPOINT_DB_URI}")
    print(f"  Host={POSTGRES_HOST}, Port={POSTGRES_PORT}")
    print(f"  User={POSTGRES_USER}, Database={DATABASE_NAME}")
>>>>>>> 0d7a9f13f6cde93a044028558d685aa66fe9feed
    print("=" * 60)


def verify_setup():
    """
    셋업 검증 - 테이블이 정상적으로 생성되었는지 확인 (동기 버전).
    """
    print(f"\n[검증] 테이블 확인 중...")

    with psycopg.connect(CHECKPOINT_DB_URI) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)
            tables = cur.fetchall()

            if tables:
                print("      생성된 테이블:")
                for (table_name,) in tables:
                    print(f"        - {table_name}")
            else:
                print("      경고: 테이블이 생성되지 않았습니다.")


async def main():
    """메인 실행 함수"""
    print("=" * 60)
<<<<<<< HEAD
    print("Dream Agent V2 - Checkpoint Database Setup")
=======
    print("LangGraph Checkpoint Database Setup")
>>>>>>> 0d7a9f13f6cde93a044028558d685aa66fe9feed
    print("=" * 60)

    # 1. 데이터베이스 생성
    create_database()

    # 2. 체크포인트 테이블 생성
    await setup_checkpoint_tables()

    # 3. 검증
    verify_setup()

    # 4. 환경 설정 안내
    print_env_config()

<<<<<<< HEAD
    print("\n셋업 완료!")
=======
    print("\n✓ 셋업 완료!")
>>>>>>> 0d7a9f13f6cde93a044028558d685aa66fe9feed


if __name__ == "__main__":
    asyncio.run(main())
