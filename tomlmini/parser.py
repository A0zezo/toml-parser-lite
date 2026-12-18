"""A TOML subset parser: tables, dotted keys, strings, numbers, booleans, arrays and inline tables.

Not the full specification. What is here follows the rules that matter for config files: keys are
unique, tables nest, arrays may hold mixed scalars, and inline tables stay on one line. Anything
outside the subset raises TOMLError rather than being guessed at.
"""
from __future__ import annotations

import re

_BARE_KEY = re.compile(r"[A-Za-z0-9_-]+")
_INT = re.compile(r"[+-]?\d+")
_FLOAT = re.compile(r"[+-]?\d+\.\d+([eE][+-]?\d+)?")
_ESCAPES = {'"': '"', "\\": "\\", "n": "\n", "t": "\t", "r": "\r"}


class TOMLError(ValueError):
    pass


def _strip_comment(line: str) -> str:
    """Remove a # comment, but not one inside a quoted string."""
    in_string = False
    escaped = False
    for index, char in enumerate(line):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char == "#":
            return line[:index]
    return line


class _ValueParser:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def parse(self):
        value = self._value()
        self._skip_space()
        if self.pos != len(self.text):
            raise TOMLError(f"unexpected trailing text {self.text[self.pos:]!r}")
        return value

    def _skip_space(self):
        while self.pos < len(self.text) and self.text[self.pos] in " \t":
            self.pos += 1

    def _value(self):
        self._skip_space()
        if self.pos >= len(self.text):
            raise TOMLError("missing value")
        char = self.text[self.pos]
        if char == '"':
            return self._string()
        if char == "[":
            return self._array()
        if char == "{":
            return self._inline_table()
        if self.text.startswith("true", self.pos):
            self.pos += 4
            return True
        if self.text.startswith("false", self.pos):
            self.pos += 5
            return False
        match = _FLOAT.match(self.text, self.pos)
        if match:
            self.pos = match.end()
            return float(match.group(0))
        match = _INT.match(self.text, self.pos)
        if match:
            self.pos = match.end()
            return int(match.group(0))
        raise TOMLError(f"cannot read a value at {self.text[self.pos:]!r}")

    def _string(self):
        self.pos += 1
        out = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == "\\":
                self.pos += 1
                if self.pos >= len(self.text):
                    raise TOMLError("string ends with a backslash")
                escape = self.text[self.pos]
                if escape not in _ESCAPES:
                    raise TOMLError(f"unsupported escape \\{escape}")
                out.append(_ESCAPES[escape])
                self.pos += 1
            elif char == '"':
                self.pos += 1
                return "".join(out)
            else:
                out.append(char)
                self.pos += 1
        raise TOMLError("unterminated string")

    def _array(self):
        self.pos += 1
        items = []
        while True:
            self._skip_space()
            if self.pos >= len(self.text):
                raise TOMLError("unterminated array")
            if self.text[self.pos] == "]":
                self.pos += 1
                return items
            items.append(self._value())
            self._skip_space()
            if self.pos < len(self.text) and self.text[self.pos] == ",":
                self.pos += 1
            elif self.pos < len(self.text) and self.text[self.pos] == "]":
                continue
            else:
                raise TOMLError("expected , or ] in array")

    def _inline_table(self):
        self.pos += 1
        table = {}
        while True:
            self._skip_space()
            if self.pos >= len(self.text):
                raise TOMLError("unterminated inline table")
            if self.text[self.pos] == "}":
                self.pos += 1
                return table
            match = _BARE_KEY.match(self.text, self.pos)
            if not match:
                raise TOMLError("expected a key in the inline table")
            key = match.group(0)
            self.pos = match.end()
            self._skip_space()
            if self.pos >= len(self.text) or self.text[self.pos] != "=":
                raise TOMLError("expected = after a key")
            self.pos += 1
            if key in table:
                raise TOMLError(f"duplicate key {key!r} in an inline table")
            table[key] = self._value()
            self._skip_space()
            if self.pos < len(self.text) and self.text[self.pos] == ",":
                self.pos += 1


def _split_key(text: str):
    parts = []
    for chunk in text.split("."):
        chunk = chunk.strip()
        if not chunk:
            raise TOMLError("empty key")
        if chunk.startswith('"') and chunk.endswith('"') and len(chunk) >= 2:
            parts.append(_ValueParser(chunk).parse())
        elif _BARE_KEY.fullmatch(chunk):
            parts.append(chunk)
        else:
            raise TOMLError(f"invalid key {chunk!r}")
    return parts


def loads(text: str):
    if not isinstance(text, str):
        raise TypeError("TOML input must be a string")
    root: dict = {}
    current = root
    for number, raw_line in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw_line).strip()
        if not line:
            continue
        if line.startswith("["):
            if not line.endswith("]"):
                raise TOMLError(f"line {number}: unterminated table header")
            path = _split_key(line[1:-1])
            current = root
            for part in path:
                existing = current.get(part)
                if existing is None:
                    existing = {}
                    current[part] = existing
                elif not isinstance(existing, dict):
                    raise TOMLError(f"line {number}: {part!r} is already a value, not a table")
                current = existing
            continue
        if "=" not in line:
            raise TOMLError(f"line {number}: expected key = value")
        key_text, value_text = line.split("=", 1)
        path = _split_key(key_text)
        target = current
        for part in path[:-1]:
            existing = target.get(part)
            if existing is None:
                existing = {}
                target[part] = existing
            elif not isinstance(existing, dict):
                raise TOMLError(f"line {number}: {part!r} is already a value")
            target = existing
        if path[-1] in target:
            raise TOMLError(f"line {number}: duplicate key {path[-1]!r}")
        target[path[-1]] = _ValueParser(value_text.strip()).parse()
    return root
