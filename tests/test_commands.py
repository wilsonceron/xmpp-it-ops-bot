import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from xmpp_it_ops_bot.bot import build_demo_bot


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self.bot = build_demo_bot(lambda u, t: self.sent.append((u, t)))

    def test_help_adapts_to_role(self):
        user_help = self.bot.handle("alice@example.org", "help")
        admin_help = self.bot.handle("dave@example.org", "help")
        self.assertIn("reset-password", user_help)  # support work
        self.assertNotIn("access <vpn|usb>", user_help)
        self.assertIn("access <vpn|usb>", admin_help)

    def test_unauthorized_user_gets_denial(self):
        reply = self.bot.handle("mallory@example.org", "help")
        self.assertIn("not authorized", reply)

    def test_unknown_command(self):
        reply = self.bot.handle("alice@example.org", "frobnicate")
        self.assertIn("Unknown command", reply)

    def test_ip_command_requires_admin_and_validates(self):
        denied = self.bot.handle("alice@example.org", "ip allow 192.0.2.10")
        self.assertIn("administrator", denied)
        invalid = self.bot.handle("carol@example.org", "ip allow not-an-ip")
        self.assertIn("Invalid IP", invalid)
        ok = self.bot.handle("carol@example.org", "ip allow 192.0.2.10")
        self.assertIn("allowed", ok)
        listing = self.bot.handle("carol@example.org", "ip list")
        self.assertIn("192.0.2.10", listing)

    def test_access_requires_level1(self):
        denied = self.bot.handle("carol@example.org", "access vpn alice on")
        self.assertIn("level-1", denied)
        ok = self.bot.handle("dave@example.org", "access vpn alice on")
        self.assertIn("added to access-vpn", ok)

    def test_genpwd_delivers_through_queue(self):
        self.bot.handle("alice@example.org", "genpwd")
        deadline = time.time() + 5
        while time.time() < deadline and len(self.sent) < 2:
            time.sleep(0.05)
        texts = [t for _, t in self.sent]
        self.assertTrue(any("being processed" in t for t in texts))
        result = [t for t in texts if t.startswith("Result")][0]
        password = result.splitlines()[-1]
        self.assertEqual(len(password), 14)

    def test_wifi_voucher_once_per_user(self):
        first = self.bot.handle("alice@example.org", "wifi")
        second = self.bot.handle("alice@example.org", "wifi")
        self.assertIn("voucher", first.lower())
        self.assertIn("already have", second)


if __name__ == "__main__":
    unittest.main()
