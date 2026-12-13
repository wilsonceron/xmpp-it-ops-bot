# XMPP IT Ops Bot

![Chat window](docs/assets/chat-window.png)

A chat-ops bot that ran internal IT operations from a chat window:
internet access categories, VPN and USB grants, firewall IP lists,
patch reporting, software spot checks, Wi-Fi vouchers and account
lifecycle — every command authorized by role and audit-logged.

Originally built for internal IT operations and run in production from
2023 to 2025. This public version is a cleaned, genericized rewrite:
every environment-specific detail — hosts, accounts, directory
structure, operational scripts — was removed, and connections are
configured only through environment variables. Integrations sit behind
adapters, and the offline demo and tests run on synthetic fakes.

## The problem it solved

Every permission change used to mean someone from the network team
logging into the firewall or the directory by hand: a user who needed
social media for their job, a machine that had to be cut off during an
incident, a new hire who needed VPN, a leaver who still had it.

The design that replaced that:

- **The directory is the control plane.** A Palo Alto firewall read
  Active Directory groups to apply internet access categories per
  user: the basic category reached only basic sites, and depending on
  the role a user also got video streaming, social networks or
  downloads — leadership reached everything, the communications team
  got social networks because that was their job. An OpenVPN gateway
  on pfSense read a directory group to decide who could connect.
  USB was blocked by policy (GPO) except for users in the right
  group. So the bot never configured the firewall, the VPN or the
  policy directly: it moved users in and out of directory groups, and
  each system picked the change up minutes later.
- **IP lists are firewall dynamic lists.** Addresses that could go
  straight to the internet, addresses cut off during an incident, and
  addresses allowed into an isolated network that only a select group
  could reach — each list lived in a text file served over HTTP, the
  firewall polled it as an external dynamic list, and the web server
  only accepted requests from the firewall and the security team.
  `ip deny` was incident containment from chat: problem machine,
  one command, address isolated. `ip status` answered "is this
  address blocked?" without opening anything.
- **Nobody touched the directory directly.** That was the governance
  point. Support, network team and security all worked through the
  bot, with intentional privilege escalation — support consults and
  diagnoses, level-2 administrators change lists and categories,
  level-1 administrators grant VPN and USB and own patch reporting —
  and every command, and who ran it, was audit-logged to
  Elasticsearch. The one deliberate exception: generated passwords
  were never logged, not even the request.

Around that core sat the daily operations: a weekly WSUS report that
called the operator when updates awaited approval, when a new
computer appeared without a target group, and when an obsolete
machine showed up on the network; software searches run directly
against workstations (PsExec + PowerShell reading the uninstall
registry keys) to hunt pirated or outdated software and count
licences; expiring Wi-Fi vouchers with an audit trail for a
guest-heavy network, where directory accounts fit staff but vouchers
fit visitors; a user lookup that let first-level support answer "I
can't reach the VPN" or "YouTube won't open" by checking account
state, VPN membership and password expiry on the spot; offboarding in
one command, removing every access group and disabling the account so
a leaver kept nothing; large scan reports delivered as
password-protected archives at short-lived links; and small utilities
— ping without a terminal, strong password generation, a
known-vulnerability spot check — for whoever was holding the machine.

An earlier era ran access control through Squid proxies in high
availability (Heartbeat) over SSH; it was retired when the firewall
took over, and is documented here only as history.

## Commands and roles

Three roles, checked before every command and subcommand. Consulting
is support work; changing is administrator work.

| Command | Who | What |
|---|---|---|
| `help` | support | Help adapted to your role |
| `ping <host>` | support | Reachability, no terminal needed |
| `genpwd` | support | Strong password (never audit-logged) |
| `wifi` / `wifi list` | support | Get / see your expiring Wi-Fi voucher |
| `ip status <ip>` | support | Is this address allowed? |
| `isolated status <ip>` | support | Isolated-network list status |
| `user <username>` | support | Active, VPN, password expiry, groups |
| `reset-password <username>` | support | Temporary password, change at logon |
| `disable <username>` | support | Offboarding: leave all access groups, disable |
| `search-software <host> <software>` | support | One machine, direct query |
| `vuln-check <host>` | support | Known-vulnerability spot check |
| `ip allow\|deny <ip>` / `ip list` | level 2 | Firewall dynamic list |
| `isolated allow\|deny <ip>` / `isolated list` | level 2 | Isolated-network list |
| `internet <basic\|standard\|privileged> <username> on\|off` | level 2 | Internet access category |
| `group <access-...>` | level 2 | List an access group's members |
| `enable <username>` | level 2 | Re-enable an account |
| `search-software <network> <software>` | level 2 | Whole network; report as protected archive, 15-minute link |
| `access <vpn\|usb> <username> on\|off` | level 1 | VPN / USB grants |
| `wifi report` / `wifi listall` | level 1 | Voucher pool and assignments |
| `updates` / `updates report` | level 1 | Patch state / weekly report on demand |

