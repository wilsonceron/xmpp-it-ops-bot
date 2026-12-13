import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from xmpp_it_ops_bot.passwords import generate_password
from xmpp_it_ops_bot.validation import (
    ValidationError,
    validate_host,
    validate_ip,
    validate_network,
    validate_username,
)


class ValidationTest(unittest.TestCase):
    def test_valid_ip(self):
        self.assertEqual(validate_ip("192.0.2.10"), "192.0.2.10")

    def test_ip_injection_rejected(self):
        for bad in ("192.0.2.10; rm -rf /", "$(reboot)", "999.1.1.1", ""):
            with self.assertRaises(ValidationError):
                validate_ip(bad)

    def test_username_injection_rejected(self):
        for bad in ("alice;id", "../alice", "alice bob", "a" * 65):
            with self.assertRaises(ValidationError):
                validate_username(bad)
        self.assertEqual(validate_username("alice.smith-1"), "alice.smith-1")

    def test_host_and_network(self):
        self.assertEqual(validate_host("host.example.org"), "host.example.org")
        self.assertEqual(validate_network("192.0.2.0/24"), "192.0.2.0/24")
        with self.assertRaises(ValidationError):
            validate_host("host;example.org")


class PasswordTest(unittest.TestCase):
    def test_shape(self):
        for _ in range(50):
            pwd = generate_password()
            self.assertEqual(len(pwd), 14)
            self.assertTrue(any(c.islower() for c in pwd))
            self.assertTrue(any(c.isupper() for c in pwd))
            self.assertTrue(any(c.isdigit() for c in pwd))

    def test_too_short_rejected(self):
        with self.assertRaises(ValueError):
            generate_password(4)


if __name__ == "__main__":
    unittest.main()
