"""Minimal YAML subset reader (Python 3 standard library only).

Supports the subset used by this project's data files:
  * block mappings (``key: value``) and block sequences (``- item``), nested by
    space indentation; a sequence may sit at the same indent as its parent key
  * scalars: plain, "double-quoted" (with \\ escapes), 'single-quoted'
  * flow sequences of scalars on one line: ``[a, "b", c]``
  * comments (``#`` at line start or after whitespace, outside quotes)
Plain scalars ``true``/``false``, ``null``/``~`` and integers are converted.

Anything else (block scalars ``|``/``>``, anchors, tags, flow mappings,
multi-line plain scalars, tabs) raises ``YamlError`` with the line number,
so unsupported syntax fails loudly instead of being misread.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

__all__ = ["YamlError", "load", "load_file"]

_INT_RE = re.compile(r"^[-+]?\d+$")
_KEY_RE = re.compile(r'^("(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'|[^\s"\'#\-\[\]{}][^:]*?|-[^\s:][^:]*?)\s*:(?:\s+(.*)|)$')


class YamlError(ValueError):
    """Raised for malformed or unsupported YAML."""


Line = Tuple[int, int, str]  # (line number, indent, content without indent/comment)


def _strip_comment(text: str, lineno: int) -> str:
    quote = None
    i = 0
    while i < len(text):
        c = text[i]
        if quote == '"':
            if c == "\\":
                i += 1
            elif c == '"':
                quote = None
        elif quote == "'":
            if c == "'":
                quote = None
        elif c in "\"'" and (i == 0 or text[i - 1] in " \t:[,-"):
            quote = c
        elif c == "#" and (i == 0 or text[i - 1] in " \t"):
            return text[:i].rstrip()
        i += 1
    if quote:
        raise YamlError(f"line {lineno}: unterminated quoted string")
    return text.rstrip()


def _lines(text: str) -> List[Line]:
    out: List[Line] = []
    for n, raw in enumerate(text.splitlines(), 1):
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise YamlError(f"line {n}: tabs are not allowed for indentation")
        body = _strip_comment(raw.lstrip(" "), n)
        if body in ("---", "..."):
            continue
        if body:
            out.append((n, len(raw) - len(raw.lstrip(" ")), body))
    return out


def _scalar(text: str, lineno: int) -> Any:
    text = text.strip()
    if not text:
        return None
    c = text[0]
    if c == '"':
        if len(text) < 2 or not text.endswith('"'):
            raise YamlError(f"line {lineno}: bad double-quoted string")
        body, out, i = text[1:-1], [], 0
        esc = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "/": "/"}
        while i < len(body):
            if body[i] == "\\":
                if i + 1 >= len(body) or body[i + 1] not in esc:
                    raise YamlError(f"line {lineno}: unsupported escape in string")
                out.append(esc[body[i + 1]])
                i += 2
            elif body[i] == '"':
                raise YamlError(f"line {lineno}: unescaped quote inside string")
            else:
                out.append(body[i])
                i += 1
        return "".join(out)
    if c == "'":
        if len(text) < 2 or not text.endswith("'"):
            raise YamlError(f"line {lineno}: bad single-quoted string")
        return text[1:-1].replace("''", "'")
    if c == "[":
        if not text.endswith("]"):
            raise YamlError(f"line {lineno}: flow sequence must close on the same line")
        inner = text[1:-1].strip()
        return [_scalar(p, lineno) for p in _split_flow(inner, lineno)] if inner else []
    if c in "|>&*!{%@`":
        raise YamlError(f"line {lineno}: unsupported YAML syntax {c!r}")
    if ": " in text or text.endswith(":"):
        raise YamlError(f"line {lineno}: ':' in plain scalar; quote the value")
    if text in ("true", "True"):
        return True
    if text in ("false", "False"):
        return False
    if text in ("null", "~"):
        return None
    if _INT_RE.match(text):
        return int(text)
    return text


def _split_flow(inner: str, lineno: int) -> List[str]:
    parts, cur, quote = [], [], None
    for c in inner:
        if quote:
            cur.append(c)
            if c == quote:
                quote = None
        elif c in "\"'":
            quote = c
            cur.append(c)
        elif c in "[]{}":
            raise YamlError(f"line {lineno}: nested flow collections are not supported")
        elif c == ",":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
    parts.append("".join(cur))
    return parts


def _block(lines: List[Line], i: int, indent: int) -> Tuple[Any, int]:
    lineno, ind, content = lines[i]
    if content == "-" or content.startswith("- "):
        return _seq(lines, i, ind)
    return _map(lines, i, ind)


def _seq(lines: List[Line], i: int, indent: int) -> Tuple[List[Any], int]:
    items: List[Any] = []
    while i < len(lines):
        lineno, ind, content = lines[i]
        if ind < indent:
            break
        if ind > indent:
            raise YamlError(f"line {lineno}: unexpected indentation")
        if not (content == "-" or content.startswith("- ")):
            break
        rest = content[1:].lstrip(" ")
        if not rest:  # "-" alone: nested block on following lines
            if i + 1 < len(lines) and lines[i + 1][1] > indent:
                val, i = _block(lines, i + 1, lines[i + 1][1])
            else:
                val, i = None, i + 1
        elif _KEY_RE.match(rest):
            # "- key: value" starts a mapping whose keys align with `key`
            sub_indent = ind + (len(content) - len(rest))
            lines[i] = (lineno, sub_indent, rest)
            val, i = _map(lines, i, sub_indent)
        else:
            val, i = _scalar(rest, lineno), i + 1
        items.append(val)
    return items, i


def _map(lines: List[Line], i: int, indent: int) -> Tuple[Dict[str, Any], int]:
    result: Dict[str, Any] = {}
    while i < len(lines):
        lineno, ind, content = lines[i]
        if ind < indent:
            break
        if ind > indent:
            raise YamlError(f"line {lineno}: unexpected indentation")
        if content == "-" or content.startswith("- "):
            break
        m = _KEY_RE.match(content)
        if not m:
            raise YamlError(f"line {lineno}: expected 'key: value'")
        key = _scalar(m.group(1), lineno) if m.group(1)[0] in "\"'" else m.group(1).strip()
        if key in result:
            raise YamlError(f"line {lineno}: duplicate key {key!r}")
        value = m.group(2)
        i += 1
        if value is None or value.strip() == "":
            nxt = lines[i] if i < len(lines) else None
            if nxt and (nxt[1] > indent or (nxt[1] == indent and
                                            (nxt[2] == "-" or nxt[2].startswith("- ")))):
                result[key], i = _block(lines, i, nxt[1])
            else:
                result[key] = None
        else:
            if i < len(lines) and lines[i][1] > indent:
                raise YamlError(f"line {lines[i][0]}: multi-line plain scalars are not supported")
            result[key] = _scalar(value, lineno)
    return result, i


def load(text: str) -> Any:
    """Parse YAML text (supported subset) into dicts, lists and scalars."""
    lines = _lines(text)
    if not lines:
        return None
    value, i = _block(lines, 0, lines[0][1])
    if i != len(lines):
        raise YamlError(f"line {lines[i][0]}: unexpected content")
    return value


def load_file(path: "str | Path") -> Any:
    """Parse a UTF-8 YAML file."""
    return load(Path(path).read_text(encoding="utf-8"))
