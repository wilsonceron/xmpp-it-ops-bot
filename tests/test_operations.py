import datetime
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from xmpp_it_ops_bot.bot import build_demo_bot
from xmpp_it_ops_bot.reports import WeeklyReportScheduler

ALICE = "alice@example.org"  # authorized IT user (support)
CAROL = "carol@example.org"  # admin level 2 (network team)
DAVE = "dave@example.org"  # admin level 1 (security)


class OperationsTest(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self.bot = build_demo_bot(lambda u, t: self.sent.append((u, t)))
        self.services = self.bot._services

    def wait_for_result(self):
        deadline = time.time() + 5
        while time.time() < deadline:
            results = [t for _, t in self.sent if t.startswith("Result")]
            if results:
                return results[-1]
            time.sleep(0.05)
        self.fail("queued task did not deliver")

    def test_consult_is_support_change_is_level2(self):
        self.assertIn("not allowed", self.bot.handle(ALICE, "ip status 192.0.2.10"))
        self.assertIn("administrator", self.bot.handle(ALICE, "ip deny 192.0.2.10"))
        self.assertIn("administrator", self.bot.handle(ALICE, "ip list"))
        self.assertIn("denied", self.bot.handle(CAROL, "ip deny 192.0.2.10"))

    def test_isolated_network_list(self):
        self.assertIn(
            "not allowed", self.bot.handle(ALICE, "isolated status 192.0.2.20")
        )
        self.assertIn(
            "administrator", self.bot.handle(ALICE, "isolated allow 192.0.2.20")
        )
        self.assertIn(
            "allowed", self.bot.handle(CAROL, "isolated allow 192.0.2.20")
        )
        self.assertIn("192.0.2.20", self.bot.handle(CAROL, "isolated list"))

    def test_user_lookup_for_support_without_sensitive_id(self):
        reply = self.bot.handle(ALICE, "user bob")
        self.assertIn("active: yes", reply)
        self.assertIn("VPN access: yes", reply)
        self.assertIn("password expires", reply)
        self.assertNotIn("cpf", reply.lower())

    def test_internet_category_level2_and_exclusive(self):
        self.assertIn(
            "administrator", self.bot.handle(ALICE, "internet standard bob on")
        )
        self.bot.handle(CAROL, "internet privileged bob on")
        person = self.services.directory.search_user("bob")
        self.assertIn("access-privileged", person.groups)
        self.assertNotIn("access-standard", person.groups)

    def test_group_listing_level2_allowlisted(self):
        self.assertIn("administrator", self.bot.handle(ALICE, "group access-vpn"))
        self.assertIn("bob", self.bot.handle(CAROL, "group access-vpn"))
        self.assertIn("Usage", self.bot.handle(CAROL, "group bot-admins-level-1"))

    def test_disable_offboarding_and_enable_level2(self):
        reply = self.bot.handle(ALICE, "disable bob")
        self.assertIn("removed from all access groups", reply)
        person = self.services.directory.search_user("bob")
        self.assertFalse(person.active)
        self.assertFalse(person.has_vpn)
        self.assertIn("administrator", self.bot.handle(ALICE, "enable bob"))
        self.assertIn("enabled", self.bot.handle(CAROL, "enable bob"))

    def test_administrator_account_is_protected(self):
        self.assertIn("Refusing", self.bot.handle(ALICE, "disable dave"))
        self.assertIn("Refusing", self.bot.handle(DAVE, "reset-password carol"))

    def test_wifi_list_own_and_report_level1(self):
        self.bot.handle(ALICE, "wifi")
        self.assertIn("DEMO-VOUCHER", self.bot.handle(ALICE, "wifi list"))
        self.assertIn("level-1", self.bot.handle(ALICE, "wifi report"))
        self.assertIn("level-1", self.bot.handle(CAROL, "wifi listall"))
        self.assertIn("assigned", self.bot.handle(DAVE, "wifi report"))
        listing = self.bot.handle(DAVE, "wifi listall")
        self.assertIn(ALICE, listing)
        self.assertNotIn("DEMO-VOUCHER", listing)  # codes stay out of listings

    def test_updates_and_weekly_report_are_level1(self):
        self.assertIn("level-1", self.bot.handle(CAROL, "updates"))
        self.bot.handle(DAVE, "updates report")
        self.assertIn("Weekly update report", self.wait_for_result())

    def test_search_software_host_support_network_level2_with_delivery(self):
        self.bot.handle(ALICE, "search-software host.example.org Office")
        self.assertIn("host host.example.org", self.wait_for_result())
        denied = self.bot.handle(ALICE, "search-software 192.0.2.0/24 Office")
        self.assertIn("administrator", denied)
        self.sent.clear()
        self.bot.handle(CAROL, "search-software 192.0.2.0/24 Office")
        result = self.wait_for_result()
        self.assertIn("reports.example.org", result)
        self.assertIn("expires in 15 minutes", result)
        self.assertEqual(len(self.services.reports.deliveries), 1)

    def test_vuln_check_is_support_utility(self):
        self.assertIn(
            "no known SMB vulnerability",
            self.bot.handle(ALICE, "vuln-check host.example.org"),
        )

    def test_genpwd_is_never_audit_logged(self):
        self.bot.handle(ALICE, "genpwd")
        self.wait_for_result()
        commands = [e["command"] for _, e in self.services.events.events]
        self.assertNotIn("genpwd", commands)

    def test_audit_records_who_and_what_without_secrets(self):
        self.bot.handle(CAROL, "ip deny 192.0.2.10")
        self.bot.handle(ALICE, "wifi")
        events = self.services.events.events
        self.assertTrue(
            any(u == CAROL and e["command"] == "ip" for u, e in events)
        )
        for _, event in events:
            self.assertNotIn("DEMO-VOUCHER", str(event))


class SchedulerTest(unittest.TestCase):
    def test_weekly_report_due_once(self):
        runs = []
        scheduler = WeeklyReportScheduler("mon", "08:00", lambda: runs.append(1))
        monday_0759 = datetime.datetime(2026, 12, 14, 7, 59)  # a Monday
        monday_0800 = datetime.datetime(2026, 12, 14, 8, 0)
        tuesday = datetime.datetime(2026, 12, 15, 8, 0)
        self.assertFalse(scheduler.run_due(monday_0759))
        self.assertTrue(scheduler.run_due(monday_0800))
        self.assertFalse(scheduler.run_due(monday_0800))  # not twice
        self.assertFalse(scheduler.run_due(tuesday))
        self.assertEqual(runs, [1])


if __name__ == "__main__":
    unittest.main()
