"""Chat commands, genericized from the internal bot.

Authorization follows the intended privilege escalation, checked
before every command and subcommand:

- **authorized IT user** (support): consult and diagnose — help, ping,
  password generation, own Wi-Fi voucher, IP status, user lookup,
  password reset, offboarding disable, single-host software search,
  vulnerability spot check;
- **admin level 2** (network team): everything above, plus allow/deny
  on the firewall dynamic lists, internet access categories, group
  listings, re-enabling accounts, network-wide software search;
- **admin level 1** (security, strictest): everything above, plus
  VPN and USB grants, the full voucher list and patch reporting.

Institutional category and group names became neutral ones (internet
categories basic / standard / privileged, plus vpn and usb toggles;
the segmented network became the "isolated network"). Every argument
is validated before it reaches an adapter, and slow commands run
through the task queue.
"""

from __future__ import annotations

import ipaddress
import logging
from dataclasses import dataclass
from typing import Callable, Optional

from .adapters.base import (
    DirectoryAdapter,
    DynamicListAdapter,
    EventLog,
    NetworkAdapter,
    ReportDeliveryAdapter,
    UpdatesAdapter,
)
from .adapters.fakes import VoucherStore
from .passwords import generate_password
from .tasks import TaskQueue
from .validation import (
    ValidationError,
    validate_host,
    validate_ip,
    validate_network,
    validate_software_name,
    validate_username,
)

log = logging.getLogger(__name__)

INTERNET_CATEGORIES = ("basic", "standard", "privileged")
ACCESS_TOGGLES = ("vpn", "usb")
LISTABLE_GROUPS = tuple(
    f"access-{name}" for name in INTERNET_CATEGORIES + ACCESS_TOGGLES
)

_ROLE_LEVEL = {"admin-level-1": 1, "admin-level-2": 2, "user": 3}


@dataclass
class Services:
    directory: DirectoryAdapter
    updates: UpdatesAdapter
    ip_list: DynamicListAdapter
    isolated_list: DynamicListAdapter
    network: NetworkAdapter
    vouchers: VoucherStore
    reports: ReportDeliveryAdapter
    events: EventLog
    tasks: TaskQueue


@dataclass(frozen=True)
class Command:
    name: str
    required_level: Optional[int]  # None, 2 or 1 (see permissions.py)
    usage: str
    handler: Callable[["Context", list[str]], Optional[str]]
    audit: bool = True


@dataclass
class Context:
    user_id: str
    role: str
    services: Services

    def require(self, level: int) -> Optional[str]:
        """Denial message if this role is below ``level``, else None."""
        if _ROLE_LEVEL.get(self.role, 99) <= level:
            return None
        if level == 1:
            return "Requires level-1 administrator"
        return "Requires administrator privileges"


def _help(ctx: Context, args: list[str]) -> str:
    lines = [
        "Support commands:",
        "  help - this message",
        "  ping <host> - check reachability, no terminal needed",
        "  genpwd - generate a strong password",
        "  wifi - get a Wi-Fi voucher; wifi list - your voucher",
        "  ip status <ip> - is this address allowed?",
        "  isolated status <ip> - isolated-network list status",
        "  user <username> - directory lookup for support diagnosis",
        "  reset-password <username> - reset with a temporary password",
        "  disable <username> - offboarding: remove all access, disable",
        "  search-software <host> <software> - one machine",
        "  vuln-check <host> - known-vulnerability spot check",
    ]
    if ctx.require(2) is None:
        lines += [
            "Level-2 administrator commands (network team):",
            "  ip allow|deny <ip> / ip list - firewall dynamic list",
            "  isolated allow|deny <ip> / isolated list - isolated network",
            "  internet <basic|standard|privileged> <username> on|off",
            "  group <access-...> - list members of an access group",
            "  enable <username> - re-enable an account",
            "  search-software <network> <software> - whole network, "
            "report delivered as a protected archive",
        ]
    if ctx.require(1) is None:
        lines += [
            "Level-1 administrator commands (security):",
            "  access <vpn|usb> <username> on|off",
            "  wifi report / wifi listall - voucher pool and assignments",
            "  updates - unapproved updates and ungrouped computers",
            "  updates report - the weekly patch report, on demand",
        ]
    return "\n".join(lines)


