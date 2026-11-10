"""SQLAlchemy 2.x database engine, session management, and connectivity helpers."""

from __future__ import annotations

from typing import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings, get_settings
from rampart.chronicle.schema import Base  # Unified declarative Base

__all__ = [
    "Base",
    "normalize_database_url",
    "create_db_engine",
    "engine",
    "SessionLocal",
    "get_db",
    "check_database_connection",
]


def normalize_database_url(url: str) -> str:
    """Normalize database URL for SQLAlchemy driver compatibility.

    Ensures standard postgres:// and postgresql:// URLs route to psycopg2 driver
    when using the psycopg2-binary package.
    """
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


def create_db_engine(settings: Settings | None = None) -> Engine:
    """Create and configure a SQLAlchemy Engine based on application settings."""
    cfg = settings or get_settings()
    url = normalize_database_url(cfg.DATABASE_URL)

    if url.startswith("sqlite"):
        # SQLite configuration for testing and local development
        connect_args = {"check_same_thread": False}
        if ":memory:" in url:
            return create_engine(
                url,
                connect_args=connect_args,
                poolclass=StaticPool,
            )
        return create_engine(url, connect_args=connect_args)

    # PostgreSQL configuration with connection pooling
    return create_engine(
        url,
        pool_size=cfg.DB_POOL_SIZE,
        max_overflow=cfg.DB_MAX_OVERFLOW,
        pool_timeout=cfg.DB_POOL_TIMEOUT,
        pool_pre_ping=cfg.DB_POOL_PRE_PING,
    )


# Application-level global engine and sessionmaker
engine: Engine = create_db_engine()
SessionLocal: sessionmaker[Session] = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session with transaction safety."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_database_connection(test_engine: Engine | None = None) -> bool:
    """Check database liveness by executing a simple SELECT 1 query."""
    eng = test_engine or engine
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

