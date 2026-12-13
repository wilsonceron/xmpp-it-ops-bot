"""XMPP transport on slixmpp, a maintained library.

The internal bot ran on a third-party framework from 2007-2012 under
GPLv3. This thin adapter replaces it: it only moves messages between
the XMPP server and the transport-independent dispatcher in ``bot.py``,
so commands, authorization and the task queue are testable offline.

NOTE: this adapter is written against the slixmpp API but has not been
exercised against a live XMPP server in this repository's test suite;
validate it against your own server before production use.
"""

from __future__ import annotations

import logging
from typing import Callable

from ..config import XmppConfig

log = logging.getLogger(__name__)

MessageHandler = Callable[[str, str], str | None]


class SlixmppTransport:
    def __init__(self, config: XmppConfig, handler: MessageHandler) -> None:
        self._config = config
        self._handler = handler
        self._client = None

    def send(self, user_id: str, text: str) -> None:
        if self._client is not None:
            self._client.send_message(mto=user_id, mbody=text, mtype="chat")

    def run(self) -> None:  # pragma: no cover - needs a live server
        try:
            import slixmpp
        except ImportError as exc:
            raise RuntimeError(
                "slixmpp is required for live mode: pip install slixmpp"
            ) from exc

        handler = self._handler
        transport = self

        class Bot(slixmpp.ClientXMPP):
            def __init__(self, jid, password):
                super().__init__(jid, password)
                self.add_event_handler("session_start", self._start)
                self.add_event_handler("message", self._message)

            def _start(self, _event):
                self.send_presence()
                self.get_roster()

            def _message(self, msg):
                if msg["type"] not in ("chat", "normal"):
                    return
                user_id = str(msg["from"].bare)
                reply = handler(user_id, str(msg["body"]))
                if reply:
                    msg.reply(reply).send()

        self._client = Bot(self._config.jid, self._config.password)
        transport._client = self._client
        if self._config.host:
            self._client.connect((self._config.host, self._config.port))
        else:
            self._client.connect()
        self._client.process(forever=True)
