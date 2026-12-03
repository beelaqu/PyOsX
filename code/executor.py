"""Fork/exec/wait implementation for a single external command."""
from __future__ import annotations

import errno
import os
import signal

from aliases import resolve_alias
from process_manager import wait_for_process
from redirections import apply_redirections
from shell_state import ShellState


def _write_error(message: str) -> None:
    try:
        os.write(2, (message + "\n").encode("utf-8", errors="replace"))
    except OSError:
        pass


def _execute_in_child(args: list[str], environment: dict[str, str], redirections=()) -> None:
    try:
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        signal.signal(signal.SIGCHLD, signal.SIG_DFL)
        os.environ.clear()
        os.environ.update(environment)
        apply_redirections(redirections)
        command = resolve_alias(args)
        os.execvpe(command[0], command, environment)
    except OSError as error:
        if error.errno == errno.ENOENT:
            _write_error(f"pyosx: {args[0]}: command not found")
            os._exit(127)
        if error.errno == errno.EACCES:
            _write_error(f"pyosx: {args[0]}: permission denied")
            os._exit(126)
        _write_error(f"pyosx: {args[0]}: {error.strerror or error}")
        os._exit(126)
    except Exception as error:  # A child must never unwind into the shell loop.
        _write_error(f"pyosx: {args[0]}: {error}")
        os._exit(126)


def execute_external(args: list[str], state: ShellState, redirections=()) -> int:
    """Execute an external program in a child and return its shell-style status."""
    if not args or not all(isinstance(arg, str) for arg in args):
        _write_error("pyosx: invalid external command arguments")
        return 2
    if not args[0]:
        _write_error("pyosx: empty command name")
        return 2

    try:
        environment = state.get_exported_environment()
    except (AttributeError, TypeError) as error:
        _write_error(f"pyosx: invalid shell state: {error}")
        return 1

    previous_sigint = None
    try:
        previous_sigint = signal.signal(signal.SIGINT, signal.SIG_IGN)
    except ValueError:
        pass

    try:
        try:
            pid = os.fork()
        except OSError as error:
            _write_error(f"pyosx: fork failed: {error}")
            return 1

        if pid == 0:
            _execute_in_child(args, environment, redirections)
            os._exit(126)

        try:
            return wait_for_process(pid)
        except ChildProcessError:
            _write_error("pyosx: child process could not be collected")
            return 1
        except OSError as error:
            _write_error(f"pyosx: waitpid failed: {error}")
            return 1
    finally:
        if previous_sigint is not None:
            signal.signal(signal.SIGINT, previous_sigint)
