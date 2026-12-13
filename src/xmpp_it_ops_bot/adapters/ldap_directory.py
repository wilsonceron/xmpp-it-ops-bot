"""Generic LDAP directory adapter (optional dependency: ldap3).

All connection data and group names come from configuration. Group
membership is resolved by searching for the group entry under the
configured base DN; no internal directory layout is baked in.
"""

from __future__ import annotations

import logging
from typing import Optional

from ..config import DirectoryConfig
from ..permissions import Memberships
from .base import DirectoryUser

log = logging.getLogger(__name__)


class LdapDirectory:
    def __init__(self, config: DirectoryConfig) -> None:
        self._config = config

    def _connect(self):
        try:
            from ldap3 import ALL, Connection, Server, Tls
        except ImportError as exc:  # pragma: no cover - optional dep
            raise RuntimeError(
                "ldap3 is required for the LDAP adapter: pip install ldap3"
            ) from exc
        tls = Tls(validate=2 if self._config.verify_certs else 0)
        server = Server(self._config.url, get_info=ALL, tls=tls)
        return Connection(
            server,
            user=self._config.bind_dn,
            password=self._config.bind_password,
            auto_bind=True,
        )

    def _group_members(self, conn, group: str) -> frozenset[str]:
        conn.search(
            self._config.base_dn,
            f"(&(objectClass=group)(cn={group}))",
            attributes=["member"],
        )
        members: set[str] = set()
        for entry in conn.entries:
            for dn in entry.member.values:
                # Resolve each member DN to its mail/JID-like attribute.
                conn.search(dn, "(objectClass=*)", attributes=["mail"])
                for person in conn.entries:
                    if person.mail:
                        members.add(str(person.mail))
        return frozenset(members)

    def memberships(self) -> Memberships:
        conn = self._connect()
        try:
            return Memberships(
                users=self._group_members(conn, self._config.users_group),
                admins_level_1=self._group_members(
                    conn, self._config.admins_level_1_group
                ),
                admins_level_2=self._group_members(
                    conn, self._config.admins_level_2_group
                ),
            )
        finally:
            conn.unbind()

    def search_user(self, username: str) -> Optional[DirectoryUser]:
        conn = self._connect()
        try:
            conn.search(
                self._config.base_dn,
                f"(&(objectClass=person)(sAMAccountName={username}))",
                attributes=["displayName", "memberOf", "userAccountControl"],
            )
            if not conn.entries:
                return None
            entry = conn.entries[0]
            groups = tuple(
                dn.split(",")[0].removeprefix("CN=")
                for dn in entry.memberOf.values
            )
            # No sensitive personal attribute is read or shown; the
            # support card is active/VPN/password state and groups.
            disabled = bool(int(entry.userAccountControl.value or 0) & 0x2)
            return DirectoryUser(
                username, str(entry.displayName), groups,
                active=not disabled,
            )
        finally:
            conn.unbind()

    def set_group_membership(self, username: str, group: str, member: bool) -> str:
        raise NotImplementedError(
            "Write operations are deployment-specific; implement against "
            "your directory schema and review before enabling."
        )

    def group_members(self, group: str) -> tuple[str, ...]:
        raise NotImplementedError(
            "Group listing is deployment-specific; implement against "
            "your directory schema and review before enabling."
        )

    def enable_user(self, username: str) -> str:
        raise NotImplementedError(
            "Write operations are deployment-specific; implement against "
            "your directory schema and review before enabling."
        )

    def disable_user(self, username: str) -> str:
        raise NotImplementedError(
            "Offboarding writes are deployment-specific; implement "
            "against your directory schema and review before enabling."
        )

    def reset_password(self, username: str, new_password: str) -> str:
        raise NotImplementedError(
            "Password reset is deployment-specific; implement against "
            "your directory schema and review before enabling."
        )
