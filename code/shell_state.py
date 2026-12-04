"""Shared state owned by the PyOsX shell process."""
from __future__ import annotations

from dataclasses import dataclass, field
import os


@dataclass
class ShellState:
    """Store shell variables, process information, and execution state."""

    variables: dict[str, str] = field(default_factory=dict)
    exported_variables: set[str] = field(default_factory=set)
    last_status: int = 0
    last_background_pid: int = 0
    command_history: list[str] = field(default_factory=list)
    background_jobs: dict[int, str] = field(default_factory=dict)
    completed_jobs: list[tuple[int, str, int]] = field(default_factory=list)
    exit_requested: bool = False
    exit_status: int = 0

    @property
    def running(self) -> bool:
        """Return True while the shell should continue running."""
        return not self.exit_requested

    @running.setter
    def running(self, value: bool) -> None:
        """Set whether the shell should continue running."""
        self.exit_requested = not bool(value)

    def set_variable(self, name: str, value: str, export: bool = False) -> None:
        """Create or update a shell variable."""
        if not name or not (name[0].isalpha() or name[0] == "_"):
            raise ValueError(f"invalid variable name: {name!r}")
        if not all(ch.isalnum() or ch == "_" for ch in name):
            raise ValueError(f"invalid variable name: {name!r}")
        self.variables[name] = str(value)
        if export:
            self.exported_variables.add(name)

    def get_variable(self, name: str, default: str = "") -> str:
        """Retrieve a shell or special variable."""
        if name == "?":
            return str(self.last_status)
        if name == "!":
            return str(self.last_background_pid) if self.last_background_pid else ""
        if name in self.variables:
            return self.variables[name]
        return os.environ.get(name, default)

    def export_variable(self, name: str) -> None:
        """Mark a variable for export to child processes."""
        if not name or not (name[0].isalpha() or name[0] == "_") or not all(
            ch.isalnum() or ch == "_" for ch in name
        ):
            raise ValueError(f"invalid variable name: {name!r}")
        if name not in self.variables and name not in os.environ:
            self.variables[name] = ""
        self.exported_variables.add(name)

    def get_exported_environment(self) -> dict[str, str]:
        """Build the environment inherited by external commands."""
        environment = dict(os.environ)
        for name in self.exported_variables:
            if name in self.variables:
                environment[name] = self.variables[name]
        return environment

    def register_background_job(self, pid: int, command: str) -> None:
        """Register a background process and remember its PID."""
        self.background_jobs[pid] = command
        self.last_background_pid = pid

    def remove_background_job(self, pid: int) -> str | None:
        """Remove a background process and return its command."""
        return self.background_jobs.pop(pid, None)
