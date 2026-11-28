"""Background monitoring worker for active rollouts."""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.database import SessionLocal
from app.demo.state import is_demo_mode_active
from app.rollouts.db_models import RolloutRecord
from app.services.errors import ChronicleWriteError, PrometheusNotConfiguredError
from app.services.guard_orchestrator import DuplicateWindowError, GuardOrchestrator
from rampart.chronicle.repository import ChronicleRepository

logger = logging.getLogger(__name__)


class MonitoringWorker:
    """Background polling worker evaluating active rollouts periodically.

    The worker tracks its own lifecycle and last-cycle outcome so the UI can
    distinguish DISABLED, RUNNING, STOPPED, and UNAVAILABLE states without
    guessing. Raw exception text is never exposed through ``status()``.
    """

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

        self._started_at: Optional[datetime] = None
        self._last_cycle_at: Optional[datetime] = None
        self._last_cycle_evaluated: int = 0
        self._last_error: Optional[str] = None
        self._last_error_type: Optional[str] = None
        self._last_error_at: Optional[datetime] = None

    def _get_rollout_lock(self, rollout_id: str) -> threading.Lock:
        with self._global_lock:
            if rollout_id not in self._active_rollout_locks:
                self._active_rollout_locks[rollout_id] = threading.Lock()
            return self._active_rollout_locks[rollout_id]

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def evaluate_single_rollout(
        self,
        rollout_id: str,
        db: Session,
        chronicle_repo: ChronicleRepository,
        *,
        window_start: Optional[datetime] = None,
        window_end: Optional[datetime] = None,
    ) -> bool:
        """Evaluate a single rollout safely with mutual exclusion.

        Returns True when an evaluation completed, False when it was skipped.
        """
        lock = self._get_rollout_lock(rollout_id)
        if not lock.acquire(blocking=False):
            logger.info("Evaluation for rollout '%s' is already in progress. Skipping.", rollout_id)
            return False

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
            return True
        except DuplicateWindowError:
            logger.debug("Window for rollout '%s' already evaluated.", rollout_id)
            return False
        except PrometheusNotConfiguredError:
            # This is an expected configuration state, not a worker crash.
            self._record_error("Prometheus is not configured or not connected.", "PROMETHEUS_NOT_CONFIGURED")
            return False
        except ChronicleWriteError:
            self._record_error(
                "Guard evidence could not be written to the Chronicle journal.",
                "CHRONICLE_WRITE_FAILED",
            )
            return False
        except Exception as exc:
            logger.error("Error evaluating active rollout '%s'.", rollout_id, exc_info=True)
            self._record_error("Rollout evaluation failed. See server logs.", type(exc).__name__)
            return False
        finally:
            lock.release()

    def _record_error(self, message: str, error_type: str) -> None:
        self._last_error = message
        self._last_error_type = error_type
        self._last_error_at = datetime.now(timezone.utc)

    def run_once(self) -> int:
        """Run a single polling cycle across all active rollouts.

        Returns the number of rollouts successfully evaluated.
        """
        if is_demo_mode_active(self.settings):
            self._last_cycle_at = datetime.now(timezone.utc)
            self._last_cycle_evaluated = 0
            return 0

        with self._session_factory() as db:
            active_rollouts = db.execute(
                select(RolloutRecord.rollout_id).where(RolloutRecord.status == "ACTIVE")
            ).scalars().all()

        evaluated = 0
        if active_rollouts:
            chronicle_repo = ChronicleRepository(session_factory=self._session_factory)
            for rollout_id in active_rollouts:
                with self._session_factory() as db:
                    if self.evaluate_single_rollout(
                        rollout_id=rollout_id,
                        db=db,
                        chronicle_repo=chronicle_repo,
                    ):
                        evaluated += 1

        self._last_cycle_at = datetime.now(timezone.utc)
        self._last_cycle_evaluated = evaluated
        return evaluated

    def _worker_loop(self) -> None:
        """Main loop executing periodically until stopped."""
        logger.info("RAMPART background monitoring worker started.")
        while not self._stop_event.is_set():
            try:
                self.run_once()
            except Exception as exc:
                logger.error("Unexpected error in monitoring worker loop.", exc_info=True)
                self._record_error("Monitoring cycle failed. See server logs.", type(exc).__name__)

            self._stop_event.wait(self.poll_interval_seconds)
        logger.info("RAMPART background monitoring worker stopped.")

    def start(self) -> None:
        """Start the background monitoring worker thread."""
        if self.is_running:
            return
        self._stop_event.clear()
        self._started_at = datetime.now(timezone.utc)
        self._thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Signal the background monitoring worker to stop and wait for it."""
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=5.0)
        self._thread = None

    def status(self) -> Dict[str, Any]:
        """Return a safe lifecycle snapshot for the monitoring worker."""
        enabled = bool(self.settings.MONITORING_WORKER_ENABLED)
        if not enabled:
            state = "DISABLED"
        elif self.is_running:
            state = "RUNNING"
        else:
            state = "STOPPED"

        return {
            "state": state,
            "enabled": enabled,
            "is_running": self.is_running,
            "poll_interval_seconds": self.poll_interval_seconds,
            "window_minutes": self.window_minutes,
            "started_at": self._started_at,
            "last_cycle_at": self._last_cycle_at,
            "last_cycle_evaluated_rollouts": self._last_cycle_evaluated,
            "last_error": self._last_error,
            "last_error_type": self._last_error_type,
            "last_error_at": self._last_error_at,
        }
