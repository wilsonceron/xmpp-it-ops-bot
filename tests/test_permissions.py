import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from xmpp_it_ops_bot.adapters.fakes import FakeDirectory
from xmpp_it_ops_bot.permissions import check_permission, role_of


class PermissionTest(unittest.TestCase):
    def setUp(self):
        self.directory = FakeDirectory()

    def test_authorized_user_basic_command(self):
        result = check_permission(self.directory, "alice@example.org", None)
        self.assertTrue(result.allowed)

    def test_unknown_user_denied(self):
        result = check_permission(self.directory, "mallory@example.org", None)
        self.assertFalse(result.allowed)

    def test_plain_user_denied_admin_command(self):
        result = check_permission(self.directory, "alice@example.org", 2)
        self.assertFalse(result.allowed)

    def test_level2_admin_allowed_level2_denied_level1(self):
        self.assertTrue(
            check_permission(self.directory, "carol@example.org", 2).allowed
        )
        self.assertFalse(
            check_permission(self.directory, "carol@example.org", 1).allowed
        )

    def test_level1_admin_allowed_everything(self):
        for level in (None, 2, 1):
            self.assertTrue(
                check_permission(self.directory, "dave@example.org", level).allowed
            )

    def test_directory_failure_denies(self):
        class Broken:
            def memberships(self):
                raise RuntimeError("directory down")

        result = check_permission(Broken(), "dave@example.org", None)
        self.assertFalse(result.allowed)

    def test_roles(self):
        self.assertEqual(role_of(self.directory, "dave@example.org"), "admin-level-1")
        self.assertEqual(role_of(self.directory, "carol@example.org"), "admin-level-2")
        self.assertEqual(role_of(self.directory, "alice@example.org"), "user")
        self.assertEqual(role_of(self.directory, "mallory@example.org"), "unauthorized")


if __name__ == "__main__":
    unittest.main()
