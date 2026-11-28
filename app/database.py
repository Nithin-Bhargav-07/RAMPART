"""SQLAlchemy 2.x database engine, session management, and connectivity helpers."""

from __future__ import annotations

from typing import Generator

from fastapi import Request
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings, get_settings
from rampart.chronicle.schema import Base  # Unified declarative Base

__all__ = [
    "Base",
    "normalize_database_url",
    "create_db_engine",
    "create_demo_db_engine",
    "engine",
    "SessionLocal",
    "demo_engine",
    "DemoSessionLocal",
    "get_db",
    "get_operational_db",
    "get_demo_db",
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

    # Automated test isolation guarantee: never allow test execution to touch rampart.db
    if (cfg.ENVIRONMENT == "test" or getattr(cfg, "OPERATING_MODE", "").upper() == "TEST") and "rampart.db" in url:
        raise RuntimeError(
            "Automated tests must use isolated databases (e.g. sqlite:///:memory: or dedicated test DB) "
            "and are strictly forbidden from connecting to persistent rampart.db."
        )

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


def create_demo_db_engine(settings: Settings | None = None) -> Engine:
    """Create and configure an isolated SQLAlchemy Engine for Demo Mode."""
    cfg = settings or get_settings()
    if cfg.ENVIRONMENT == "test" or getattr(cfg, "OPERATING_MODE", "").upper() == "TEST":
        url = "sqlite:///:memory:"
    else:
        url = normalize_database_url(cfg.DEMO_DATABASE_URL)

    # Hard isolation guarantee: Demo engine must NEVER connect to operational rampart.db
    if "rampart.db" in url and "rampart_demo.db" not in url:
        raise RuntimeError(
            "Demo Mode database engine is strictly forbidden from connecting to operational rampart.db."
        )

    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        if ":memory:" in url:
            return create_engine(url, connect_args=connect_args, poolclass=StaticPool)
        return create_engine(url, connect_args=connect_args)

    # PostgreSQL Demo DB configuration with Neon scale-to-zero recovery
    return create_engine(
        url,
        pool_size=min(cfg.DB_POOL_SIZE, 5),
        max_overflow=min(cfg.DB_MAX_OVERFLOW, 5),
        pool_timeout=cfg.DB_POOL_TIMEOUT,
        pool_pre_ping=cfg.DB_POOL_PRE_PING,
    )


# Application-level global engine and sessionmaker (Operational)
engine: Engine = create_db_engine()
SessionLocal: sessionmaker[Session] = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)

# Isolated Demo Mode engine and sessionmaker (never shared with operational sessions)
demo_engine: Engine = create_demo_db_engine()
DemoSessionLocal: sessionmaker[Session] = sessionmaker(
    bind=demo_engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_operational_db(request: Request) -> Generator[Session, None, None]:
    """FastAPI dependency always yielding an operational database session."""
    override = request.app.dependency_overrides.get(get_db)
    if override is not None:
        yield from override()
        return

    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_demo_db() -> Generator[Session, None, None]:
    """FastAPI dependency always yielding an isolated Demo Mode database session."""
    session = DemoSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a session routed to Demo DB or Operational DB based on active mode."""
    from app.demo.state import is_demo_mode_active

    session_factory = DemoSessionLocal if is_demo_mode_active() else SessionLocal
    session = session_factory()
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

