import unittest
from script_runner import run_script_lines
from shell_state import ShellState


class TestScriptRunner(unittest.TestCase):
    def test_if_block(self):
        state = ShellState()
        seen = []
        def execute(line, record_history=False):
            seen.append(line)
            return 0 if line == "true" else 1
        run_script_lines(["if true", "then", "say yes", "else", "say no", "fi"], execute, state)
        self.assertIn("say yes", seen)
        self.assertNotIn("say no", seen)

    def test_for_block(self):
        state = ShellState()
        seen = []
        def execute(line, record_history=False):
            seen.append(line)
            return 0
        run_script_lines(["for item in one two", "do", "say $item", "done"], execute, state)
        self.assertEqual(state.get_variable("item"), "two")
        self.assertEqual(seen, ["say $item", "say $item"])

    def test_while_false_does_not_execute_body(self):
        state = ShellState()
        seen = []
        def execute(line, record_history=False):
            seen.append(line)
            return 1 if line == "false" else 0
        run_script_lines(["while false", "do", "say should-not-run", "done"], execute, state)
        self.assertEqual(seen, ["false"])


if __name__ == "__main__":
    unittest.main()
