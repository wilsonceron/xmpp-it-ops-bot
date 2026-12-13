# Usage

## Offline demo

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
python -m xmpp_it_ops_bot demo
```

Scripts a conversation against synthetic fakes across the three
roles: support diagnosing a user and being denied a list change, a
level-2 admin denying an address and opening the isolated network, a
level-1 admin granting VPN and pulling the weekly patch report, and
an unauthorized user being turned away. No server or credentials
involved. A captured transcript is in `examples/demo_transcript.md`.

## Tests

```bash
python -m unittest discover -s tests -v
```

34 offline tests: authorization tiers and subcommand escalation,
offboarding, protected administrator accounts, voucher cycle, report
delivery, the weekly-report scheduler, validation including
injection attempts, and the rule that generated passwords and voucher
codes never reach the audit log.

## Live mode

```bash
pip install -e ".[live]"
cp .env.example .env   # your own values; never commit the filled copy
set -a; source .env; set +a
python -m xmpp_it_ops_bot run
```

Configuration is environment-only; see `.env.example` for every
variable, all with synthetic values. There is no config file.

Live mode starts the scheduled weekly update report when
`UPDATES_REPORT_RECIPIENTS` is set, using `UPDATES_WEEKLY_DAY` and
`UPDATES_WEEKLY_TIME`.

Before production use, read the README's honest-limits section: the
slixmpp transport and LDAP read path have not been exercised against
a live server in this repository's tests, and directory writes,
patch-server queries, workstation software search, the vulnerability
check and protected-archive delivery ship as interfaces with
synthetic fakes. Implement and review those adapters against your
own directory, firewall lists and patch server before enabling them —
they execute privileged actions.
