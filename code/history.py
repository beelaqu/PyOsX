"""Persistent command-history helpers."""
from __future__ import annotations

import os

HISTORY_PATH = os.path.expanduser("~/.opsh_history")


def load_history(path: str = HISTORY_PATH) -> None:
    try:
        import readline
        readline.read_history_file(path)
    except (ImportError, FileNotFoundError, OSError):
        pass


def save_history(path: str = HISTORY_PATH) -> None:
    try:
        import readline
        readline.write_history_file(path)
    except (ImportError, OSError):
        pass
