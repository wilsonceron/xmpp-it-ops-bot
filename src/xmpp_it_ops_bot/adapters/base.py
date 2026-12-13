"""Adapter interfaces for every external system the bot touches.

The production bot this is based on automated a directory (Active
Directory), a firewall reading directory groups and dynamic IP lists, a
VPN gateway and USB policy reading directory groups, a patch server
(WSUS), workstations queried remotely, Wi-Fi vouchers and an
Elasticsearch audit index. Here each integration sits behind a small
protocol: a real deployment plugs in its own implementation configured
by environment variables, while tests and the offline demo use the
fakes in ``fakes.py``. No internal host, account, group name or network
layout exists in this codebase.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol


@dataclass(frozen=True)
class DirectoryUser:
    """What a support lookup may show.

    Deliberately no national ID or other sensitive attribute: the
    original user card exposed one in chat and in the audit log, and
    this version removes it from both.
    """

    username: str
    display_name: str
    groups: tuple[str, ...] = ()
    active: bool = True
    password_expires: str = "unknown"
    password_last_changed: str = "unknown"

    @property
    def has_vpn(self) -> bool:
        return "access-vpn" in self.groups


class DirectoryAdapter(Protocol):
    """User/group directory (LDAP / Active Directory in production).

    Group membership is the control plane: the firewall, the VPN
    gateway and the USB policy all read directory groups, so adding or
    removing a user here is what changes their access minutes later.
    """

    def memberships(self): ...  # -> permissions.Memberships
    def search_user(self, username: str) -> Optional[DirectoryUser]: ...
    def set_group_membership(
        self, username: str, group: str, member: bool
    ) -> str: ...
    def group_members(self, group: str) -> tuple[str, ...]: ...
    def enable_user(self, username: str) -> str: ...
    def disable_user(self, username: str) -> str:
        """Offboarding in one step: leave every access group, disable
        the account and move it to the disabled-users container."""
        ...

    def reset_password(self, username: str, new_password: str) -> str: ...


class UpdatesAdapter(Protocol):
    """Patch/update server reporting (WSUS in the original deployment)."""

    def unapproved_updates(self) -> str: ...
    def computers_without_group(self) -> str: ...
    def weekly_report(self) -> str: ...


class DynamicListAdapter(Protocol):
    """A firewall dynamic list of IPs.

    In production the list lived in a text file served over HTTP; the
    firewall polled it as an external dynamic list, and the web server
    only accepted requests from the firewall and the security team.
    ``allow``/``deny`` edit that list; ``status``/``list_allowed`` read
    it. The same shape serves the general IP list and the isolated
    network list.
    """

    def allow(self, ip: str) -> str: ...
    def deny(self, ip: str) -> str: ...
    def list_allowed(self) -> str: ...
    def status(self, ip: str) -> str: ...


# Backwards-compatible name from the first clean version.
ProxyAdapter = DynamicListAdapter


class NetworkAdapter(Protocol):
    def ping(self, host: str) -> str: ...
    def search_software(self, target: str, software: str, is_network: bool) -> str:
        """Find where software is installed, host by host.

        Production queried each workstation directly (PsExec running
        PowerShell that read the uninstall registry keys), because the
        point was ad-hoc questions — pirated or outdated software,
        licence counts. A proper inventory system is the better tool
        for routine inventory; this is the spot check.
        """
        ...

    def vuln_check(self, host: str) -> str:
        """Known-vulnerability spot check for one machine.

        The original shipped a third-party scanner script for the SMB
        vulnerability of the day; that script is not republished. This
        interface is where an operator plugs in a maintained check.
        """
        ...


class ReportDeliveryAdapter(Protocol):
    """Deliver a large report as a password-protected archive.

    Production behaviour: a network scan produced a big CSV, delivered
    as a password-protected ZIP at a short-lived link, the password
    told to the requester in chat, 15 minutes to download. The
    interface keeps that contract; the shipped fake only records the
    delivery with synthetic values.
    """

    def deliver_csv(self, filename: str, content: str, recipient: str) -> str: ...


class EventLog(Protocol):
    """Audit event logging (Elasticsearch in production).

    Every command and who ran it. Generated passwords and voucher
    codes are never part of an event.
    """

    def log_event(self, user_id: str, event: dict) -> None: ...
