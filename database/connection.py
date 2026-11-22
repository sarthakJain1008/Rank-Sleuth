import os
from typing import AsyncGenerator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

load_dotenv()

_DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# ── Determine sync and async database URLs ────────────────────────────────────
# Dev: .env sets DATABASE_URL=sqlite:///./ranksleuth.db  → auto-convert to aiosqlite
# Prod: set DATABASE_URL=postgresql+asyncpg://... and DATABASE_URL_SYNC=postgresql+psycopg2://...

_RAW_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://rankscope:rankscope_dev@localhost:5432/rankscope")
_RAW_SYNC_URL: str = os.getenv("DATABASE_URL_SYNC", "")

def _make_async_url(url: str) -> str:
    """Convert a plain sqlite:// or postgresql:// URL to an async driver URL."""
    if url.startswith("sqlite:///") and "+aiosqlite" not in url:
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    if url.startswith("postgresql://") and "+asyncpg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url

def _make_sync_url(url: str) -> str:
    """Convert to a sync-driver URL."""
    if url.startswith("sqlite+aiosqlite:///"):
        return url.replace("sqlite+aiosqlite:///", "sqlite:///", 1)
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
    return url

DATABASE_URL: str = _make_async_url(_RAW_URL)
DATABASE_URL_SYNC: str = _RAW_SYNC_URL or _make_sync_url(DATABASE_URL)

# ── Async engine kwargs — SQLite doesn't support pool_size / max_overflow ─────
_IS_SQLITE = DATABASE_URL.startswith("sqlite")
_async_engine_kwargs = dict(echo=_DEBUG, pool_pre_ping=True)
if not _IS_SQLITE:
    _async_engine_kwargs.update(pool_size=10, max_overflow=20)

# ── Async engine (application) ─────────────────────────────────────────────
async_engine = create_async_engine(DATABASE_URL, **_async_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# ── Sync engine (Alembic / legacy routes / Celery tasks) ───────────────────
sync_engine = create_engine(DATABASE_URL_SYNC, echo=_DEBUG, pool_pre_ping=True)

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
