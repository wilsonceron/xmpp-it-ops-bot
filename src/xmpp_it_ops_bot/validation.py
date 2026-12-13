"""Strict input validation before anything reaches a script or directory."""

from __future__ import annotations

import ipaddress
import re

_USERNAME = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_HOSTNAME = re.compile(
    r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)"
    r"(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*$"
)
_SOFTWARE = re.compile(r"^[A-Za-z0-9 .+_-]{1,80}$")


class ValidationError(ValueError):
    pass


def validate_ip(value: str) -> str:
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError as exc:
        raise ValidationError(f"Invalid IP address: {value!r}") from exc


def validate_network(value: str) -> str:
    try:
        return str(ipaddress.ip_network(value.strip(), strict=False))
    except ValueError as exc:
        raise ValidationError(f"Invalid network: {value!r}") from exc


def validate_username(value: str) -> str:
    value = value.strip()
    if not _USERNAME.match(value):
        raise ValidationError(f"Invalid username: {value!r}")
    return value


def validate_host(value: str) -> str:
    value = value.strip()
    try:
        return validate_ip(value)
    except ValidationError:
        pass
    if not _HOSTNAME.match(value):
        raise ValidationError(f"Invalid host: {value!r}")
    return value


def validate_software_name(value: str) -> str:
    value = value.strip()
    if not _SOFTWARE.match(value):
        raise ValidationError(f"Invalid software name: {value!r}")
    return value
