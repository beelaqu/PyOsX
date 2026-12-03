"""Built-in commands executed by the shell process."""
from __future__ import annotations

import os
import shlex
from shell_state import ShellState

BUILTIN_NAMES = {"go", "quit", "path", "say", "info", "past", "osinfo", "export", "jobs"}


def run_builtin(args: list[str], state: ShellState) -> int | None:
    """Run a builtin. Return None when args[0] is not a builtin."""
    if not args:
        return 0
    name, rest = args[0], args[1:]

    if name == "go":
        destination = rest[0] if rest else os.environ.get("HOME", ".")
        if len(rest) > 1:
            print("pyosx: go: too many arguments", file=__import__("sys").stderr)
            return 2
        try:
            os.chdir(os.path.expanduser(destination))
            return 0
        except OSError as error:
            print(f"pyosx: go: {error}", file=__import__("sys").stderr)
            return 1

    if name == "quit":
        status = state.last_status
        if rest:
            try:
                status = int(rest[0]) % 256
            except ValueError:
                print("pyosx: quit: numeric status required", file=__import__("sys").stderr)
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
        print("PyOsX built-ins:")
        print("  go [DIR]   change directory")
        print("  quit [N]   leave PyOsX")
        print("  path       print current directory")
        print("  say [TEXT] print text")
        print("  info       show this help")
        print("  past       show command history")
        print("  osinfo     show course identification")
        print("  export V   export a shell variable")
        print("  jobs       list active background jobs")
        print("External aliases: list, show, copy, move, del, newdir, newfile")
        print("Pipeline operator: ->    Background operator: &")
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
            env = state.get_exported_environment()
            for key in sorted(state.exported_variables):
                print(f'{key}="{env.get(key, "")}"')
            return 0
        for item in rest:
            if "=" in item:
                key, value = item.split("=", 1)
                try:
                    state.set_variable(key, value, export=True)
                except ValueError as error:
                    print(f"pyosx: export: {error}", file=__import__("sys").stderr)
                    return 1
            else:
                try:
                    state.export_variable(item)
                except ValueError as error:
                    print(f"pyosx: export: {error}", file=__import__("sys").stderr)
                    return 1
        return 0

    if name == "jobs":
        for pid, command in state.background_jobs.items():
            print(f"[{pid}] Running  {command}")
        for pid, command, status in state.completed_jobs:
            print(f"[{pid}] Done ({status})  {command}")
        return 0

    return None
