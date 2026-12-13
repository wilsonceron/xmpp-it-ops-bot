"""Password generation with a cryptographically secure generator.

The original used the ``random`` module; this version uses ``secrets``
while keeping the same shape: at least one lowercase, uppercase, digit
and punctuation character, 14 characters by default.
"""

from __future__ import annotations

import secrets
import string

_PUNCTUATION = "!@#$%&*+-_=?"


def generate_password(length: int = 14) -> str:
    if length < 8:
        raise ValueError("Password length must be at least 8")
    alphabet = string.ascii_letters + string.digits + _PUNCTUATION
    chars = [
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.digits),
        secrets.choice(_PUNCTUATION),
    ]
    chars += [secrets.choice(alphabet) for _ in range(length - len(chars))]
    # Fisher-Yates with the secure generator.
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars)
