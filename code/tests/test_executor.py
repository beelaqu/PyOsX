import os
import sys
import unittest
from executor import execute_external
from shell_state import ShellState


class TestExecutor(unittest.TestCase):
    def test_successful_command(self):
        self.assertEqual(execute_external(["true"], ShellState()), 0)

    def test_failed_command(self):
        self.assertEqual(execute_external(["false"], ShellState()), 1)

    def test_custom_exit_status(self):
        self.assertEqual(execute_external(["sh", "-c", "exit 7"], ShellState()), 7)

    def test_command_not_found(self):
        self.assertEqual(execute_external(["pyosx_command_that_does_not_exist"], ShellState()), 127)

    def test_exported_variable_reaches_child(self):
        state = ShellState()
        state.set_variable("PYOSX_TEST_VALUE", "hello", export=True)
        code = "import os,sys; sys.exit(0 if os.getenv('PYOSX_TEST_VALUE') == 'hello' else 1)"
        self.assertEqual(execute_external([sys.executable, "-c", code], state), 0)

    def test_child_terminated_by_signal(self):
        code = "import os,signal; os.kill(os.getpid(), signal.SIGTERM)"
        self.assertEqual(execute_external([sys.executable, "-c", code], ShellState()), 143)


if __name__ == "__main__":
    unittest.main()
