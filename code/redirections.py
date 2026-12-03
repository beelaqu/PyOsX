"""File-descriptor redirection helpers."""
from __future__ import annotations

import os
from parser import Redirection


def apply_redirections(redirections: tuple[Redirection, ...] | list[Redirection]) -> None:
    """Apply redirects in the current process; call in a child or restore afterward."""
    for redirection in redirections:
        filename = redirection.target.value
        if redirection.operator == ">":
            fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
            target_fd = 1
        elif redirection.operator == ">>":
            fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
            target_fd = 1
        elif redirection.operator == "<":
            fd = os.open(filename, os.O_RDONLY)
            target_fd = 0
        else:
            raise ValueError(f"unsupported redirection: {redirection.operator}")
        try:
            os.dup2(fd, target_fd)
        finally:
            if fd != target_fd:
                os.close(fd)


class ParentRedirection:
    """Context manager that redirects the shell temporarily and restores descriptors."""
    def __init__(self, redirections):
        self.redirections = redirections
        self.saved: dict[int, int] = {}

    def __enter__(self):
        for redirection in self.redirections:
            target_fd = 0 if redirection.operator == "<" else 1
            if target_fd not in self.saved:
                self.saved[target_fd] = os.dup(target_fd)
        try:
            apply_redirections(self.redirections)
        except BaseException:
            # __exit__ is not called when __enter__ fails, so restore here.
            for target_fd, saved_fd in self.saved.items():
                try:
                    os.dup2(saved_fd, target_fd)
                finally:
                    os.close(saved_fd)
            self.saved.clear()
            raise
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            # Flush Python's buffered streams while they still point at the target.
            try:
                import sys
                sys.stdout.flush()
                sys.stderr.flush()
            except (OSError, ValueError):
                pass
            for target_fd, saved_fd in self.saved.items():
                os.dup2(saved_fd, target_fd)
                os.close(saved_fd)
        finally:
            self.saved.clear()
        return False
