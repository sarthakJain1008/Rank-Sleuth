"""
database/__init__.py — exposes shared engine & session helpers.
"""
from database.base import Base
from database.connection import (
    async_engine,
    sync_engine,
    AsyncSessionLocal,
    SyncSessionLocal,
    get_db,
    get_sync_db,
    engine,          # backward-compat alias → sync_engine
)

__all__ = [
    "Base",
    "async_engine",
    "sync_engine",
    "engine",
    "AsyncSessionLocal",
    "SyncSessionLocal",
    "get_db",
    "get_sync_db",
]
