import time
import unittest
from dispatcher import execute_line
from process_manager import reap_background_jobs
from shell_state import ShellState


class TestBackgroundJobs(unittest.TestCase):
    def test_background_launch_and_reap(self):
        state = ShellState()
        self.assertEqual(execute_line("sleep 0.1 &", state), 0)
        self.assertTrue(state.background_jobs)
        time.sleep(0.25)
        reap_background_jobs(state)
        self.assertFalse(state.background_jobs)
        self.assertTrue(state.completed_jobs)


if __name__ == "__main__":
    unittest.main()
