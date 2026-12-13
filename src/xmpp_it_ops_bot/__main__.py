"""Entry point.

``python -m xmpp_it_ops_bot demo`` runs an offline scripted conversation
against synthetic fakes. ``python -m xmpp_it_ops_bot run`` connects to a
real XMPP server using environment configuration (see ``.env.example``)
and starts the scheduled weekly update report.
"""

from __future__ import annotations

import logging
import sys
import time

from .bot import OpsBot, build_demo_bot
from .commands import Services
from .config import Config
from .tasks import TaskQueue

DEMO_SCRIPT = [
    ("alice@example.org", "help"),
    ("alice@example.org", "ping host.example.org"),
    ("alice@example.org", "user bob"),  # support diagnosis
    ("alice@example.org", "ip status 192.0.2.10"),  # consulting is support work
    ("alice@example.org", "ip deny 192.0.2.10"),  # denied: changing is level 2
    ("alice@example.org", "wifi"),
    ("carol@example.org", "ip deny 192.0.2.10"),  # level-2 admin, incident
    ("carol@example.org", "isolated allow 192.0.2.20"),
    ("carol@example.org", "internet standard bob on"),
    ("carol@example.org", "access vpn alice on"),  # denied: VPN is level 1
    ("dave@example.org", "access vpn alice on"),  # level-1 admin
    ("dave@example.org", "updates report"),
    ("mallory@example.org", "help"),  # not authorized at all
]


def demo() -> int:
    sent: list[tuple[str, str]] = []

    def send(user_id: str, text: str) -> None:
        sent.append((user_id, text))
        print(f"bot -> {user_id}: {text}")

    bot = build_demo_bot(send)
    for user_id, text in DEMO_SCRIPT:
        print(f"{user_id} -> bot: {text}")
        reply = bot.handle(user_id, text)
        if reply:
            send(user_id, reply)
    time.sleep(0.5)  # let queued long tasks deliver
    return 0


def run() -> int:  # pragma: no cover - needs a live server
    from .adapters.elastic_logging import ElasticEventLog
    from .adapters.fakes import (
        FakeNetwork,
        FakeReportDelivery,
        FakeUpdates,
        NullEventLog,
        VoucherStore,
    )
    from .adapters.ldap_directory import LdapDirectory
    from .adapters.script_proxy import ScriptDynamicList
    from .adapters.xmpp_client import SlixmppTransport
    from .reports import WeeklyReportScheduler

    config = Config.from_env()
    problems = config.validate_for_live()
    if problems:
        for problem in problems:
            print(f"Configuration error: {problem}", file=sys.stderr)
        return 2

    directory = LdapDirectory(config.directory)
    events = (
        ElasticEventLog(config.elastic) if config.elastic.url else NullEventLog()
    )
    transport_holder: dict = {}

    def send(user_id: str, text: str) -> None:
        transport = transport_holder.get("transport")
        if transport is not None:
            transport.send(user_id, text)

    # Honest limits, declared in the README: updates, network queries
    # and report delivery ship as fakes/interfaces. Replace them with
    # adapters for your patch server, workstations and report store
    # before relying on their answers in production.
    updates = FakeUpdates()
    services = Services(
        directory=directory,
        updates=updates,
        ip_list=ScriptDynamicList(config.ip_list),
        isolated_list=ScriptDynamicList(config.isolated_list),
        network=FakeNetwork(),
        vouchers=VoucherStore(config.voucher_csv),
        reports=FakeReportDelivery(config.reports.expiry_minutes),
        events=events,
        tasks=TaskQueue(send, events),
    )
    bot = OpsBot(directory, services)

    def weekly_report() -> None:
        report = updates.weekly_report()
        for recipient in config.updates.report_recipients:
            send(recipient, report)
        events.log_event(
            "scheduler",
            {"command": "updates report", "success": True, "detail": "weekly"},
        )

    if config.updates.report_recipients:
        WeeklyReportScheduler(
            config.updates.weekly_day,
            config.updates.weekly_time,
            weekly_report,
        ).start()

    transport = SlixmppTransport(config.xmpp, bot.handle)
    transport_holder["transport"] = transport
    transport.run()
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = argv if argv is not None else sys.argv[1:]
    if args == ["demo"]:
        return demo()
    if args == ["run"]:
        return run()
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
