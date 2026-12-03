import unittest
from shell_state import ShellState


class TestShellState(unittest.TestCase):
    def test_variables_and_exports(self):
        state = ShellState()
        state.set_variable("A", "one")
        state.set_variable("B", "two", export=True)
        self.assertEqual(state.get_variable("A"), "one")
        self.assertNotIn("A", state.get_exported_environment())
        self.assertEqual(state.get_exported_environment()["B"], "two")

    def test_special_variables(self):
        state = ShellState(last_status=7, last_background_pid=123)
        self.assertEqual(state.get_variable("?"), "7")
        self.assertEqual(state.get_variable("!"), "123")

    def test_background_jobs(self):
        state = ShellState()
        state.register_background_job(456, "sleep 2")
        self.assertEqual(state.last_background_pid, 456)
        self.assertEqual(state.remove_background_job(456), "sleep 2")
        self.assertNotIn(456, state.background_jobs)

    def test_invalid_name(self):
        with self.assertRaises(ValueError):
            ShellState().set_variable("9BAD", "x")


if __name__ == "__main__":
    unittest.main()
