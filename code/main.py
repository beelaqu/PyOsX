"""Program entry point for PyOsX."""
from __future__ import annotations

import sys
from shell import PyOsXShell


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    shell = PyOsXShell()
    if len(argv) > 1:
        print("Usage: pyosx [script-file]", file=sys.stderr)
        return 2
    if argv:
        return shell.run_script(argv[0])
    return shell.run_interactive()


if __name__ == "__main__":
    raise SystemExit(main())
