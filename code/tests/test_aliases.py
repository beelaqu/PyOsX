import unittest
from aliases import resolve_alias


class TestAliases(unittest.TestCase):
    def test_required_aliases(self):
        expected = {"list": "ls", "show": "cat", "copy": "cp", "move": "mv",
                    "del": "rm", "newdir": "mkdir", "newfile": "touch"}
        for alias, command in expected.items():
            with self.subTest(alias=alias):
                self.assertEqual(resolve_alias([alias, "arg"]), [command, "arg"])

    def test_empty_and_unknown(self):
        self.assertEqual(resolve_alias([]), [])
        self.assertEqual(resolve_alias(["custom", "x"]), ["custom", "x"])


if __name__ == "__main__":
    unittest.main()
