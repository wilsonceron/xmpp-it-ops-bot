"""Two-level administrator authorization, preserved from the original bot.

Semantics (unchanged from the 2023-2025 internal version):

- ``required_level=None``: any authorized user.
- ``required_level=2``: level-1 or level-2 administrator.
- ``required_level=1``: level-1 administrator only (the strictest tier).

Membership comes from a directory adapter (LDAP group lookup in
production, an in-memory fake in tests and demo mode). Authorization is
checked in the dispatcher before any command body runs, and a directory
failure denies access instead of granting it.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional, Protocol

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Memberships:
    users: frozenset[str] = frozenset()
    admins_level_1: frozenset[str] = frozenset()
    admins_level_2: frozenset[str] = frozenset()

    def is_authorized(self, user_id: str) -> bool:
        return (
            user_id in self.users
            or user_id in self.admins_level_1
            or user_id in self.admins_level_2
        )


class MembershipProvider(Protocol):
    def memberships(self) -> Memberships: ...


@dataclass(frozen=True)
class AuthResult:
    allowed: bool
    user_id: str
    error: Optional[str] = None


def check_permission(
    provider: MembershipProvider,
    user_id: str,
    required_level: Optional[int] = None,
) -> AuthResult:
    try:
        groups = provider.memberships()
    except Exception:  # directory down -> deny, never grant
        log.exception("Membership lookup failed; denying %s", user_id)
        return AuthResult(False, user_id, "Authorization service unavailable")
    if not groups.is_authorized(user_id):
        return AuthResult(False, user_id, "User not authorized")
    if required_level == 1 and user_id not in groups.admins_level_1:
        return AuthResult(False, user_id, "Requires level-1 administrator")
    if required_level == 2 and not (
        user_id in groups.admins_level_1 or user_id in groups.admins_level_2
    ):
        return AuthResult(False, user_id, "Requires administrator privileges")
    return AuthResult(True, user_id)


def role_of(provider: MembershipProvider, user_id: str) -> str:
    """Human-readable role, used to adapt the help text per user."""
    try:
        groups = provider.memberships()
    except Exception:
        log.exception("Membership lookup failed for role of %s", user_id)
        return "unauthorized"
    if user_id in groups.admins_level_1:
        return "admin-level-1"
    if user_id in groups.admins_level_2:
        return "admin-level-2"
    if user_id in groups.users:
        return "user"
    return "unauthorized"
