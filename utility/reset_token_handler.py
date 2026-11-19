import secrets
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

_EXPIRE_MINUTES = int(os.getenv("PASSWORD_RESET_TOKEN_EXPIRE_MINUTES", "15"))


def generate_reset_token() -> str:
    """Returns a URL-safe random token (32 bytes = 64 hex chars)."""
    return secrets.token_urlsafe(32)


def reset_token_expiry() -> datetime:
    """Returns a timezone-aware UTC datetime for when the token expires."""
    return datetime.now(timezone.utc) + timedelta(minutes=_EXPIRE_MINUTES)


def is_token_expired(expires_at: datetime) -> bool:
    """Returns True if the token's expiry has passed."""
    if expires_at.tzinfo is None:
        # Treat naive datetimes stored in DB as UTC
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) > expires_at