def _ping(ctx: Context, args: list[str]) -> str:
    if len(args) != 1:
        return "Usage: ping <host>"
    return ctx.services.network.ping(validate_host(args[0]))


def _genpwd(ctx: Context, args: list[str]) -> None:
    # Neither the request nor the generated password is audit-logged.
    ctx.services.tasks.enqueue(
        ctx.user_id, generate_password, label="genpwd", audit=False
    )
    return None


def _wifi(ctx: Context, args: list[str]) -> str:
    if not args:
        return ctx.services.vouchers.issue(ctx.user_id)
    if args == ["list"]:
        return ctx.services.vouchers.own(ctx.user_id)
    if args in (["report"], ["listall"]):
        if denial := ctx.require(1):
            return denial
        if args == ["report"]:
            return ctx.services.vouchers.report()
        return ctx.services.vouchers.list_all()
    return "Usage: wifi [list|report|listall]"


def _dynamic_list(
    ctx: Context, args: list[str], adapter: DynamicListAdapter, name: str
) -> str:
    usage = f"Usage: {name} allow|deny|status <ip> | {name} list"
    if not args:
        return usage
    action, rest = args[0], args[1:]
    if action == "status" and len(rest) == 1:
        return adapter.status(validate_ip(rest[0]))
    if action in ("allow", "deny", "list"):
        # Consulting is support work; changing the list is level 2.
        if denial := ctx.require(2):
            return denial
        if action == "list" and not rest:
            return adapter.list_allowed()
        if len(rest) == 1:
            return getattr(adapter, action)(validate_ip(rest[0]))
    return usage


def _ip(ctx: Context, args: list[str]) -> str:
    return _dynamic_list(ctx, args, ctx.services.ip_list, "ip")


def _isolated(ctx: Context, args: list[str]) -> str:
    return _dynamic_list(ctx, args, ctx.services.isolated_list, "isolated")


def _internet(ctx: Context, args: list[str]) -> str:
    if (
        len(args) != 3
        or args[0] not in INTERNET_CATEGORIES
        or args[2] not in ("on", "off")
    ):
        return (
            "Usage: internet <" + "|".join(INTERNET_CATEGORIES)
            + "> <username> on|off"
        )
    category, username, switch = args[0], validate_username(args[1]), args[2]
    return ctx.services.directory.set_group_membership(
        username, f"access-{category}", switch == "on"
    )


def _access(ctx: Context, args: list[str]) -> str:
    if len(args) != 3 or args[0] not in ACCESS_TOGGLES or args[2] not in ("on", "off"):
        return "Usage: access <" + "|".join(ACCESS_TOGGLES) + "> <username> on|off"
    toggle, username, switch = args[0], validate_username(args[1]), args[2]
    return ctx.services.directory.set_group_membership(
        username, f"access-{toggle}", switch == "on"
    )


def _group(ctx: Context, args: list[str]) -> str:
    if len(args) != 1 or args[0] not in LISTABLE_GROUPS:
        return "Usage: group <" + "|".join(LISTABLE_GROUPS) + ">"
    members = ctx.services.directory.group_members(args[0])
    if not members:
        return f"{args[0]} has no members"
    return f"{args[0]} members: " + ", ".join(members)


def _user(ctx: Context, args: list[str]) -> str:
    if len(args) != 1:
        return "Usage: user <username>"
    person = ctx.services.directory.search_user(validate_username(args[0]))
    if person is None:
        return "User not found"
    groups = ", ".join(person.groups) or "none"
    return "\n".join(
        [
            f"{person.display_name} ({person.username})",
            f"  active: {'yes' if person.active else 'no'}",
            f"  VPN access: {'yes' if person.has_vpn else 'no'}",
            f"  password expires: {person.password_expires}",
            f"  password last changed: {person.password_last_changed}",
            f"  groups: {groups}",
        ]
    )


