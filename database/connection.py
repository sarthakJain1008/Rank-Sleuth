import os
from typing import AsyncGenerator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

load_dotenv()

# Async URL for the application (asyncpg driver)
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://rankscope:rankscope_dev@localhost:5432/rankscope",
)

# Sync URL for Alembic migrations (psycopg2 driver)
DATABASE_URL_SYNC: str = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql+psycopg2://rankscope:rankscope_dev@localhost:5432/rankscope",
)

# ── Async engine (application) ─────────────────────────────────────────────
async_engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("DEBUG", "false").lower() == "true",
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# ── Sync engine (Alembic / Celery tasks) ───────────────────────────────────
sync_engine = create_engine(
    DATABASE_URL_SYNC,
    echo=os.getenv("DEBUG", "false").lower() == "true",
    pool_pre_ping=True,
)

SyncSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=sync_engine,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI async dependency — yields an async DB session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def get_sync_db():
    """Sync dependency for Celery workers / Alembic."""
    db: Session = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Keep a convenience alias so old code that imports `engine` still works
engine = sync_engine
