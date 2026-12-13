# How it worked

The Openfire server was the institution-wide chat service: every user had an account, talked to each other and exchanged files. Only members of the IT group could talk to the bot.

The chat service mattered beyond the bot: in an organization of more than a thousand people, internal messaging kept working even when the internet link went down, and file transfer over the internal server moved multi-gigabyte images in under a minute. The transport was replaceable — the same bot design would sit on Slack or Telegram today — but the internal, always-available channel was part of why chat-ops worked there.

This bot was originally built for internal IT operations and run in
production from 2023 to 2025. This page tells how it worked, in
generic terms: no institution, no addresses, no real group names.

## The problem

Every permission change meant someone from the network team logging
into the firewall or the directory by hand. A user needed a site
category opened for their job. A machine misbehaved during an
incident and had to be cut off. A new hire needed VPN. Someone left
and still had it. Each change was small, manual and easy to forget to
undo.

## The design: directory groups as the control plane

The insight was that the enforcement points already read the
directory:

- The **firewall** (Palo Alto) read Active Directory groups and
  applied internet access categories per user. The basic category
  reached only basic sites; depending on the role, a user also got
  video streaming, social networks or downloads. Leadership reached
  everything; the communications team got social networks because
  that was their job. Blocking followed need, not whim.
- The **VPN gateway** (OpenVPN on pfSense) read a directory group to
  decide who could connect.
- **USB** was blocked by policy (GPO) for everyone except users in
  the right group; only the security team could release it.

So the bot never configured the firewall, the VPN or the policy. It
moved users in and out of directory groups with chat commands, and
each system picked the change up minutes later. Granting VPN, opening
a site category and releasing USB were all the same operation wearing
different names.

## IP lists as firewall dynamic lists

Addresses were the other half. Some addresses could go straight to
the internet, some had to be cut off during an incident, and an
isolated network could only be reached from addresses on its list —
a select group of machines. Each list lived in a text file served
over HTTP; the firewall polled it as an external dynamic list, and
the web server only accepted requests from the firewall and the
security team.

From chat that became `ip allow`, `ip deny`, `ip status`, `ip list`
and the same four for the isolated network. `ip deny` was incident
containment at fingertip speed: problem machine, one command,
address isolated from everything.

## Nobody touched the directory directly

That was the governance point, and the real differentiator. Support,
the network team and security all worked through the bot, with
intentional privilege escalation:

- **Authorized IT users (support)** consult and diagnose: user
  lookup, IP status, ping, password reset, offboarding, single-host
  software search, vulnerability check, own Wi-Fi voucher, password
  generation.
- **Level-2 administrators (network team)** change things: dynamic
  lists, internet categories, group listings, re-enabling accounts,
  network-wide software search.
- **Level-1 administrators (security)** hold the strictest grants:
  VPN, USB, the full voucher list and patch reporting.

Every command, and who ran it, was audit-logged to Elasticsearch —
including denied and unknown attempts. The one deliberate exception
was password generation: neither the request nor the generated
password was ever saved. Administrator accounts were protected from
modification through the bot.

## The daily operations around the core

- **Patch reporting that called you.** A weekly WSUS report arrived
  instead of the operator opening the console every day: updates
  awaiting approval, new computers that had appeared without a
  target group (workstations and servers had separate groups, each
  approved separately), and obsolete machines flagged for support —
  an old operating system plugged into the network was spotted and
  reported, not discovered by accident.
- **Software spot checks.** To hunt pirated or outdated software and
  count licences, the bot queried workstations directly: discovery of
  live hosts, then PsExec running PowerShell that read the uninstall
  registry keys, 64- and 32-bit, returning name and version. One
  machine was a support command; a whole network was level 2 and
  produced a big CSV, delivered as a password-protected archive at a
  short-lived link, password told in chat, 15 minutes to download.
  Honest caveat, then and now: a proper inventory system (GLPI, OCS
  or similar) is the better tool for routine inventory. Direct
  querying was for specific questions.
- **Wi-Fi vouchers.** Directory accounts fit staff; a dynamic,
  guest-heavy network fits expiring vouchers. Anyone authorized
  asked the bot for a voucher, used it on all their devices until it
  expired, then asked again — with an audit trail of who received
  which voucher.
- **Support diagnosis.** "I can't reach the VPN." "YouTube won't
  open." First-level support searched the user by name and saw
  account state, VPN membership, password expiry and groups, and
  could tell on the spot whether the request had been approved,
  whether the category allowed the site, or whether the password was
  the problem — without escalating.
- **Offboarding in one command.** Resignation or retirement:
  `disable` removed the user from every access group, VPN included,
  disabled the account and moved it to the disabled-users container.
  Fast, complete, and nothing forgotten.
- **Utilities.** Ping from chat instead of a terminal, strong
  password generation for any network user, and a
  known-vulnerability spot check that support ran on every machine
  they touched while that SMB vulnerability was in fashion.

## The earlier era

Before the firewall read directory groups, access control ran
through Squid proxies — two of them, in high availability with
Heartbeat — changed over SSH by helper scripts, including a script
that could toggle web content filtering entirely. That era is
obsolete and documented only as history: the migration to
directory-driven firewall policy is what made the bot's design
possible.

## What this public version changes

Declared, not hidden — see the README's honest-limits section.
Enforcement follows the intended menu (a few internal commands ran
for a lower tier than the menu promised); six internet categories
collapsed to three and two VPNs to one; passwords use a
cryptographic generator; the user card no longer exposes a sensitive
personal ID in chat or audit log; voucher codes stay out of the log;
TLS verification is on; configuration is environment-only; and the
privileged integrations ship as interfaces with synthetic fakes for
the operator to implement and review.
