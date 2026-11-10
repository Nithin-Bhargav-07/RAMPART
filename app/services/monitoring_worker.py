"""Background monitoring worker for active rollouts."""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.database import SessionLocal
from app.rollouts.db_models import RolloutRecord
from app.services.guard_orchestrator import DuplicateWindowError, GuardOrchestrator
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger(__name__)


class MonitoringWorker:
    """Background polling worker evaluating active rollouts periodically."""

    def __init__(
        self,
        settings: Settings,
        poll_interval_seconds: float = 30.0,
        window_minutes: int = 5,
        session_factory: Optional[sessionmaker[Session]] = None,
    ) -> None:
        self.settings = settings
        self.poll_interval_seconds = poll_interval_seconds
        self.window_minutes = window_minutes
        self._session_factory = session_factory or SessionLocal
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._active_rollout_locks: Dict[str, threading.Lock] = {}
        self._global_lock = threading.Lock()

    def _get_rollout_lock(self, rollout_id: str) -> threading.Lock:
        with self._global_lock:
            if rollout_id not in self._active_rollout_locks:
                self._active_rollout_locks[rollout_id] = threading.Lock()
            return self._active_rollout_locks[rollout_id]

    def evaluate_single_rollout(
        self,
        rollout_id: str,
        db: Session,
        chronicle_repo: ChronicleRepository,
        *,
        window_start: Optional[datetime] = None,
        window_end: Optional[datetime] = None,
    ) -> None:
        """Evaluate a single rollout safely with mutual exclusion."""
        lock = self._get_rollout_lock(rollout_id)
        if not lock.acquire(blocking=False):
            logger.info("Evaluation for rollout '%s' is already in progress. Skipping.", rollout_id)
            return

        try:
            now = datetime.now(timezone.utc)
            w_end = window_end or now
            w_start = window_start or (w_end - timedelta(minutes=self.window_minutes))

            GuardOrchestrator.evaluate_rollout(
                rollout_id=rollout_id,
                window_start=w_start,
                window_end=w_end,
                db=db,
                settings=self.settings,
                chronicle_repo=chronicle_repo,
            )
        except DuplicateWindowError:
            logger.debug("Window for rollout '%s' already evaluated.", rollout_id)
        except Exception as exc:
            logger.error("Error evaluating active rollout '%s': %s", rollout_id, exc, exc_info=True)
        finally:
            lock.release()

    def run_once(self) -> None:
        """Run a single polling cycle across all active rollouts."""
        with self._session_factory() as db:
            active_rollouts = db.execute(
                select(RolloutRecord.rollout_id).where(RolloutRecord.status == "ACTIVE")
            ).scalars().all()

        if not active_rollouts:
            return

        chronicle_repo = ChronicleRepository(session_factory=self._session_factory)
        for rollout_id in active_rollouts:
            with self._session_factory() as db:
                self.evaluate_single_rollout(
                    rollout_id=rollout_id,
                    db=db,
                    chronicle_repo=chronicle_repo,
                )

    def _worker_loop(self) -> None:
        """Main loop executing periodically until stopped."""
        logger.info("RAMPART background monitoring worker started.")
        while not self._stop_event.is_set():
            try:
                self.run_once()
            except Exception as exc:
                logger.error("Unexpected error in monitoring worker loop: %s", exc)

            self._stop_event.wait(self.poll_interval_seconds)
        logger.info("RAMPART background monitoring worker stopped.")

    def start(self) -> None:
        """Start the background monitoring worker thread."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Signal the background monitoring worker to stop and wait for it."""
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=5.0)
            self._thread = None
