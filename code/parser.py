"""Small shell lexer/parser. Operators are recognized only outside quotes."""
from __future__ import annotations

from dataclasses import dataclass


class ParseError(ValueError):
    """Raised when a command line has invalid shell syntax."""


@dataclass(frozen=True)
class Word:
    value: str
    # Each pair is (text, should_expand). Single-quoted pieces are not expanded.
    parts: tuple[tuple[str, bool], ...]


@dataclass(frozen=True)
class Token:
    kind: str
    value: str = ""
    word: Word | None = None


@dataclass(frozen=True)
class Redirection:
    operator: str
    target: Word


@dataclass(frozen=True)
class Command:
    argv: tuple[Word, ...]
    redirections: tuple[Redirection, ...] = ()


@dataclass(frozen=True)
class ParsedLine:
    commands: tuple[Command, ...]
    background: bool = False


def tokenize(line: str) -> list[Token]:
    tokens: list[Token] = []
    parts: list[tuple[str, bool]] = []
    buffer: list[str] = []
    quote: str | None = None
    word_started = False
    expand_piece = True

    def flush_piece() -> None:
        nonlocal buffer
        if buffer:
            parts.append(("".join(buffer), expand_piece))
            buffer = []

    def flush_word() -> None:
        nonlocal parts, word_started
        flush_piece()
        if word_started:
            value = "".join(piece for piece, _ in parts)
            word = Word(value=value, parts=tuple(parts))
            tokens.append(Token("WORD", value, word))
            parts = []
            word_started = False

    i = 0
    while i < len(line):
        ch = line[i]
        if quote == "'":
            if ch == "'":
                flush_piece()
                quote = None
                expand_piece = True
            else:
                buffer.append(ch)
            word_started = True
            i += 1
            continue

        if quote == '"':
            if ch == '"':
                flush_piece()
                quote = None
                expand_piece = True
                i += 1
                continue
            if ch == "\\" and i + 1 < len(line) and line[i + 1] in '\\"$`':
                buffer.append(line[i + 1])
                word_started = True
                i += 2
                continue
            buffer.append(ch)
            word_started = True
            i += 1
            continue

        # Outside quotes.
        if ch in " \t\r\n":
            flush_word()
            i += 1
            continue
        if ch in "'\"":
            word_started = True
            quote = ch
            expand_piece = ch != "'"
            i += 1
            continue
        if ch == "\\":
            if i + 1 >= len(line):
                raise ParseError("trailing escape character")
            buffer.append(line[i + 1])
            word_started = True
            i += 2
            continue

        # A command substitution is one shell word even when its inner command
        # contains spaces or operators such as -> and >.
        if line.startswith("$(", i):
            start = i
            depth = 1
            inner_quote = None
            escaped = False
            j = i + 2
            while j < len(line):
                current = line[j]
                if escaped:
                    escaped = False
                elif current == "\\" and inner_quote != "'":
                    escaped = True
                elif inner_quote:
                    if current == inner_quote:
                        inner_quote = None
                elif current in "'\"":
                    inner_quote = current
                elif current == "(":
                    depth += 1
                elif current == ")":
                    depth -= 1
                    if depth == 0:
                        j += 1
                        break
                j += 1
            buffer.append(line[start:j])
            word_started = True
            i = j
            continue
        if ch == "`":
            end = line.find("`", i + 1)
            if end >= 0:
                buffer.append(line[i:end + 1])
                word_started = True
                i = end + 1
                continue

        operator = None
        if line.startswith("->", i):
            operator = "PIPE"
        elif line.startswith(">>", i):
            operator = "APPEND"
        elif ch == ">":
            operator = "OUT"
        elif ch == "<":
            operator = "IN"
        elif ch == "&":
            operator = "BACKGROUND"

        if operator:
            flush_word()
            token_value = {"PIPE": "->", "APPEND": ">>", "OUT": ">", "IN": "<", "BACKGROUND": "&"}[operator]
            tokens.append(Token(operator, token_value))
            i += len(token_value)
            continue

        buffer.append(ch)
        word_started = True
        i += 1

    if quote is not None:
        raise ParseError("unclosed quote")
    flush_word()
    return tokens


def parse_command(line: str) -> ParsedLine:
    tokens = tokenize(line)
    if not tokens:
        return ParsedLine(())

    background = False
    if tokens[-1].kind == "BACKGROUND":
        background = True
        tokens = tokens[:-1]
    if any(token.kind == "BACKGROUND" for token in tokens):
        raise ParseError("'&' is only valid at the end of a command")
    if not tokens:
        raise ParseError("background operator has no command")

    stages: list[list[Token]] = [[]]
    for token in tokens:
        if token.kind == "PIPE":
            if not stages[-1]:
                raise ParseError("empty command before or after '->'")
            stages.append([])
        else:
            stages[-1].append(token)
    if not stages[-1]:
        raise ParseError("empty command before or after '->'")

    commands: list[Command] = []
    for stage in stages:
        argv: list[Word] = []
        redirections: list[Redirection] = []
        i = 0
        while i < len(stage):
            token = stage[i]
            if token.kind in {"OUT", "APPEND", "IN"}:
                if i + 1 >= len(stage) or stage[i + 1].kind != "WORD":
                    raise ParseError(f"missing filename after {token.value}")
                target = stage[i + 1].word
                assert target is not None
                redirections.append(Redirection(token.value, target))
                i += 2
            elif token.kind == "WORD":
                assert token.word is not None
                argv.append(token.word)
                i += 1
            else:
                raise ParseError(f"unexpected operator {token.value}")
        if not argv:
            raise ParseError("redirection without a command")
        commands.append(Command(tuple(argv), tuple(redirections)))
    return ParsedLine(tuple(commands), background)


# A descriptive alias used by some tests and teaching material.
parse_line = parse_command
