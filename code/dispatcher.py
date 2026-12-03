"""Expand, classify, and route parsed commands to builtins or processes."""
from __future__ import annotations

import re
import sys
from dataclasses import replace

from expansion import expand_word
from executor import execute_external
from parser import ParseError, Word, parse_command
from pipelines import execute_pipeline
from redirections import ParentRedirection
from shell_builtins import run_builtin
from shell_state import ShellState

_ASSIGNMENT = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.DOTALL)


def execute_line(line: str, state: ShellState, command_runner=None) -> int:
    """Execute one source line and update state.last_status."""
    try:
        parsed = parse_command(line)
        if not parsed.commands:
            return state.last_status

        commands = []
        for command in parsed.commands:
            expanded_argv = [expand_word(word, state, command_runner) for word in command.argv]
            argv = tuple(Word(value, ((value, False),)) for value in expanded_argv)
            redirections = []
            for redirection in command.redirections:
                target_value = expand_word(redirection.target, state, command_runner)
                redirections.append(replace(
                    redirection,
                    target=Word(target_value, ((target_value, False),)),
                ))
            redirections = tuple(redirections)
            commands.append(replace(command, argv=argv, redirections=redirections))

        # A plain NAME=value line updates a shell variable and does not fork.
        if len(commands) == 1 and not parsed.background and not commands[0].redirections:
            values = [word.value for word in commands[0].argv]
            if values and all(_ASSIGNMENT.match(value) for value in values):
                for value in values:
                    match = _ASSIGNMENT.match(value)
                    assert match is not None
                    state.set_variable(match.group(1), match.group(2))
                state.last_status = 0
                return 0

        if parsed.background or len(commands) > 1:
            status = execute_pipeline(commands, state, parsed.background, line)
        else:
            command = commands[0]
            args = [word.value for word in command.argv]
            try:
                sys.stdout.flush()
                sys.stderr.flush()
                if args[0] in {"go", "quit", "path", "say", "info", "past", "osinfo", "export", "jobs"}:
                    if command.redirections:
                        with ParentRedirection(command.redirections):
                            status = run_builtin(args, state)
                    else:
                        status = run_builtin(args, state)
                else:
                    status = execute_external(args, state, command.redirections)
                sys.stdout.flush()
                sys.stderr.flush()
            except OSError as error:
                print(f"pyosx: redirection failed: {error}", file=sys.stderr)
                status = 1

        state.last_status = int(status or 0)
        return state.last_status
    except ParseError as error:
        print(f"pyosx: syntax error: {error}", file=sys.stderr)
        state.last_status = 2
        return 2
    except (OSError, ValueError) as error:
        print(f"pyosx: {error}", file=sys.stderr)
        state.last_status = 1
        return 1
