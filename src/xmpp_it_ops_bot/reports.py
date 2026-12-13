"""Scheduled weekly update report.

Production behaviour: instead of opening the patch console every day,
the operator waited for the bot. Once a week it reported updates
awaiting approval, new computers that had appeared without a target
group, and obsolete machines flagged for support.

The scheduler here is deliberately small: a pure ``should_run`` check
(testable offline) plus an optional daemon thread for live mode.
"""

from __future__ import annotations

import datetime
import logging
import threading
from typing import Callable, Optional

log = logging.getLogger(__name__)

_DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


class WeeklyReportScheduler:
    def __init__(
        self,
        day: str,
        time_hhmm: str,
        job: Callable[[], None],
    ) -> None:
        if day.lower() not in _DAYS:
            raise ValueError(f"Invalid weekday: {day!r} (use mon..sun)")
        hour, _, minute = time_hhmm.partition(":")
        self._weekday = _DAYS[day.lower()]
        self._hour = int(hour)
        self._minute = int(minute or 0)
        self._job = job
        self._last_run_date: Optional[datetime.date] = None
        self._stop = threading.Event()

    def should_run(self, now: datetime.datetime) -> bool:
        if now.weekday() != self._weekday:
            return False
        if (now.hour, now.minute) < (self._hour, self._minute):
            return False
        return self._last_run_date != now.date()

    def run_due(self, now: datetime.datetime) -> bool:
        """Run the job if due at ``now``; return whether it ran."""
        if not self.should_run(now):
            return False
        self._last_run_date = now.date()
        self._job()
        return True

    def start(self) -> threading.Thread:  # pragma: no cover - live loop
        def loop() -> None:
            while not self._stop.wait(30):
                try:
                    self.run_due(datetime.datetime.now())
                except Exception:
                    log.exception("Weekly report job failed")

        thread = threading.Thread(target=loop, daemon=True)
        thread.start()
        return thread

    def stop(self) -> None:
        self._stop.set()
