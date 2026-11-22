import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Union
from dotenv import load_dotenv
from jose import jwt, JWTError

load_dotenv()

SECRET_KEY: str       = os.getenv("SECRET_KEY", "change_this_secret")
ALGORITHM: str        = os.getenv("ALGORITHM", "HS256")
EXPIRE_MINUTES: int   = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


def create_access_token(subject: Union[str, int], expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates a signed JWT access token.
    'subject' is typically the user's ID.
    """
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=EXPIRE_MINUTES))
    payload = {
        "sub": str(subject),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[str]:
    """
    Decodes and validates a JWT token.
    Returns the 'sub' (user ID) if valid, raises JWTError if not.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        subject: Optional[str] = payload.get("sub")
        return subject
    except JWTError:
        return None
