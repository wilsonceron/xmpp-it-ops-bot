# Architecture

![Architecture](assets/architecture.png)

```text
chat users (support / network team / security)
    |
XMPP server (Openfire in the original deployment, Pidgin as the chat client)
    |
slixmpp transport (adapters/xmpp_client.py)
    |
dispatcher (bot.py) -- authorization (permissions.py)
    |                     |
commands (commands.py)    +-- directory group membership
    |
adapters: directory (LDAP) - dynamic lists (helper scripts)
          updates (WSUS) - network queries - report delivery
          vouchers - audit log (Elasticsearch)
    |
directory groups --> firewall internet categories
                 --> VPN gateway (OpenVPN on pfSense)
                 --> USB policy (GPO)
dynamic lists -----> firewall external dynamic lists
                     (text file over HTTP, firewall + security only)
```

## The control plane

The bot does not configure enforcement points. It edits the two
things they already read:

- **Directory groups.** The firewall applies internet categories by
  group, the VPN gateway admits by group, the USB policy exempts by
  group. `internet`, `access`, `disable` and `enable` are group
  operations; each enforcement point picks changes up on its own
  cycle, minutes later.
- **Dynamic IP lists.** Each list is a text file served over HTTP and
  polled by the firewall as an external dynamic list. The web server
  only accepts the firewall and the security team. `ip` and
  `isolated` edit and read those lists through helper scripts.

## Core

The dispatcher is transport-independent: it receives `(user_id, text)`,
parses the command, checks authorization against directory group
membership, validates arguments, runs the handler and audit-logs the
attempt with who ran it. Slow work (patch reports, software search,
password generation) goes through a background task queue; the user
is acknowledged immediately and receives the result when it finishes,
and asynchronous success and failure are audit-logged — except
password generation, which is never logged at all.

A small scheduler (`reports.py`) runs the weekly patch report in live
mode: updates awaiting approval, computers without a target group and
obsolete machines, sent to configured recipients so the operator
waits for the bot instead of opening the console daily.

## Adapters

Every external system sits behind a small protocol in
`adapters/base.py`:

- **Directory** — memberships, user lookup, group changes and
  listings, enable/disable, password reset. A generic LDAP read path
  is included; writes are deployment-specific extensions to implement
  and review, because they execute privileged actions.
- **Dynamic lists** — operator-supplied helper scripts with validated
  arguments and no shell, one instance per list. The original scripts
  encoded internal network layout and are not published.
- **Updates** — patch reporting interface (WSUS in production), with
  a synthetic fake.
- **Network** — ping, direct workstation software search (PsExec +
  PowerShell in production) and the vulnerability spot check, with
  synthetic fakes. The third-party scanner script from the internal
  version is not republished.
- **Report delivery** — password-protected archive at a short-lived
  link, password told in chat; the shipped fake records deliveries
  with synthetic values.
- **Vouchers** — expiring Wi-Fi voucher pool; only synthetic demo
  codes ship, assignments in memory.
- **Audit log** — Elasticsearch with certificate verification on by
  default, or plain structured logging. Generated passwords and
  voucher codes are never event content.

## What changed from the internal version

- Third-party XMPP framework (2007–2012, GPLv3) replaced by a thin
  slixmpp adapter, preserving commands and authorization semantics.
- Enforcement aligned to the intended menu: consulting stays support
  work, changing lists/categories/accounts requires the promised
  administrator level, VPN/USB/patch reporting stay level 1.
- Six internet categories collapsed to three, two VPNs to one;
  category exclusivity and administrator-account protection kept.
- Configuration moved from a JSON file (with embedded secrets in some
  executors) to environment variables only, with a synthetic example.
  There is no config file.
- Institutional names genericized: neutral categories, the segmented
  network became the "isolated network", internal addresses and paths
  removed everywhere.
- Security fixes: cryptographic password generation, sensitive
  personal ID removed from the user card and the audit log, voucher
  codes out of the log, TLS verification on, no embedded credentials.
- `print` replaced by structured logging, bare `except:` by specific
  handling, offline tests added across authorization, commands,
  validation, scheduler and audit rules.
- Squid-era proxy scripts, the content-filter toggle, the voucher CLI
  and the startup script are history/interfaces, not shipped code.
