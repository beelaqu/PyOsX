import os
import tempfile
import unittest
from dispatcher import execute_line
from shell_state import ShellState


class TestDispatcher(unittest.TestCase):
    def test_builtin_and_status(self):
        state = ShellState()
        self.assertEqual(execute_line("say hello", state), 0)
        self.assertEqual(execute_line("false", state), 1)
        self.assertEqual(state.last_status, 1)

    def test_assignment_and_expansion(self):
        state = ShellState()
        self.assertEqual(execute_line("X=5", state), 0)
        self.assertEqual(state.get_variable("X"), "5")

    def test_redirection(self):
        state = ShellState()
        with tempfile.TemporaryDirectory() as directory:
            target = os.path.join(directory, "out.txt")
            self.assertEqual(execute_line(f"say written > {target}", state), 0)
            with open(target, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "written\n")

    def test_pipeline(self):
        state = ShellState()
        self.assertEqual(execute_line("say hello -> wc -c", state), 0)

    def test_alias_external(self):
        state = ShellState()
        self.assertEqual(execute_line("list", state), 0)

    def test_command_substitution(self):
        from shell import PyOsXShell
        shell = PyOsXShell()
        self.assertEqual(shell.execute_line("say $(say nested)", record_history=False), 0)

    def test_go_builtin_changes_parent_directory(self):
        state = ShellState()
        original = os.getcwd()
        try:
            with tempfile.TemporaryDirectory() as directory:
                self.assertEqual(execute_line(f"go {directory}", state), 0)
                self.assertEqual(os.getcwd(), directory)
        finally:
            os.chdir(original)

    def test_external_redirection(self):
        state = ShellState()
        with tempfile.TemporaryDirectory() as directory:
            target = os.path.join(directory, "external.txt")
            self.assertEqual(execute_line(f"printf external > {target}", state), 0)
            with open(target, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "external")

    def test_three_and_four_stage_pipelines(self):
        state = ShellState()
        self.assertEqual(execute_line("printf abc -> tr a-z A-Z -> wc -c", state), 0)
        self.assertEqual(execute_line("printf abc -> tr a-z A-Z -> tr A-Z a-z -> wc -c", state), 0)


if __name__ == "__main__":
    unittest.main()
