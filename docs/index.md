# XMPP IT Ops Bot

A chat-ops bot that ran internal IT operations from a chat window:
internet access categories, VPN and USB grants, firewall IP lists,
patch reporting, software spot checks, Wi-Fi vouchers and account
lifecycle — every command authorized by role and audit-logged, so
nobody had to touch the directory directly.

Originally built for internal IT operations and run in production
from 2023 to 2025. This public version is a cleaned, genericized
rewrite with every environment-specific detail removed.

- [How it worked](story.md) — the problem, the directory-groups
  design, dynamic lists, governance and daily operations.
- [Architecture](architecture.md) — control plane, core, adapters,
  and what changed from the internal version.
- [Commands](commands.md) — the command set and who may run each one.
- [Security model](security-model.md) — authorization, audit,
  validation, secrets, TLS.
- [Usage](usage.md) — offline demo, tests, live configuration.
