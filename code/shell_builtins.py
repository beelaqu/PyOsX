"""Built-in commands executed by the shell process."""
from __future__ import annotations

import os
import sys

from shell_state import ShellState
from terminal_ui import paint


BUILTIN_NAMES = {
    "go", "quit", "path", "say", "info", "past", "osinfo", "export", "jobs"
}


def _show_help() -> None:
    """Print the built-in commands, aliases, operators, and useful examples."""
    print(paint("PyOsX command reference", "1;38;5;45"))
    print(paint("\nBuilt-in commands", "1;38;5;141"))
    print("  go [DIR]             Change the shell's current directory")
    print("  quit [STATUS]        Exit PyOsX (optional exit status)")
    print("  path                 Print the current directory")
    print("  say [TEXT ...]       Print text to the terminal")
    print("  info                 Display this command reference")
    print("  past                 Show the command history")
    print("  osinfo               Show the course/project identification")
    print("  export NAME[=VALUE]  Export a variable to child processes")
    print("  jobs                 Show active and completed background jobs")

    print(paint("\nCommand aliases", "1;38;5;141"))
    print("  list                 ls")
    print("  show                 cat")
    print("  copy                 cp")
    print("  move                 mv")
    print("  del                  rm")
    print("  newdir               mkdir")
    print("  newfile              touch")
    print("  Other executable programs available in PATH can also be launched.")

    print(paint("\nShell operators and variables", "1;38;5;141"))
    print("  > FILE               Redirect output (overwrite file)")
    print("  >> FILE              Redirect output (append to file)")
    print("  < FILE               Read command input from a file")
    print("  ->                   Connect commands with a pipeline")
    print("  &                    Run a command in the background")
    print("  NAME=value           Create or update a shell variable")
    print("  $NAME / ${NAME}      Expand a variable")
    print("  $?                   Last command's exit status")
    print("  $!                   PID of the last background command")
    print("  $(COMMAND)           Insert the output of a command")

    print(paint("\nExamples", "1;38;5;141"))
    print("  say Hello PyOsX > hello.txt")
    print("  show hello.txt -> wc -l")
    print("  sleep 5 &")
    print("  X=hello   then   say $X")
    print("  export X=hello")
    print("  false   then   say Previous status: $?")
    print("  ./code/pyosx examples/demo.pyosx   (from the project root)")

    print(paint("\nTips", "1;38;5;141"))
    print("  Use the Up/Down arrows for command history and Tab for completion.")
    print("  Press Ctrl+D or type 'quit' to leave the interactive shell.")


def run_builtin(args: list[str], state: ShellState) -> int | None:
    """Run a builtin. Return None when args[0] is not a builtin."""
    if not args:
        return 0

    name, rest = args[0], args[1:]

    if name == "go":
        destination = rest[0] if rest else os.environ.get("HOME", ".")
        if len(rest) > 1:
            print("pyosx: go: too many arguments", file=sys.stderr)
            return 2
        try:
            os.chdir(os.path.expanduser(destination))
            return 0
        except OSError as error:
            print(f"pyosx: go: {error}", file=sys.stderr)
            return 1

    if name == "quit":
        status = state.last_status
        if rest:
            try:
                status = int(rest[0]) % 256
            except ValueError:
                print("pyosx: quit: numeric status required", file=sys.stderr)
                return 2
        state.exit_requested = True
        state.exit_status = status
        return status

    if name == "path":
        print(os.getcwd())
        return 0

    if name == "say":
        print(" ".join(rest))
        return 0

    if name == "info":
        _show_help()
        return 0

    if name == "past":
        for number, command in enumerate(state.command_history, 1):
            print(f"{number:4d}  {command}")
        return 0

    if name == "osinfo":
        print("Systèmes d’Exploitation -- UIR/ESIN")
        return 0

    if name == "export":
        if not rest:
            environment = state.get_exported_environment()
            for key in sorted(state.exported_variables):
                print(f'{key}="{environment.get(key, "")}"')
            return 0
        for item in rest:
            if "=" in item:
                key, value = item.split("=", 1)
                try:
                    state.set_variable(key, value, export=True)
                except ValueError as error:
                    print(f"pyosx: export: {error}", file=sys.stderr)
                    return 1
            else:
                try:
                    state.export_variable(item)
                except ValueError as error:
                    print(f"pyosx: export: {error}", file=sys.stderr)
                    return 1
        return 0

    if name == "jobs":
        for pid, command in state.background_jobs.items():
            print(f"[{pid}] Running  {command}")
        for pid, command, status in state.completed_jobs:
            print(f"[{pid}] Done ({status})  {command}")
        return 0

    return None
