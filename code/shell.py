"""Interactive PyOsX shell and command-substitution capture."""
from __future__ import annotations

import os
import signal
import sys

from completion import install_completion
from dispatcher import execute_line as dispatch_line
from history import load_history, save_history
from process_manager import install_signal_handlers, reap_background_jobs
from script_runner import run_script_file
from shell_state import ShellState
from terminal_ui import build_prompt, is_interactive, print_goodbye, print_welcome


class PyOsXShell:
    """Manage the interactive REPL and shell-level command execution."""

    def __init__(self):
        self.state = ShellState()
        install_signal_handlers(self.state)
        load_history()
        try:
            import readline
            for index in range(1, readline.get_current_history_length() + 1):
                item = readline.get_history_item(index)
                if item:
                    self.state.command_history.append(item)
        except ImportError:
            pass
        install_completion()

    def execute_line(self, line: str, record_history: bool = True) -> int:
        """Execute one line and optionally add it to in-memory history."""
        stripped = line.strip()
        if not stripped:
            return self.state.last_status
        if record_history:
            self.state.command_history.append(stripped)
        return dispatch_line(stripped, self.state, command_runner=self.capture_command)

    def capture_command(self, command: str) -> str:
        """Run a command in a child, capture stdout, and return its text."""
        # Flush parent buffers before fork so earlier output is not duplicated.
        sys.stdout.flush()
        sys.stderr.flush()
        read_fd, write_fd = os.pipe()
        try:
            pid = os.fork()
        except OSError:
            os.close(read_fd)
            os.close(write_fd)
            return ""

        if pid == 0:
            try:
                os.close(read_fd)
                os.dup2(write_fd, 1)
                os.close(write_fd)
                signal.signal(signal.SIGINT, signal.SIG_DFL)
                status = self.execute_line(command, record_history=False)
                sys.stdout.flush()
                sys.stderr.flush()
                os._exit(status & 0xFF)
            except BaseException:
                os._exit(1)

        os.close(write_fd)
        chunks: list[bytes] = []
        try:
            while True:
                chunk = os.read(read_fd, 65536)
                if not chunk:
                    break
                chunks.append(chunk)
        finally:
            os.close(read_fd)
        try:
            os.waitpid(pid, 0)
        except ChildProcessError:
            pass
        return b"".join(chunks).decode("utf-8", errors="replace").rstrip("\n")

    def load_rc_file(self) -> None:
        """Execute commands from the user's PyOsX startup file, if present."""
        from config import RC_PATH

        if not os.path.isfile(RC_PATH):
            return
        try:
            with open(RC_PATH, "r", encoding="utf-8") as rc_file:
                for line in rc_file:
                    stripped = line.strip()
                    if stripped and not stripped.startswith("#"):
                        self.execute_line(stripped, record_history=False)
        except OSError as error:
            print(f"pyosx: cannot read {RC_PATH}: {error}", file=sys.stderr)

    def run_interactive(self) -> int:
        """Run the REPL, showing the banner, prompt, and farewell message."""
        show_terminal_ui = is_interactive()
        if show_terminal_ui:
            print_welcome()

        self.load_rc_file()
        try:
            while not self.state.exit_requested:
                reap_background_jobs(self.state)
                try:
                    line = input(build_prompt() if show_terminal_ui else "")
                except EOFError:
                    if show_terminal_ui:
                        print()
                    break
                except KeyboardInterrupt:
                    print()
                    continue
                self.execute_line(line)
        finally:
            save_history()
            if show_terminal_ui:
                print_goodbye()

        return self.state.exit_status if self.state.exit_requested else self.state.last_status

    def run_script(self, path: str) -> int:
        """Run a script file without interactive welcome/prompt/farewell UI."""
        self.load_rc_file()
        status = run_script_file(path, self.execute_line, self.state, self.capture_command)
        save_history()
        return self.state.exit_status if self.state.exit_requested else status