Level 1 is the strictest tier and can run everything; level-2
commands accept either administrator level; a directory failure
denies access instead of granting it; administrator accounts are
protected from modification. Slow commands run on a background queue:
the user is told the request was received and gets the result when it
finishes, and asynchronous failures are audit-logged too.

## Architecture

![Architecture](docs/assets/architecture.png)

```text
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
directory groups --> firewall categories / VPN gateway / USB policy
dynamic lists -----> firewall external dynamic lists
```

The Openfire server was the institution-wide chat service: every user had an account, talked to each other and exchanged files. Only members of the IT group could talk to the bot.

- **Transport-independent core.** The dispatcher takes `(user_id, text)`
  and returns a reply, so commands, authorization and the task queue
  are fully testable offline.
- **Adapters for every external system.** Production plugs in LDAP,
  operator-supplied dynamic-list scripts and Elasticsearch; tests and
  the demo use in-memory fakes with synthetic data.
- **Validation before action.** IPs, networks, hostnames and usernames
  are strictly validated before reaching any script or directory, and
  subprocesses run with argument lists, never a shell.
- **Secure defaults.** Secrets only from the environment, TLS
  certificate verification on, passwords generated with `secrets`,
  structured logging instead of prints, specific exceptions.

The internal version ran on a third-party XMPP framework from
2007–2012 (GPLv3). It was replaced by a thin adapter over
[slixmpp](https://codeberg.org/poezio/slixmpp), a maintained library,
which also makes the MIT license below possible.

## Quick start (offline demo)

No server, no credentials, synthetic data only:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
python -m xmpp_it_ops_bot demo
```

The demo scripts a conversation across the three roles: support
diagnosing a user and being denied a list change, a level-2 admin
denying an address and opening the isolated network, a level-1 admin
granting VPN and pulling the weekly patch report, and an unauthorized
user being turned away. A captured transcript is in
`examples/demo_transcript.md`.

## Tests

```bash
python -m unittest discover -s tests -v
```

34 offline tests: authorization tiers and subcommand escalation,
command parsing, input validation including injection attempts,
password shape, voucher cycle, offboarding, protected administrator
accounts, report delivery, the weekly-report scheduler, and the rule
that generated passwords and voucher codes never reach the audit log.

## Running against a real server

```bash
pip install -e ".[live]"
cp .env.example .env   # fill in your own environment; never commit it
set -a; source .env; set +a
python -m xmpp_it_ops_bot run
```

Live mode also starts the scheduled weekly update report when
recipients are configured.

## Honest limits and differences from the internal version

This is a genericized rewrite, not a sanitized copy, and the
differences are declared rather than hidden:

- **Enforcement follows the intended design.** In the internal
  version a few commands shown only to level-2 administrators in the
  menu actually ran for any authorized IT user. Here, consulting is
  support work and changing lists, categories and accounts requires
  the level the menu always promised.
- **Categories collapsed.** Six internet categories became three
  (basic / standard / privileged) and two VPNs became one; category
  exclusivity and administrator-account protection were kept.
- **Security fixes.** Passwords and report-archive passwords now use
  a cryptographic generator; the user card no longer shows or logs a
  sensitive personal ID; voucher codes and generated passwords stay
  out of the audit log; TLS verification is on; no credential is
  embedded anywhere — configuration is environment-only.
- **Adapters, not integrations.** The slixmpp transport and the LDAP
  read path are written against their libraries' APIs but have not
  been exercised against a live server in this repository's tests.
  Directory writes (group changes, enable/disable, password reset),
  the update-server queries, workstation software search, the
  vulnerability check and protected-archive delivery are interfaces
  with synthetic fakes: the real implementations are
  deployment-specific, execute privileged actions, and are left for
  the operator to implement and review. In live mode those commands
  answer with demo data until replaced.
- **Not republished.** The Squid-era proxy scripts, the content-filter
  toggle, the third-party vulnerability scanner script, the voucher
  CLI and the startup script are documented as history or interfaces,
  not shipped. Software search is a spot check by design: a proper
  inventory system (GLPI, OCS or similar) is the better tool for
  routine inventory.

## Documentation

Site: https://wilsonceron.github.io/xmpp-it-ops-bot/ — how it worked,
architecture, command reference, security model and usage, generated
with MkDocs Material from `docs/`.

## License

MIT. See `LICENSE`.
