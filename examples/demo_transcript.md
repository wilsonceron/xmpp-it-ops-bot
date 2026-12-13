# Demo transcript (synthetic data)

```text
alice@example.org -> bot: help
bot -> alice@example.org: Support commands:
  help - this message
  ping <host> - check reachability, no terminal needed
  genpwd - generate a strong password
  wifi - get a Wi-Fi voucher; wifi list - your voucher
  ip status <ip> - is this address allowed?
  isolated status <ip> - isolated-network list status
  user <username> - directory lookup for support diagnosis
  reset-password <username> - reset with a temporary password
  disable <username> - offboarding: remove all access, disable
  search-software <host> <software> - one machine
  vuln-check <host> - known-vulnerability spot check
alice@example.org -> bot: ping host.example.org
bot -> alice@example.org: host.example.org replied in 1 ms (demo)
alice@example.org -> bot: user bob
bot -> alice@example.org: Bob Example (bob)
  active: yes
  VPN access: yes
  password expires: in 40 days
  password last changed: 2026-10-02
  groups: bot-users, access-standard, access-vpn
alice@example.org -> bot: ip status 192.0.2.10
bot -> alice@example.org: 192.0.2.10 is not allowed on the IP list (demo)
alice@example.org -> bot: ip deny 192.0.2.10
bot -> alice@example.org: Requires administrator privileges
alice@example.org -> bot: wifi
bot -> alice@example.org: Your Wi-Fi voucher: DEMO-VOUCHER-0001
carol@example.org -> bot: ip deny 192.0.2.10
bot -> carol@example.org: 192.0.2.10 denied on the IP list (demo)
carol@example.org -> bot: isolated allow 192.0.2.20
bot -> carol@example.org: 192.0.2.20 allowed on the isolated-network list (demo)
carol@example.org -> bot: internet standard bob on
bot -> carol@example.org: bob added to access-standard (demo)
carol@example.org -> bot: access vpn alice on
bot -> carol@example.org: Requires level-1 administrator
dave@example.org -> bot: access vpn alice on
bot -> dave@example.org: alice added to access-vpn (demo)
dave@example.org -> bot: updates report
bot -> dave@example.org: Your request was received and is being processed...
mallory@example.org -> bot: help
bot -> mallory@example.org: User not authorized
bot -> dave@example.org: Result of your request:
Weekly update report (demo data):
3 updates awaiting approval (demo data)
2 computers without a target group (demo data)
1 obsolete computer flagged for support
```
