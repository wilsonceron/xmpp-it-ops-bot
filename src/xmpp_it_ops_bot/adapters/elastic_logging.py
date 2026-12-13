"""Elasticsearch event logging with certificate verification on.

The internal deployment had verification disabled in configuration;
here it defaults to on and can only be relaxed explicitly by the
operator through ``ELASTIC_VERIFY_CERTS``.
"""

from __future__ import annotations

import datetime
import logging

from ..config import ElasticConfig

log = logging.getLogger(__name__)


class ElasticEventLog:
    def __init__(self, config: ElasticConfig) -> None:
        self._config = config
        self._client = None

    def _connect(self):
        if self._client is None:
            from elasticsearch import Elasticsearch  # optional dependency

            self._client = Elasticsearch(
                self._config.url,
                basic_auth=(self._config.username, self._config.password),
                ca_certs=self._config.ca_certs or None,
                verify_certs=self._config.verify_certs,
            )
        return self._client

    def log_event(self, user_id: str, event: dict) -> None:
        document = {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "user": user_id,
            **event,
        }
        try:
            self._connect().index(index=self._config.index, document=document)
        except Exception:
            log.exception("Failed to index event for %s", user_id)
