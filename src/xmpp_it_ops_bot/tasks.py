"""Long-task queue: slow work never blocks the conversation.

Preserved from the original bot: the user is told the request was
received, a worker thread runs it, and the result is sent back when it
finishes. Failures are reported to the user and audit-logged, not
swallowed. The one deliberate exception is password generation, which
is enqueued with ``audit=False``: neither the request nor the
generated password ever reaches the audit log.
"""

from __future__ import annotations

import logging
import queue
import threading
from typing import Callable, Optional

from .adapters.base import EventLog

log = logging.getLogger(__name__)

SendFn = Callable[[str, str], None]


class TaskQueue:
    def __init__(self, send: SendFn, events: Optional[EventLog] = None) -> None:
        self._send = send
        self._events = events
        self._queue: queue.Queue = queue.Queue()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def enqueue(
        self,
        user_id: str,
        callback: Callable[[], str],
        label: str = "task",
        audit: bool = True,
    ) -> None:
        self._send(user_id, "Your request was received and is being processed...")
        self._queue.put((user_id, callback, label, audit))

    def _audit(self, user_id: str, label: str, success: bool) -> None:
        if self._events is not None:
            self._events.log_event(
                user_id,
                {"command": label, "success": success, "detail": "async task"},
            )

    def _worker(self) -> None:
        while True:
            user_id, callback, label, audit = self._queue.get()
            try:
                result = callback()
                self._send(user_id, f"Result of your request:\n{result}")
                if audit:
                    self._audit(user_id, label, True)
            except Exception:
                log.exception("Long task failed for %s", user_id)
                self._send(user_id, "Your request failed; the error was logged.")
                if audit:
                    self._audit(user_id, label, False)
            finally:
                self._queue.task_done()

    def join(self, timeout: float | None = None) -> None:
        """Wait until queued tasks finish (used by tests and the demo)."""
        self._queue.join()