def _enable(ctx: Context, args: list[str]) -> str:
    if len(args) != 1:
        return "Usage: enable <username>"
    return ctx.services.directory.enable_user(validate_username(args[0]))


def _disable(ctx: Context, args: list[str]) -> str:
    if len(args) != 1:
        return "Usage: disable <username>"
    return ctx.services.directory.disable_user(validate_username(args[0]))


def _reset_password(ctx: Context, args: list[str]) -> str:
    if len(args) != 1:
        return "Usage: reset-password <username>"
    username = validate_username(args[0])
    new_password = generate_password()
    result = ctx.services.directory.reset_password(username, new_password)
    if "Refusing" in result or "not found" in result:
        return result
    return f"{result}\nTemporary password: {new_password}"


def _updates(ctx: Context, args: list[str]) -> Optional[str]:
    updates = ctx.services.updates
    if args == ["report"]:
        ctx.services.tasks.enqueue(
            ctx.user_id, updates.weekly_report, label="updates report"
        )
        return None
    if args:
        return "Usage: updates [report]"

    def job() -> str:
        return updates.unapproved_updates() + "\n" + updates.computers_without_group()

    ctx.services.tasks.enqueue(ctx.user_id, job, label="updates")
    return None


def _search_software(ctx: Context, args: list[str]) -> Optional[str]:
    if len(args) < 2:
        return "Usage: search-software <host-or-network> <software>"
    software = validate_software_name(" ".join(args[1:]))
    try:
        network = ipaddress.ip_network(args[0], strict=False)
        is_network = network.num_addresses > 1
        target = validate_network(args[0]) if is_network else validate_host(args[0])
    except ValueError:
        is_network = False
        target = validate_host(args[0])
    if is_network and (denial := ctx.require(2)):
        return denial

    services = ctx.services
    user_id = ctx.user_id

    def job() -> str:
        summary = services.network.search_software(target, software, is_network)
        if not is_network:
            return summary
        # A network scan produces a big CSV: deliver it as a
        # password-protected archive at a short-lived link.
        csv_content = "host,software,found\n" + summary + "\n"
        delivery = services.reports.deliver_csv(
            "software-search", csv_content, user_id
        )
        return summary + "\n" + delivery

    ctx.services.tasks.enqueue(ctx.user_id, job, label="search-software")
    return None


def _vuln_check(ctx: Context, args: list[str]) -> str:
    if len(args) != 1:
        return "Usage: vuln-check <host>"
    return ctx.services.network.vuln_check(validate_host(args[0]))


def build_commands() -> dict[str, Command]:
    commands = [
        Command("help", None, "help", _help),
        Command("ping", None, "ping <host>", _ping),
        Command("genpwd", None, "genpwd", _genpwd, audit=False),
        Command("wifi", None, "wifi [list|report|listall]", _wifi),
        Command("ip", None, "ip allow|deny|status <ip> | ip list", _ip),
        Command(
            "isolated", None,
            "isolated allow|deny|status <ip> | isolated list", _isolated,
        ),
        Command("user", None, "user <username>", _user),
        Command("reset-password", None, "reset-password <username>", _reset_password),
        Command("disable", None, "disable <username>", _disable),
        Command(
            "search-software", None,
            "search-software <host-or-network> <software>", _search_software,
        ),
        Command("vuln-check", None, "vuln-check <host>", _vuln_check),
        Command(
            "internet", 2,
            "internet <basic|standard|privileged> <username> on|off", _internet,
        ),
        Command("group", 2, "group <access-...>", _group),
        Command("enable", 2, "enable <username>", _enable),
        Command("access", 1, "access <vpn|usb> <username> on|off", _access),
        Command("updates", 1, "updates [report]", _updates),
    ]
    return {cmd.name: cmd for cmd in commands}
