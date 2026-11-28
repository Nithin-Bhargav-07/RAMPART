"""Thread-safe Demo Mode state management with PostgreSQL persistence and test isolation."""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.config import Settings, get_settings
from app.database import Base


class DemoModeStateRecord(Base):
    """Persisted Demo Mode state inside the isolated Demo database."""

    __tablename__ = "demo_mode_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    scenario_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    loaded_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


@dataclass
class DemoModeSnapshot:
    """Snapshot of the active Demo Mode session."""

    active: bool = False
    scenario_id: Optional[str] = None
    loaded_at: Optional[str] = None


class DemoModeStateManager:
    """Manages whether Demo Mode is currently active and which scenario is loaded.

    - In TEST mode (`ENVIRONMENT == 'test'` or `OPERATING_MODE == 'TEST'`), state is
      in-memory unless an explicit `target_engine` is passed by a persistence test.
    - When `DEMO_DATABASE_URL` is PostgreSQL (e.g. Neon), state is persisted in the
      `demo_mode_state` table of the isolated Demo database so it survives ephemeral
      container restarts and spin-downs.
    - For local SQLite development, state is persisted to `DEMO_STATE_FILE`.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._memory_state = DemoModeSnapshot()

    def _is_test_env(self, settings: Settings) -> bool:
        return settings.ENVIRONMENT == "test" or settings.OPERATING_MODE == "TEST"

    def _use_db_persistence(self, settings: Settings, target_engine: Engine | None) -> bool:
        if target_engine is not None:
            return True
        if self._is_test_env(settings):
            return False
        url = (settings.DEMO_DATABASE_URL or "").lower()
        return url.startswith("postgres")

    def _resolve_engine(self, target_engine: Engine | None) -> Engine:
        if target_engine is not None:
            return target_engine
        from app.database import demo_engine

        return demo_engine

    def _ensure_state_table(self, eng: Engine) -> None:
        DemoModeStateRecord.__table__.create(bind=eng, checkfirst=True)

    def _state_path(self, settings: Settings) -> Path:
        return Path(settings.DEMO_STATE_FILE)

    def get_state(
        self,
        settings: Settings | None = None,
        target_engine: Engine | None = None,
    ) -> DemoModeSnapshot:
        cfg = settings or get_settings()
        with self._lock:
            if self._use_db_persistence(cfg, target_engine):
                eng = self._resolve_engine(target_engine)
                self._ensure_state_table(eng)
                with Session(eng) as db:
                    rec = db.execute(
                        select(DemoModeStateRecord).where(DemoModeStateRecord.id == 1)
                    ).scalar_one_or_none()
                    if rec is None:
                        return DemoModeSnapshot(active=(cfg.OPERATING_MODE == "DEMO"))
                    return DemoModeSnapshot(
                        active=bool(rec.active) or (cfg.OPERATING_MODE == "DEMO"),
                        scenario_id=rec.scenario_id,
                        loaded_at=rec.loaded_at,
                    )

            if self._is_test_env(cfg):
                return DemoModeSnapshot(
                    active=self._memory_state.active,
                    scenario_id=self._memory_state.scenario_id,
                    loaded_at=self._memory_state.loaded_at,
                )

            path = self._state_path(cfg)
            if not path.exists():
                return DemoModeSnapshot(active=(cfg.OPERATING_MODE == "DEMO"))
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                return DemoModeSnapshot(
                    active=bool(raw.get("active", False)) or (cfg.OPERATING_MODE == "DEMO"),
                    scenario_id=raw.get("scenario_id"),
                    loaded_at=raw.get("loaded_at"),
                )
            except Exception:
                return DemoModeSnapshot(active=(cfg.OPERATING_MODE == "DEMO"))

    def set_active(
        self,
        scenario_id: str,
        loaded_at: str,
        settings: Settings | None = None,
        target_engine: Engine | None = None,
    ) -> DemoModeSnapshot:
        cfg = settings or get_settings()
        snap = DemoModeSnapshot(active=True, scenario_id=scenario_id, loaded_at=loaded_at)
        with self._lock:
            if self._use_db_persistence(cfg, target_engine):
                eng = self._resolve_engine(target_engine)
                self._ensure_state_table(eng)
                with Session(eng) as db:
                    rec = db.execute(
                        select(DemoModeStateRecord).where(DemoModeStateRecord.id == 1)
                    ).scalar_one_or_none()
                    if rec is None:
                        rec = DemoModeStateRecord(
                            id=1,
                            active=True,
                            scenario_id=scenario_id,
                            loaded_at=loaded_at,
                        )
                        db.add(rec)
                    else:
                        rec.active = True
                        rec.scenario_id = scenario_id
                        rec.loaded_at = loaded_at
                    db.commit()
                self._memory_state = snap
                return snap

            if self._is_test_env(cfg):
                self._memory_state = snap
                return snap

            path = self._state_path(cfg)
            path.write_text(json.dumps(asdict(snap), indent=2), encoding="utf-8")
            return snap

    def exit_demo(
        self,
        settings: Settings | None = None,
        target_engine: Engine | None = None,
    ) -> DemoModeSnapshot:
        cfg = settings or get_settings()
        snap = DemoModeSnapshot(active=False, scenario_id=None, loaded_at=None)
        with self._lock:
            if self._use_db_persistence(cfg, target_engine):
                eng = self._resolve_engine(target_engine)
                self._ensure_state_table(eng)
                with Session(eng) as db:
                    rec = db.execute(
                        select(DemoModeStateRecord).where(DemoModeStateRecord.id == 1)
                    ).scalar_one_or_none()
                    if rec is not None:
                        rec.active = False
                        rec.scenario_id = None
                        rec.loaded_at = None
                        db.commit()
                self._memory_state = snap
                return snap

            if self._is_test_env(cfg):
                self._memory_state = snap
                return snap

            path = self._state_path(cfg)
            if path.exists():
                path.write_text(json.dumps(asdict(snap), indent=2), encoding="utf-8")
            return snap

    def is_active(
        self,
        settings: Settings | None = None,
        target_engine: Engine | None = None,
    ) -> bool:
        cfg = settings or get_settings()
        if cfg.OPERATING_MODE == "DEMO":
            return True
        return self.get_state(cfg, target_engine=target_engine).active


demo_state_manager = DemoModeStateManager()


def is_demo_mode_active(settings: Settings | None = None) -> bool:
    """Return True if Demo Mode is currently active."""
    return demo_state_manager.is_active(settings)
