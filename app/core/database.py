"""
Database engine and session factory.

PHP analogy:
- engine  ≈ PDO connection / DB facade setup
- Session ≈ one unit-of-work (similar to a request-scoped DB connection)

Schema changes are managed by Alembic migrations — not by create_all().
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # drop dead connections automatically
    echo=settings.debug,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a DB session per request.

    Similar to resolving the DB from a container at the start of a request
    and closing it at the end.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
