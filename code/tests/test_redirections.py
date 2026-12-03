import os
import tempfile
import unittest
from dispatcher import execute_line
from shell_state import ShellState


class TestRedirections(unittest.TestCase):
    def test_output_append_and_input(self):
        state = ShellState()
        with tempfile.TemporaryDirectory() as directory:
            target = os.path.join(directory, "data.txt")
            self.assertEqual(execute_line(f"say first > {target}", state), 0)
            self.assertEqual(execute_line(f"say second >> {target}", state), 0)
            with open(target, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "first\nsecond\n")
            self.assertEqual(execute_line(f"wc -l < {target}", state), 0)


if __name__ == "__main__":
    unittest.main()
