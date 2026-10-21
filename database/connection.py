import os
from typing import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

load_dotenv()

DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./ranksleuth.db")

# SQLite requires check_same_thread=False for FastAPI's async request handling.
# PostgreSQL / other DBs don't need this.
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    echo=os.getenv("DEBUG", "False").lower() == "true",  # logs SQL in debug mode
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a DB session per request
    and guarantees it is closed when the request finishes.
    """
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
