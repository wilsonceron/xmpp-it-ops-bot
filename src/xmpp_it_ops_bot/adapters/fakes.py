"""In-memory fakes with synthetic data, for tests and the offline demo."""

from __future__ import annotations

import csv
import logging
import os
import threading
from dataclasses import replace
from typing import Optional

from ..passwords import generate_password
from ..permissions import Memberships
from .base import DirectoryUser

log = logging.getLogger(__name__)

# Synthetic identities on the documentation domain. Nothing here maps to
# a real person, account or network.
DEMO_USERS = frozenset({"alice@example.org", "bob@example.org"})
DEMO_ADMINS_LEVEL_2 = frozenset({"carol@example.org"})
DEMO_ADMINS_LEVEL_1 = frozenset({"dave@example.org"})

ACCESS_GROUPS = (
    "access-basic",
    "access-standard",
    "access-privileged",
    "access-vpn",
    "access-usb",
)
# Administrator accounts the bot refuses to modify, as in production.
PROTECTED_USERNAMES = frozenset({"carol", "dave"})


class FakeDirectory:
    def __init__(self, memberships: Memberships | None = None) -> None:
        self._memberships = memberships or Memberships(
            users=DEMO_USERS,
            admins_level_1=DEMO_ADMINS_LEVEL_1,
            admins_level_2=DEMO_ADMINS_LEVEL_2,
        )
        self._people = {
            "alice": DirectoryUser(
                "alice", "Alice Example", ("bot-users", "access-basic"),
                password_expires="in 12 days",
                password_last_changed="2026-11-20",
            ),
            "bob": DirectoryUser(
                "bob", "Bob Example", ("bot-users", "access-standard", "access-vpn"),
                password_expires="in 40 days",
                password_last_changed="2026-10-02",
            ),
            "carol": DirectoryUser(
                "carol", "Carol Example", ("bot-users", "bot-admins-level-2")
            ),
            "dave": DirectoryUser(
                "dave", "Dave Example", ("bot-users", "bot-admins-level-1")
            ),
        }
        self.calls: list[tuple] = []

    def memberships(self) -> Memberships:
        return self._memberships

    def search_user(self, username: str) -> Optional[DirectoryUser]:
        self.calls.append(("search_user", username))
        return self._people.get(username)

    def _guard(self, username: str) -> Optional[str]:
        if username in PROTECTED_USERNAMES:
            return f"Refusing to modify administrator account {username}"
        if username not in self._people:
            return f"User not found: {username}"
        return None

    def set_group_membership(self, username: str, group: str, member: bool) -> str:
        self.calls.append(("set_group_membership", username, group, member))
        if problem := self._guard(username):
            return problem
        person = self._people[username]
        groups = set(person.groups)
        # Internet categories are exclusive: joining one leaves the others.
        if member and group in ACCESS_GROUPS[:3]:
            groups.difference_update(ACCESS_GROUPS[:3])
        if member:
            groups.add(group)
        else:
            groups.discard(group)
        self._people[username] = replace(person, groups=tuple(sorted(groups)))
        action = "added to" if member else "removed from"
        return f"{username} {action} {group} (demo)"

    def group_members(self, group: str) -> tuple[str, ...]:
        self.calls.append(("group_members", group))
        return tuple(
            name for name, person in sorted(self._people.items())
            if group in person.groups
        )

    def enable_user(self, username: str) -> str:
        self.calls.append(("enable_user", username))
        if problem := self._guard(username):
            return problem
        self._people[username] = replace(self._people[username], active=True)
        return f"{username} enabled (demo)"

    def disable_user(self, username: str) -> str:
        """Offboarding: leave every access group and disable the account."""
        self.calls.append(("disable_user", username))
        if problem := self._guard(username):
            return problem
        person = self._people[username]
        groups = tuple(g for g in person.groups if g not in ACCESS_GROUPS)
        self._people[username] = replace(person, groups=groups, active=False)
        return (
            f"{username} removed from all access groups and disabled (demo)"
        )

    def reset_password(self, username: str, new_password: str) -> str:
        # The password itself is never recorded, here or in the audit log.
        self.calls.append(("reset_password", username))
        if problem := self._guard(username):
            return problem
        return (
            f"Password reset for {username}; change required at next "
            "logon, account unlocked (demo)"
        )


