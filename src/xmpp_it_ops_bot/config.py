"""Configuration from environment variables only.

No server, account or secret is hard-coded. Copy ``.env.example`` to
``.env`` (or export the variables) and fill in your own environment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _get(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _get_bool(name: str, default: bool = True) -> bool:
    raw = _get(name)
    if not raw:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class XmppConfig:
    jid: str = ""
    password: str = ""
    host: str = ""  # optional explicit host; empty = DNS SRV lookup
    port: int = 5222


@dataclass(frozen=True)
class DirectoryConfig:
    """LDAP / Active Directory connection (generic; no internal layout)."""

    url: str = ""  # e.g. ldaps://directory.example.org
    bind_dn: str = ""
    bind_password: str = ""
    base_dn: str = ""  # e.g. DC=example,DC=org
    users_group: str = "bot-users"
    admins_level_1_group: str = "bot-admins-level-1"
    admins_level_2_group: str = "bot-admins-level-2"
    verify_certs: bool = True


@dataclass(frozen=True)
class UpdatesConfig:
    # Connection data for the operator's own update-server adapter;
    # the shipped fake ignores it. The weekly schedule and recipients
    # drive the scheduled report in live mode.
    host: str = ""
    username: str = ""
    password: str = ""
    weekly_day: str = "mon"
    weekly_time: str = "08:00"
    report_recipients: tuple[str, ...] = ()


@dataclass(frozen=True)
class DynamicListConfig:
    # Helper scripts that edit/read one firewall dynamic list are
    # deployment-specific and intentionally not shipped; point these
    # at your own reviewed scripts.
    allow_script: str = ""
    deny_script: str = ""
    list_script: str = ""
    status_script: str = ""


@dataclass(frozen=True)
class ReportsConfig:
    # Where protected report archives are published and how long the
    # download link lives. The shipped delivery adapter is a fake.
    report_dir: str = "reports"
    base_url: str = "https://reports.example.org"
    expiry_minutes: int = 15


@dataclass(frozen=True)
class ElasticConfig:
    url: str = ""
    username: str = ""
    password: str = ""
    index: str = "xmpp-it-ops-bot"
    ca_certs: str = ""
    verify_certs: bool = True  # secure by default


@dataclass(frozen=True)
class Config:
    xmpp: XmppConfig = field(default_factory=XmppConfig)
    directory: DirectoryConfig = field(default_factory=DirectoryConfig)
    updates: UpdatesConfig = field(default_factory=UpdatesConfig)
    ip_list: DynamicListConfig = field(default_factory=DynamicListConfig)
    isolated_list: DynamicListConfig = field(default_factory=DynamicListConfig)
    reports: ReportsConfig = field(default_factory=ReportsConfig)
    elastic: ElasticConfig = field(default_factory=ElasticConfig)
    voucher_csv: str = "examples/synthetic_vouchers.csv"

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            xmpp=XmppConfig(
                jid=_get("XMPP_JID"),
                password=_get("XMPP_PASSWORD"),
                host=_get("XMPP_HOST"),
                port=int(_get("XMPP_PORT", "5222")),
            ),
            directory=DirectoryConfig(
                url=_get("DIRECTORY_URL"),
                bind_dn=_get("DIRECTORY_BIND_DN"),
                bind_password=_get("DIRECTORY_BIND_PASSWORD"),
                base_dn=_get("DIRECTORY_BASE_DN"),
                users_group=_get("DIRECTORY_USERS_GROUP", "bot-users"),
                admins_level_1_group=_get(
                    "DIRECTORY_ADMINS_LEVEL_1_GROUP", "bot-admins-level-1"
                ),
                admins_level_2_group=_get(
                    "DIRECTORY_ADMINS_LEVEL_2_GROUP", "bot-admins-level-2"
                ),
                verify_certs=_get_bool("DIRECTORY_VERIFY_CERTS", True),
            ),
            updates=UpdatesConfig(
                host=_get("UPDATES_HOST"),
                username=_get("UPDATES_USERNAME"),
                password=_get("UPDATES_PASSWORD"),
                weekly_day=_get("UPDATES_WEEKLY_DAY", "mon"),
                weekly_time=_get("UPDATES_WEEKLY_TIME", "08:00"),
                report_recipients=tuple(
                    r.strip()
                    for r in _get("UPDATES_REPORT_RECIPIENTS").split(",")
                    if r.strip()
                ),
            ),
            ip_list=DynamicListConfig(
                allow_script=_get("IP_LIST_ALLOW_SCRIPT"),
                deny_script=_get("IP_LIST_DENY_SCRIPT"),
                list_script=_get("IP_LIST_LIST_SCRIPT"),
                status_script=_get("IP_LIST_STATUS_SCRIPT"),
            ),
            isolated_list=DynamicListConfig(
                allow_script=_get("ISOLATED_LIST_ALLOW_SCRIPT"),
                deny_script=_get("ISOLATED_LIST_DENY_SCRIPT"),
                list_script=_get("ISOLATED_LIST_LIST_SCRIPT"),
                status_script=_get("ISOLATED_LIST_STATUS_SCRIPT"),
            ),
            reports=ReportsConfig(
                report_dir=_get("REPORT_DIR", "reports"),
                base_url=_get("REPORT_BASE_URL", "https://reports.example.org"),
                expiry_minutes=int(_get("REPORT_EXPIRY_MINUTES", "15")),
            ),
            elastic=ElasticConfig(
                url=_get("ELASTIC_URL"),
                username=_get("ELASTIC_USERNAME"),
                password=_get("ELASTIC_PASSWORD"),
                index=_get("ELASTIC_INDEX", "xmpp-it-ops-bot"),
                ca_certs=_get("ELASTIC_CA_CERTS"),
                verify_certs=_get_bool("ELASTIC_VERIFY_CERTS", True),
            ),
            voucher_csv=_get("VOUCHER_CSV", "examples/synthetic_vouchers.csv"),
        )

    def validate_for_live(self) -> list[str]:
        """Problems that must be fixed before connecting to a real server."""
        problems = []
        if not self.xmpp.jid:
            problems.append("XMPP_JID is not set")
        if not self.xmpp.password:
            problems.append("XMPP_PASSWORD is not set")
        return problems
