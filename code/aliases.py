"""Required external-command aliases for the PyOsX assignment."""
ALIASES = {
    "list": "ls",
    "show": "cat",
    "copy": "cp",
    "move": "mv",
    "del": "rm",
    "newdir": "mkdir",
    "newfile": "touch",
}


def resolve_alias(args: list[str]) -> list[str]:
    if not args:
        return []
    resolved = list(args)
    resolved[0] = ALIASES.get(resolved[0], resolved[0])
    return resolved
