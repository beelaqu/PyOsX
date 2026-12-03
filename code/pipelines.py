"""Pipeline execution using N-1 OS pipes for N commands."""
from __future__ import annotations

import os
import signal

from aliases import resolve_alias
from process_manager import wait_for_process
from redirections import apply_redirections
from shell_builtins import run_builtin
from shell_state import ShellState


def _write_error(message: str) -> None:
    try:
        os.write(2, (message + "\n").encode("utf-8", errors="replace"))
    except OSError:
        pass


def execute_pipeline(commands, state: ShellState, background: bool = False, source: str = "") -> int:
    if not commands:
        return 0

    pipes: list[tuple[int, int]] = []
    pids: list[int] = []
    try:
        for _ in range(len(commands) - 1):
            pipes.append(os.pipe())

        environment = state.get_exported_environment()
        for index, command in enumerate(commands):
            pid = os.fork()
            if pid == 0:
                try:
                    signal.signal(signal.SIGINT, signal.SIG_DFL)
                    signal.signal(signal.SIGCHLD, signal.SIG_DFL)
                    if index > 0:
                        os.dup2(pipes[index - 1][0], 0)
                    if index < len(commands) - 1:
                        os.dup2(pipes[index][1], 1)
                    for read_fd, write_fd in pipes:
                        os.close(read_fd)
                        os.close(write_fd)

                    apply_redirections(command.redirections)
                    args = resolve_alias([word.value for word in command.argv])
                    os.environ.clear()
                    os.environ.update(environment)

                    status = run_builtin(args, state)
                    if status is not None:
                        try:
                            import sys
                            sys.stdout.flush()
                            sys.stderr.flush()
                        finally:
                            os._exit(status & 0xFF)
                    os.execvpe(args[0], args, environment)
                except FileNotFoundError:
                    _write_error(f"pyosx: {command.argv[0].value}: command not found")
                    os._exit(127)
                except PermissionError:
                    _write_error(f"pyosx: {command.argv[0].value}: permission denied")
                    os._exit(126)
                except OSError as error:
                    _write_error(f"pyosx: {error}")
                    os._exit(126)
                except BaseException as error:
                    _write_error(f"pyosx: child command failed: {error}")
                    os._exit(1)
            pids.append(pid)
    except OSError as error:
        _write_error(f"pyosx: pipeline creation failed: {error}")
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
        for pid in pids:
            try:
                wait_for_process(pid)
            except (OSError, ChildProcessError):
                pass
        return 1
    finally:
        for read_fd, write_fd in pipes:
            for fd in (read_fd, write_fd):
                try:
                    os.close(fd)
                except OSError:
                    pass

    command_text = source or " -> ".join(" ".join(w.value for w in c.argv) for c in commands)
    if background:
        for pid in pids:
            state.register_background_job(pid, command_text)
        print(f"[{pids[0]}] {command_text}")
        return 0

    last_status = 0
    for index, pid in enumerate(pids):
        try:
            status = wait_for_process(pid)
            if index == len(pids) - 1:
                last_status = status
        except (OSError, ChildProcessError) as error:
            _write_error(f"pyosx: wait failed: {error}")
            last_status = 1
    return last_status
