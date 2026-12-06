import unittest

from rag import expand_errno


class ErrnoTest(unittest.TestCase):
    def test_known_errno_gets_linux_text(self):
        self.assertIn("(No space left on device)", expand_errno("Write error (errno=28) in save"))

    def test_unknown_errno_is_unchanged(self):
        self.assertEqual(expand_errno("errno=9999"), "errno=9999")


if __name__ == "__main__":
    unittest.main()
