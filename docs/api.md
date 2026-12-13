# Code reference

Functions and classes of the public rewrite, generated from the
source docstrings and signatures.


## `xmpp_it_ops_bot.__init__`

XMPP chat-ops bot for IT operations (cleaned, genericized edition).


## `xmpp_it_ops_bot.__main__`

Entry point.

``python -m xmpp_it_ops_bot demo`` runs an offline scripted conversation
against synthetic fakes. ``python -m xmpp_it_ops_bot run`` connects to a
real XMPP server using environment configuration (see ``.env.example``)
and starts the scheduled weekly update report.


### `demo()`


### `run()`


### `main(argv: list[str] | None=None)`


## `xmpp_it_ops_bot.adapters.__init__`

Adapters for external systems; fakes for tests and demo.


## `xmpp_it_ops_bot.adapters.base`

Adapter interfaces for every external system the bot touches.

The production bot this is based on automated a directory (Active
Directory), a firewall reading directory groups and dynamic IP lists, a
VPN gateway and USB policy reading directory groups, a patch server
(WSUS), workstations queried remotely, Wi-Fi vouchers and an
Elasticsearch audit index. Here each integration sits behind a small
protocol: a real deployment plugs in its own implementation configured
by environment variables, while tests and the offline demo use the
fakes in ``fakes.py``. No internal host, account, group name or network
layout exists in this codebase.


### class `DirectoryUser`

What a support lookup may show.

Deliberately no national ID or other sensitive attribute: the
original user card exposed one in chat and in the audit log, and
this version removes it from both.


#### `DirectoryUser.has_vpn(self)`


### class `DirectoryAdapter`

User/group directory (LDAP / Active Directory in production).

Group membership is the control plane: the firewall, the VPN
gateway and the USB policy all read directory groups, so adding or
removing a user here is what changes their access minutes later.


#### `DirectoryAdapter.memberships(self)`


#### `DirectoryAdapter.search_user(self, username: str)`


#### `DirectoryAdapter.set_group_membership(self, username: str, group: str, member: bool)`


#### `DirectoryAdapter.group_members(self, group: str)`


#### `DirectoryAdapter.enable_user(self, username: str)`


#### `DirectoryAdapter.disable_user(self, username: str)`

Offboarding in one step: leave every access group, disable
the account and move it to the disabled-users container.


#### `DirectoryAdapter.reset_password(self, username: str, new_password: str)`


### class `UpdatesAdapter`

Patch/update server reporting (WSUS in the original deployment).


#### `UpdatesAdapter.unapproved_updates(self)`


#### `UpdatesAdapter.computers_without_group(self)`


#### `UpdatesAdapter.weekly_report(self)`


### class `DynamicListAdapter`

A firewall dynamic list of IPs.

In production the list lived in a text file served over HTTP; the
firewall polled it as an external dynamic list, and the web server
only accepted requests from the firewall and the security team.
``allow``/``deny`` edit that list; ``status``/``list_allowed`` read
it. The same shape serves the general IP list and the isolated
network list.


#### `DynamicListAdapter.allow(self, ip: str)`


#### `DynamicListAdapter.deny(self, ip: str)`


#### `DynamicListAdapter.list_allowed(self)`


#### `DynamicListAdapter.status(self, ip: str)`


### class `NetworkAdapter`


#### `NetworkAdapter.ping(self, host: str)`


#### `NetworkAdapter.search_software(self, target: str, software: str, is_network: bool)`

Find where software is installed, host by host.

Production queried each workstation directly (PsExec running
PowerShell that read the uninstall registry keys), because the
point was ad-hoc questions — pirated or outdated software,
licence counts. A proper inventory system is the better tool
for routine inventory; this is the spot check.


#### `NetworkAdapter.vuln_check(self, host: str)`

Known-vulnerability spot check for one machine.

The original shipped a third-party scanner script for the SMB
vulnerability of the day; that script is not republished. This
interface is where an operator plugs in a maintained check.


