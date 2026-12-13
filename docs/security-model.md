# Security model

This bot executes privileged IT operations from chat, so the security
model is the product. The governance rule behind the original design:
nobody touched the directory directly — everything went through the
bot, authorized by role and audit-logged.

- **Authorization before execution.** Every command and subcommand
  declares its tier; the dispatcher checks directory group membership
  before the handler runs. Support consults and diagnoses, level-2
  administrators change lists and categories, level-1 administrators
  grant VPN and USB and own patch reporting. Level 1 is the strictest
  tier; level-2 commands accept either administrator level.
- **Fail closed.** If the directory lookup fails, access is denied,
  never granted. Unknown commands also require an authorized user.
- **Administrator accounts are protected.** The bot refuses to reset,
  disable or re-categorize them.
- **Audit trail.** Every command attempt — allowed, denied, unknown,
  asynchronous success or failure — is event-logged with who ran it,
  the command and its operational arguments. Two deliberate
  exceptions: generated passwords are never logged, not even the
  `genpwd` request, and voucher codes never appear in events or
  listings.
- **No sensitive personal data.** The user card shows account state,
  VPN membership, password expiry and groups. The internal version
  also exposed a sensitive personal ID in chat and in the audit log;
  this version reads and logs none.
- **Strict input validation.** IPs, networks, hostnames and usernames
  are validated against tight patterns before reaching any script or
  directory; injection attempts (`192.0.2.10; rm -rf /`, `alice;id`)
  are rejected in tests. Group listing is allowlisted to access
  groups, so administrator groups cannot be enumerated through it.
- **No shell.** Helper scripts run through argument-list subprocess
  calls with timeouts.
- **Secrets only from the environment.** No server, account or
  password exists in the code, examples or documentation; examples
  use the `example.org` documentation domain and documentation IP
  ranges. Configuration is environment-only — there is no config
  file to leak.
- **TLS verification on by default** for directory and Elasticsearch
  connections; relaxing it is an explicit operator decision. The
  internal deployment had verification disabled in configuration and
  cleartext directory reads; both are fixed here.
- **Secure password generation** with the `secrets` module, for user
  passwords and report-archive passwords alike. The internal version
  used a non-cryptographic generator.
- **Short-lived report links.** Large scan reports are delivered as
  password-protected archives; the password is told to the requester
  in chat and the link expires in 15 minutes by default.
- **Privileged writes are opt-in.** Directory writes, patch-server
  queries, workstation queries and archive delivery are adapter
  interfaces; the shipped implementations are fakes, and a real
  deployment must implement and review them against its own schema
  before enabling them.
