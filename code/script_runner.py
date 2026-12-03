"""Run script files with a small documented if/for/while block syntax."""
from __future__ import annotations

import re
import shlex
from expansion import expand_text
from shell_state import ShellState


class ScriptSyntaxError(ValueError):
    pass


def _parse_sequence(lines: list[str], index: int = 0, stops: set[str] | None = None):
    stops = stops or set()
    nodes: list[tuple] = []
    while index < len(lines):
        raw = lines[index].strip()
        if not raw or raw.startswith("#"):
            index += 1
            continue
        if raw in stops:
            return nodes, index, raw

        if raw.startswith("if "):
            condition = raw[3:].strip()
            index += 1
            if index < len(lines) and lines[index].strip() == "then":
                index += 1
            then_body, index, marker = _parse_sequence(lines, index, {"else", "fi"})
            else_body = []
            if marker == "else":
                index += 1
                else_body, index, marker = _parse_sequence(lines, index, {"fi"})
            if marker != "fi":
                raise ScriptSyntaxError("if block is missing 'fi'")
            index += 1
            nodes.append(("if", condition, then_body, else_body))
            continue

        for kind, opener, closer in (("for", r"for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+(.+)", "done"),
                                     ("while", r"while\s+(.+)", "done")):
            match = re.fullmatch(opener, raw)
            if match:
                if kind == "for":
                    variable, values = match.groups()
                else:
                    variable, values = "", match.group(1)
                index += 1
                if index < len(lines) and lines[index].strip() == "do":
                    index += 1
                body, index, marker = _parse_sequence(lines, index, {closer})
                if marker != closer:
                    raise ScriptSyntaxError(f"{kind} block is missing '{closer}'")
                index += 1
                nodes.append((kind, variable, values, body))
                break
        else:
            nodes.append(("command", raw))
            index += 1
            continue
        continue

    return nodes, index, None


def run_script_lines(lines: list[str], execute_line, state: ShellState, command_runner=None) -> int:
    nodes, index, marker = _parse_sequence(lines)
    if marker is not None:
        raise ScriptSyntaxError(f"unexpected block terminator: {marker}")

    def run_nodes(items) -> int:
        status = state.last_status
        for node in items:
            if state.exit_requested:
                break
            kind = node[0]
            if kind == "command":
                status = execute_line(node[1], record_history=False)
            elif kind == "if":
                condition_status = execute_line(node[1], record_history=False)
                status = run_nodes(node[2] if condition_status == 0 else node[3])
            elif kind == "for":
                variable, values, body = node[1], node[2], node[3]
                expanded = expand_text(values, state, command_runner)
                for value in shlex.split(expanded):
                    state.set_variable(variable, value)
                    status = run_nodes(body)
                    if state.exit_requested:
                        break
            elif kind == "while":
                condition, body = node[2], node[3]
                iterations = 0
                while not state.exit_requested and execute_line(condition, record_history=False) == 0:
                    status = run_nodes(body)
                    iterations += 1
                    if iterations >= 10000:
                        print("pyosx: while loop stopped after 10000 iterations")
                        status = 1
                        break
            state.last_status = int(status or 0)
        return state.last_status

    return run_nodes(nodes)


def run_script_file(path: str, execute_line, state: ShellState, command_runner=None) -> int:
    try:
        with open(path, "r", encoding="utf-8") as script:
            lines = script.readlines()
    except OSError as error:
        print(f"pyosx: cannot read script {path!r}: {error}")
        return 1
    try:
        return run_script_lines(lines, execute_line, state, command_runner)
    except ScriptSyntaxError as error:
        print(f"pyosx: script syntax error: {error}")
        return 2