### class `ReportDeliveryAdapter`

Deliver a large report as a password-protected archive.

Production behaviour: a network scan produced a big CSV, delivered
as a password-protected ZIP at a short-lived link, the password
told to the requester in chat, 15 minutes to download. The
interface keeps that contract; the shipped fake only records the
delivery with synthetic values.


#### `ReportDeliveryAdapter.deliver_csv(self, filename: str, content: str, recipient: str)`


### class `EventLog`

Audit event logging (Elasticsearch in production).

Every command and who ran it. Generated passwords and voucher
codes are never part of an event.


#### `EventLog.log_event(self, user_id: str, event: dict)`


## `xmpp_it_ops_bot.adapters.elastic_logging`

Elasticsearch event logging with certificate verification on.

The internal deployment had verification disabled in configuration;
here it defaults to on and can only be relaxed explicitly by the
operator through ``ELASTIC_VERIFY_CERTS``.


### class `ElasticEventLog`


#### `ElasticEventLog.log_event(self, user_id: str, event: dict)`


## `xmpp_it_ops_bot.adapters.fakes`

In-memory fakes with synthetic data, for tests and the offline demo.


### class `FakeDirectory`


#### `FakeDirectory.memberships(self)`


#### `FakeDirectory.search_user(self, username: str)`


#### `FakeDirectory.set_group_membership(self, username: str, group: str, member: bool)`


#### `FakeDirectory.group_members(self, group: str)`


#### `FakeDirectory.enable_user(self, username: str)`


#### `FakeDirectory.disable_user(self, username: str)`

Offboarding: leave every access group and disable the account.


#### `FakeDirectory.reset_password(self, username: str, new_password: str)`


### class `FakeUpdates`


#### `FakeUpdates.unapproved_updates(self)`


#### `FakeUpdates.computers_without_group(self)`


#### `FakeUpdates.weekly_report(self)`


### class `FakeDynamicList`

One firewall dynamic list, in memory.


#### `FakeDynamicList.allow(self, ip: str)`


#### `FakeDynamicList.deny(self, ip: str)`


#### `FakeDynamicList.list_allowed(self)`


#### `FakeDynamicList.status(self, ip: str)`


### class `FakeNetwork`


#### `FakeNetwork.ping(self, host: str)`


#### `FakeNetwork.search_software(self, target: str, software: str, is_network: bool)`


#### `FakeNetwork.vuln_check(self, host: str)`


### class `FakeReportDelivery`

Records deliveries; returns a synthetic short-lived link.

The archive password is generated with the secure generator and
shown to the requester in chat, exactly like production — but it
is never written to the audit log.


#### `FakeReportDelivery.deliver_csv(self, filename: str, content: str, recipient: str)`


### class `NullEventLog`

Event log that only writes to the standard logger.


#### `NullEventLog.log_event(self, user_id: str, event: dict)`


### class `VoucherStore`

Wi-Fi voucher pool backed by a CSV of synthetic codes.

Production issued expiring vouchers for a guest-heavy network and
kept an audit mapping of who received which voucher. The real
codes and mapping are never published; this store works on the
synthetic example pool and records assignments in memory only.
Voucher codes are returned to the requester, never audit-logged.


#### `VoucherStore.issue(self, user_id: str)`


#### `VoucherStore.own(self, user_id: str)`


#### `VoucherStore.report(self)`


#### `VoucherStore.list_all(self)`


## `xmpp_it_ops_bot.adapters.ldap_directory`

Generic LDAP directory adapter (optional dependency: ldap3).

All connection data and group names come from configuration. Group
membership is resolved by searching for the group entry under the
configured base DN; no internal directory layout is baked in.


### class `LdapDirectory`


#### `LdapDirectory.memberships(self)`


#### `LdapDirectory.search_user(self, username: str)`


#### `LdapDirectory.set_group_membership(self, username: str, group: str, member: bool)`


#### `LdapDirectory.group_members(self, group: str)`


