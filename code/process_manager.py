"""Waiting and reaping child processes without blocking the shell."""
from __future__ import annotations

import os
import signal
from shell_state import ShellState


def decode_wait_status(wait_status: int) -> int:
    """Return a conventional shell status (128 + signal for signal deaths)."""
    code = os.waitstatus_to_exitcode(wait_status)
    return 128 + (-code) if code < 0 else code


def wait_for_process(pid: int) -> int:
    while True:
        try:
            _, status = os.waitpid(pid, 0)
            return decode_wait_status(status)
        except InterruptedError:
            continue


def reap_background_jobs(state: ShellState) -> list[tuple[int, str, int]]:
    completed: list[tuple[int, str, int]] = []
    for pid, command in list(state.background_jobs.items()):
        try:
            finished_pid, status = os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            finished_pid, status = pid, 0
        except InterruptedError:
            continue
        if finished_pid:
            exit_status = decode_wait_status(status)
            state.remove_background_job(pid)
            record = (pid, command, exit_status)
            state.completed_jobs.append(record)
            completed.append(record)
    return completed


def install_signal_handlers(state: ShellState) -> None:
    """Keep the interactive shell alive on Ctrl+C and reap only registered jobs."""
    try:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
    except ValueError:
        pass

    def on_sigchld(_signum, _frame):
        # Only known background PIDs are reaped. Foreground waitpid calls retain
        # ownership of their own children and cannot race with this handler.
        reap_background_jobs(state)

    try:
        signal.signal(signal.SIGCHLD, on_sigchld)
    except ValueError:
        pass
