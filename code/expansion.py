"""Variable and command substitution for words produced by parser.py."""
from __future__ import annotations

import re
from collections.abc import Callable
from parser import Word
from shell_state import ShellState

_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)|\$([?!])")


def _command_substitutions(text: str, runner: Callable[[str], str] | None) -> str:
    if runner is None:
        return text

    # Backtick form: `command`. Escaped backticks are left literal.
    result: list[str] = []
    i = 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text) and text[i + 1] == "`":
            result.append("`")
            i += 2
        elif text[i] == "`":
            end = i + 1
            while end < len(text) and text[end] != "`":
                end += 1
            if end >= len(text):
                result.append(text[i:])
                break
            result.append(runner(text[i + 1:end]).rstrip("\n"))
            i = end + 1
        else:
            result.append(text[i])
            i += 1
    text = "".join(result)

    # $(...) form, including nested parentheses.
    result = []
    i = 0
    while i < len(text):
        if text.startswith("$(", i):
            start = i + 2
            depth = 1
            quote: str | None = None
            escaped = False
            j = start
            while j < len(text):
                ch = text[j]
                if escaped:
                    escaped = False
                elif ch == "\\" and quote != "'":
                    escaped = True
                elif quote:
                    if ch == quote:
                        quote = None
                elif ch in "'\"":
                    quote = ch
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if depth == 0:
                result.append(runner(text[start:j]).rstrip("\n"))
                i = j + 1
                continue
        result.append(text[i])
        i += 1
    return "".join(result)


def expand_text(
    text: str,
    state: ShellState,
    command_runner: Callable[[str], str] | None = None,
) -> str:
    text = _command_substitutions(text, command_runner)

    def replace(match: re.Match[str]) -> str:
        name = match.group(1) or match.group(2) or match.group(3)
        return state.get_variable(name, "")

    return _VARIABLE.sub(replace, text)


def expand_word(
    word: Word,
    state: ShellState,
    command_runner: Callable[[str], str] | None = None,
) -> str:
    expanded: list[str] = []
    for value, should_expand in word.parts:
        expanded.append(expand_text(value, state, command_runner) if should_expand else value)
    return "".join(expanded)