#### `LdapDirectory.enable_user(self, username: str)`


#### `LdapDirectory.disable_user(self, username: str)`


#### `LdapDirectory.reset_password(self, username: str, new_password: str)`


## `xmpp_it_ops_bot.adapters.script_proxy`

Dynamic-list adapter delegating to operator-supplied scripts.

In production each firewall dynamic list was a text file served over
HTTP, edited by helper scripts that encoded the internal network
layout, so those scripts are not published. This adapter keeps the
integration shape: validated input, argument-list subprocess (never a
shell), and script paths supplied by configuration. One instance
serves the general IP list, another the isolated-network list.


### class `ScriptDynamicList`


#### `ScriptDynamicList.allow(self, ip: str)`


#### `ScriptDynamicList.deny(self, ip: str)`


#### `ScriptDynamicList.list_allowed(self)`


#### `ScriptDynamicList.status(self, ip: str)`


## `xmpp_it_ops_bot.adapters.xmpp_client`

XMPP transport on slixmpp, a maintained library.

The internal bot ran on a third-party framework from 2007-2012 under
GPLv3. This thin adapter replaces it: it only moves messages between
the XMPP server and the transport-independent dispatcher in ``bot.py``,
so commands, authorization and the task queue are testable offline.

NOTE: this adapter is written against the slixmpp API but has not been
exercised against a live XMPP server in this repository's test suite;
validate it against your own server before production use.


### class `SlixmppTransport`


#### `SlixmppTransport.send(self, user_id: str, text: str)`


#### `SlixmppTransport.run(self)`


## `xmpp_it_ops_bot.bot`

Transport-independent dispatcher.

A message comes in as ``(user_id, text)``; authorization is checked
before the command body runs; every attempt is audit-logged with who
ran it — the governance point of the original design was that nobody
touched the directory directly, everything went through the bot and
left a record. The one exception is ``genpwd``: neither the request
nor the generated password is ever logged. The XMPP transport, the
offline demo and the tests all drive this same core.


### class `OpsBot`


#### `OpsBot.handle(self, user_id: str, text: str)`


### `build_demo_bot(send: Callable[[str, str], None])`

Bot wired to synthetic fakes; used by the demo and the tests.


## `xmpp_it_ops_bot.commands`

Chat commands, genericized from the internal bot.

Authorization follows the intended privilege escalation, checked
before every command and subcommand:

- **authorized IT user** (support): consult and diagnose — help, ping,
  password generation, own Wi-Fi voucher, IP status, user lookup,
  password reset, offboarding disable, single-host software search,
  vulnerability spot check;
- **admin level 2** (network team): everything above, plus allow/deny
  on the firewall dynamic lists, internet access categories, group
  listings, re-enabling accounts, network-wide software search;
- **admin level 1** (security, strictest): everything above, plus
  VPN and USB grants, the full voucher list and patch reporting.

Institutional category and group names became neutral ones (internet
categories basic / standard / privileged, plus vpn and usb toggles;
the segmented network became the "isolated network"). Every argument
is validated before it reaches an adapter, and slow commands run
through the task queue.


### class `Services`


### class `Command`


### class `Context`


#### `Context.require(self, level: int)`

Denial message if this role is below ``level``, else None.


### `_help(ctx: Context, args: list[str])`


### `_ping(ctx: Context, args: list[str])`


### `_genpwd(ctx: Context, args: list[str])`


### `_wifi(ctx: Context, args: list[str])`


### `_dynamic_list(ctx: Context, args: list[str], adapter: DynamicListAdapter, name: str)`


### `_ip(ctx: Context, args: list[str])`


### `_isolated(ctx: Context, args: list[str])`


### `_internet(ctx: Context, args: list[str])`


### `_access(ctx: Context, args: list[str])`


### `_group(ctx: Context, args: list[str])`


### `_user(ctx: Context, args: list[str])`


### `_enable(ctx: Context, args: list[str])`