class FakeUpdates:
    def unapproved_updates(self) -> str:
        return "3 updates awaiting approval (demo data)"

    def computers_without_group(self) -> str:
        return "2 computers without a target group (demo data)"

    def weekly_report(self) -> str:
        return (
            "Weekly update report (demo data):\n"
            + self.unapproved_updates()
            + "\n"
            + self.computers_without_group()
            + "\n1 obsolete computer flagged for support"
        )


class FakeDynamicList:
    """One firewall dynamic list, in memory."""

    def __init__(self, label: str = "IP list") -> None:
        self._label = label
        self._allowed: set[str] = set()
        self.calls: list[tuple] = []

    def allow(self, ip: str) -> str:
        self.calls.append(("allow", ip))
        self._allowed.add(ip)
        return f"{ip} allowed on the {self._label} (demo)"

    def deny(self, ip: str) -> str:
        self.calls.append(("deny", ip))
        self._allowed.discard(ip)
        return f"{ip} denied on the {self._label} (demo)"

    def list_allowed(self) -> str:
        if not self._allowed:
            return f"No addresses currently allowed on the {self._label} (demo)"
        return f"Allowed on the {self._label}: " + ", ".join(sorted(self._allowed))

    def status(self, ip: str) -> str:
        state = "allowed" if ip in self._allowed else "not allowed"
        return f"{ip} is {state} on the {self._label} (demo)"


# Backwards-compatible name from the first clean version.
FakeProxy = FakeDynamicList


class FakeNetwork:
    def ping(self, host: str) -> str:
        return f"{host} replied in 1 ms (demo)"

    def search_software(self, target: str, software: str, is_network: bool) -> str:
        scope = f"network {target}" if is_network else f"host {target}"
        return (
            f"{software} found on 2 hosts in {scope}; "
            "1 host without it (demo data)"
        )

    def vuln_check(self, host: str) -> str:
        return f"{host}: no known SMB vulnerability detected (demo data)"


class FakeReportDelivery:
    """Records deliveries; returns a synthetic short-lived link.

    The archive password is generated with the secure generator and
    shown to the requester in chat, exactly like production — but it
    is never written to the audit log.
    """

    def __init__(self, expiry_minutes: int = 15) -> None:
        self._expiry = expiry_minutes
        self.deliveries: list[dict] = []

    def deliver_csv(self, filename: str, content: str, recipient: str) -> str:
        password = generate_password()
        self.deliveries.append(
            {"filename": filename, "recipient": recipient, "bytes": len(content)}
        )
        return (
            f"Report ready: https://reports.example.org/{filename}.zip\n"
            f"Archive password: {password}\n"
            f"Link expires in {self._expiry} minutes (demo)"
        )


class NullEventLog:
    """Event log that only writes to the standard logger."""

    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []

    def log_event(self, user_id: str, event: dict) -> None:
        self.events.append((user_id, dict(event)))
        log.info("event user=%s %s", user_id, event)


class VoucherStore:
    """Wi-Fi voucher pool backed by a CSV of synthetic codes.

    Production issued expiring vouchers for a guest-heavy network and
    kept an audit mapping of who received which voucher. The real
    codes and mapping are never published; this store works on the
    synthetic example pool and records assignments in memory only.
    Voucher codes are returned to the requester, never audit-logged.
    """

    def __init__(self, csv_path: str) -> None:
        self._lock = threading.Lock()
        self._available: list[str] = []
        self._assigned: dict[str, str] = {}
        if os.path.exists(csv_path):
            with open(csv_path, newline="", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    code = (row.get("voucher") or "").strip()
                    if code:
                        self._available.append(code)

    def issue(self, user_id: str) -> str:
        with self._lock:
            if user_id in self._assigned:
                return f"You already have a voucher: {self._assigned[user_id]}"
            if not self._available:
                return "No vouchers available"
            code = self._available.pop(0)
            self._assigned[user_id] = code
            return f"Your Wi-Fi voucher: {code}"

    def own(self, user_id: str) -> str:
        with self._lock:
            code = self._assigned.get(user_id)
            if code is None:
                return "You have no voucher yet; send 'wifi' to get one"
            return f"Your Wi-Fi voucher: {code}"

    def report(self) -> str:
        with self._lock:
            return (
                f"{len(self._available)} vouchers available, "
                f"{len(self._assigned)} assigned"
            )

    def list_all(self) -> str:
        with self._lock:
            if not self._assigned:
                return "No vouchers assigned"
            lines = [
                f"{user}: assigned" for user in sorted(self._assigned)
            ]
            return "Assigned vouchers:\n" + "\n".join(lines)
