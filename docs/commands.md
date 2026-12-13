# Commands

Three roles, checked before every command and subcommand. Consulting
is support work; changing is administrator work; VPN, USB and patch
reporting belong to the strictest tier.

- **support** — any authorized IT account
- **level 2** — level-1 or level-2 administrator (network team)
- **level 1** — level-1 administrator only (security)

| Command | Tier | Description |
|---|---|---|
| `help` | support | Help adapted to your role |
| `ping <host>` | support | Reachability, no terminal needed |
| `genpwd` | support | Strong password; request and result never audit-logged |
| `wifi` / `wifi list` | support | Get / see your expiring Wi-Fi voucher |
| `ip status <ip>` | support | Is this address allowed on the firewall list? |
| `isolated status <ip>` | support | Isolated-network list status |
| `user <username>` | support | Active, VPN membership, password expiry and last change, groups |
| `reset-password <username>` | support | Temporary password, change required at logon, account unlocked |
| `disable <username>` | support | Offboarding: leave every access group, disable the account |
| `search-software <host> <software>` | support | One machine, queried directly |
| `vuln-check <host>` | support | Known-vulnerability spot check |
| `ip allow <ip>` / `ip deny <ip>` / `ip list` | level 2 | Firewall dynamic list; `deny` is incident containment |
| `isolated allow <ip>` / `isolated deny <ip>` / `isolated list` | level 2 | Isolated-network dynamic list |
| `internet <basic\|standard\|privileged> <username> on\|off` | level 2 | Internet access category; categories are exclusive |
| `group <access-...>` | level 2 | Members of an access group (allowlisted groups only) |
| `enable <username>` | level 2 | Re-enable an account |
| `search-software <network> <software>` | level 2 | Whole network; big CSV delivered as a password-protected archive, 15-minute link |
| `access <vpn\|usb> <username> on\|off` | level 1 | VPN / USB grants, via directory groups |
| `wifi report` / `wifi listall` | level 1 | Voucher pool status / who holds a voucher (codes never listed) |
| `updates` | level 1 | Unapproved updates and computers without a target group |
| `updates report` | level 1 | The weekly patch report, on demand |

Notes:

- Slow commands (`genpwd`, `updates`, `search-software`) run on a
  background queue; the requester is acknowledged immediately and
  receives the result when it finishes. Asynchronous failures are
  audit-logged.
- Unknown commands require an authorized user, are audit-logged, and
  get a pointer to `help`.
- Invalid arguments are rejected with a specific message before any
  adapter is called.
- Administrator accounts are protected: the bot refuses to reset,
  disable or re-categorize them.
- Enforcement follows the intended menu. In the internal version a
  few level-2 menu items actually ran for any authorized IT user;
  that divergence is fixed here and declared in the README.
