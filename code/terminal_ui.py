"""Terminal presentation helpers for the PyOsX interactive shell."""
from __future__ import annotations

import os
import sys
from typing import TextIO


RESET = "\033[0m"


def color_supported(stream: TextIO | None = None) -> bool:
    """Return True when ANSI colors are appropriate for the output stream."""
    output = stream if stream is not None else sys.stdout

    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("TERM", "") == "dumb":
        return False

    try:
        return bool(output.isatty())
    except (AttributeError, OSError):
        return False


def paint(text: str, ansi_code: str, stream: TextIO | None = None) -> str:
    """Wrap text in an ANSI style only when the target is a real terminal."""
    if not color_supported(stream):
        return text
    return f"\033[{ansi_code}m{text}{RESET}"


def build_prompt(stream: TextIO | None = None) -> str:
    """Build the colored PyOsX prompt, falling back to plain text."""
    if not color_supported(stream):
        return "pyosx> "

    name = paint("pyosx", "1;38;5;45", stream)
    marker = paint(">", "1;38;5;141", stream)
    return f"{name}{marker} "


def is_interactive() -> bool:
    """Return True when commands are being read from an interactive terminal."""
    try:
        return bool(sys.stdin.isatty())
    except (AttributeError, OSError):
        return False


def print_welcome(stream: TextIO | None = None) -> None:
    """Display the PyOsX welcome banner."""
    output = stream if stream is not None else sys.stdout
    logo_lines = (
        " ██████╗ ██╗   ██╗ ██████╗ ███████╗██╗  ██╗",
        " ██╔══██╗╚██╗ ██╔╝██╔═══██╗██╔════╝╚██╗██╔╝",
        " ██████╔╝ ╚████╔╝ ██║   ██║███████╗ ╚███╔╝",
        " ██╔═══╝   ╚██╔╝  ██║   ██║╚════██║ ██╔██╗",
        " ██║        ██║   ╚██████╔╝███████║██╔╝ ██╗",
        " ╚═╝        ╚═╝    ╚═════╝ ╚══════╝╚═╝  ╚═╝",
    )

    print(file=output)
    for line in logo_lines:
        print(paint(line, "1;38;5;160", output), file=output)
    print(
        paint("  PyOsX  ", "1;38;5;141", output)
        + paint("| Operating Systems Mini Shell", "1;37", output),
        file=output,
    )
    print(paint("  UIR / ESIN  ·  type 'info' to see available commands", "38;5;244", output), file=output)
    print(file=output)


def print_goodbye(stream: TextIO | None = None) -> None:
    """Display a short message when the interactive shell closes."""
    output = stream if stream is not None else sys.stdout
    print(file=output)
    print(paint("  Thanks for using PyOsX!", "1;38;5;45", output), file=output)
    print(paint("  Session closed. See you next time.", "38;5;244", output), file=output)
    print(file=output)
