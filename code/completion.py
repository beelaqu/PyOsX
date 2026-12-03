"""Readline tab completion for commands and filesystem paths."""
from __future__ import annotations

import os
import shutil
from shell_builtins import BUILTIN_NAMES
from aliases import ALIASES


def _command_candidates() -> list[str]:
    candidates = set(BUILTIN_NAMES) | set(ALIASES)
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if not directory:
            continue
        try:
            for name in os.listdir(directory):
                full = os.path.join(directory, name)
                if os.path.isfile(full) and os.access(full, os.X_OK):
                    candidates.add(name)
        except OSError:
            continue
    return sorted(candidates)


def complete(text: str, state: int):
    import readline
    line = readline.get_line_buffer()
    begin = readline.get_begidx()
    if begin == 0:
        matches = [name for name in _command_candidates() if name.startswith(text)]
    else:
        expanded = os.path.expanduser(text)
        directory, prefix = os.path.split(expanded)
        search_dir = directory or "."
        try:
            names = os.listdir(search_dir)
        except OSError:
            names = []
        matches = []
        for name in names:
            if name.startswith(prefix):
                candidate = os.path.join(directory, name) if directory else name
                if os.path.isdir(os.path.join(search_dir, name)):
                    candidate += "/"
                matches.append(candidate)
        matches.sort()
    return matches[state] if state < len(matches) else None


def install_completion() -> None:
    try:
        import readline
        readline.set_completer(complete)
        readline.parse_and_bind("tab: complete")
    except ImportError:
        pass
