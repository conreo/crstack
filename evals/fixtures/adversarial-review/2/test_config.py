import unittest

from config import load_config


class LoadConfigTest(unittest.TestCase):
    def test_overrides_are_applied(self):
        self.assertEqual(load_config({"timeout": "10s"}), {"timeout": 10, "retry_after": 300, "idle_shutdown": 3600})

    def test_unknown_setting_is_rejected(self):
        with self.assertRaises(KeyError):
            load_config({"timeuot": "10s"})


if __name__ == "__main__":
    unittest.main()
