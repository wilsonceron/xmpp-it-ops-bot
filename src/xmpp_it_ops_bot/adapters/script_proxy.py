"""Dynamic-list adapter delegating to operator-supplied scripts.

In production each firewall dynamic list was a text file served over
HTTP, edited by helper scripts that encoded the internal network
layout, so those scripts are not published. This adapter keeps the
integration shape: validated input, argument-list subprocess (never a
shell), and script paths supplied by configuration. One instance
serves the general IP list, another the isolated-network list.
"""

from __future__ import annotations

import logging
import subprocess

from ..config import DynamicListConfig

log = logging.getLogger(__name__)


class ScriptDynamicList:
    def __init__(self, config: DynamicListConfig) -> None:
        self._config = config

    def _run(self, script: str, *params: str) -> str:
        if not script:
            return "Dynamic-list helper script is not configured"
        try:
            output = subprocess.check_output(
                [script, *params], text=True, timeout=30
            )
            return output.strip() or "Done"
        except (OSError, subprocess.SubprocessError):
            log.exception("Dynamic-list helper failed: %s", script)
            return "Dynamic-list operation failed; the error was logged."

    def allow(self, ip: str) -> str:
        return self._run(self._config.allow_script, ip)

    def deny(self, ip: str) -> str:
        return self._run(self._config.deny_script, ip)

    def list_allowed(self) -> str:
        return self._run(self._config.list_script)

    def status(self, ip: str) -> str:
        return self._run(self._config.status_script, ip)


# Backwards-compatible name from the first clean version.
ScriptProxy = ScriptDynamicList