### `_disable(ctx: Context, args: list[str])`


### `_reset_password(ctx: Context, args: list[str])`


### `_updates(ctx: Context, args: list[str])`


### `_search_software(ctx: Context, args: list[str])`


### `_vuln_check(ctx: Context, args: list[str])`


### `build_commands()`


## `xmpp_it_ops_bot.config`

Configuration from environment variables only.

No server, account or secret is hard-coded. Copy ``.env.example`` to
``.env`` (or export the variables) and fill in your own environment.


### `_get(name: str, default: str='')`


### `_get_bool(name: str, default: bool=True)`


### class `XmppConfig`


### class `DirectoryConfig`

LDAP / Active Directory connection (generic; no internal layout).


### class `UpdatesConfig`


### class `DynamicListConfig`


### class `ReportsConfig`


### class `ElasticConfig`


### class `Config`


#### `Config.from_env(cls)`


#### `Config.validate_for_live(self)`

Problems that must be fixed before connecting to a real server.


## `xmpp_it_ops_bot.passwords`

Password generation with a cryptographically secure generator.

The original used the ``random`` module; this version uses ``secrets``
while keeping the same shape: at least one lowercase, uppercase, digit
and punctuation character, 14 characters by default.


### `generate_password(length: int=14)`


## `xmpp_it_ops_bot.permissions`

Two-level administrator authorization, preserved from the original bot.

Semantics (unchanged from the 2023-2025 internal version):

- ``required_level=None``: any authorized user.
- ``required_level=2``: level-1 or level-2 administrator.
- ``required_level=1``: level-1 administrator only (the strictest tier).

Membership comes from a directory adapter (LDAP group lookup in
production, an in-memory fake in tests and demo mode). Authorization is
checked in the dispatcher before any command body runs, and a directory
failure denies access instead of granting it.


### class `Memberships`


#### `Memberships.is_authorized(self, user_id: str)`


### class `MembershipProvider`


#### `MembershipProvider.memberships(self)`


### class `AuthResult`


### `check_permission(provider: MembershipProvider, user_id: str, required_level: Optional[int]=None)`


### `role_of(provider: MembershipProvider, user_id: str)`

Human-readable role, used to adapt the help text per user.


## `xmpp_it_ops_bot.reports`

Scheduled weekly update report.

Production behaviour: instead of opening the patch console every day,
the operator waited for the bot. Once a week it reported updates
awaiting approval, new computers that had appeared without a target
group, and obsolete machines flagged for support.

The scheduler here is deliberately small: a pure ``should_run`` check
(testable offline) plus an optional daemon thread for live mode.


### class `WeeklyReportScheduler`


#### `WeeklyReportScheduler.should_run(self, now: datetime.datetime)`


#### `WeeklyReportScheduler.run_due(self, now: datetime.datetime)`

Run the job if due at ``now``; return whether it ran.


#### `WeeklyReportScheduler.start(self)`


#### `WeeklyReportScheduler.stop(self)`


## `xmpp_it_ops_bot.tasks`

Long-task queue: slow work never blocks the conversation.

Preserved from the original bot: the user is told the request was
received, a worker thread runs it, and the result is sent back when it
finishes. Failures are reported to the user and audit-logged, not
swallowed. The one deliberate exception is password generation, which
is enqueued with ``audit=False``: neither the request nor the
generated password ever reaches the audit log.


### class `TaskQueue`


#### `TaskQueue.enqueue(self, user_id: str, callback: Callable[[], str], label: str='task', audit: bool=True)`


#### `TaskQueue.join(self, timeout: float | None=None)`

Wait until queued tasks finish (used by tests and the demo).


## `xmpp_it_ops_bot.validation`

Strict input validation before anything reaches a script or directory.


### class `ValidationError`


### `validate_ip(value: str)`


### `validate_network(value: str)`


### `validate_username(value: str)`


### `validate_host(value: str)`


### `validate_software_name(value: str)`
