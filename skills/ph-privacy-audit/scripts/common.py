"""Shared helpers for the scan scripts: file walking, identifier
normalization, regex compilation, snippet masking and JSON output.

Standard library only. No network access.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Iterator

from miniyaml import load_file

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "references"

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", "vendor",
    ".venv", "venv", "env", "__pycache__", ".tox", ".mypy_cache",
    ".pytest_cache", "dist", "build", "out", "target", ".gradle", ".idea",
    ".vscode", ".next", ".nuxt", ".expo", "Pods", "coverage", ".cache",
    "ph-compliance-report",
}
LOCKFILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
    "Pipfile.lock", "composer.lock", "Gemfile.lock", "Cargo.lock",
    "gradle.lockfile", "bun.lockb", "uv.lock",
}
TEXT_EXTS = {
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte",
    ".java", ".kt", ".kts", ".swift", ".m", ".go", ".rb", ".php", ".cs",
    ".dart", ".html", ".htm", ".xml", ".json", ".yaml", ".yml", ".toml",
    ".sql", ".prisma", ".gradle", ".properties", ".md", ".mdx", ".txt",
    ".plist", ".graphql", ".gql", ".cfg", ".ini", ".conf", ".sh", ".erb",
    ".ejs", ".hbs", ".jinja", ".j2", ".twig", ".blade", ".in",
}
TEXT_NAMES = {"Pipfile"}
MAX_FILE_BYTES = 1_000_000
MAX_LINE_CHARS = 2000  # shortcut: longer lines (minified code) are skipped, not scanned

TEST_PATH_RE = re.compile(r"(^|/)(tests?|__tests__|spec|specs|fixtures?|__mocks__|androidTest|testFixtures)(/|$)|[._-](test|spec)\.\w+$")

HASH_COMMENT = {".py", ".rb", ".sh", ".yaml", ".yml", ".toml", ".properties",
                ".cfg", ".ini", ".conf"}
SLASH_COMMENT = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".java", ".kt",
                 ".kts", ".swift", ".m", ".go", ".php", ".cs", ".dart",
                 ".gradle", ".prisma", ".graphql", ".gql"}
MARKUP_COMMENT = {".html", ".htm", ".xml", ".vue", ".svelte", ".plist"}


def walk(root: str | Path) -> Iterator[tuple[str, Path]]:
    """Yield (relative posix path, absolute Path) for scannable text files."""
    root = Path(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if name in LOCKFILES or name.startswith(".env") or name.endswith(".min.js"):
                continue
            if (path.suffix.lower() not in TEXT_EXTS and name not in TEXT_NAMES) or path.is_symlink():
                continue
            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            yield path.relative_to(root).as_posix(), path


def read_lines(path: str | Path) -> list[str]:
    """Return the file's lines, or [] for binary or unreadable files."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return []
    if b"\0" in data[:8192]:
        return []
    return data.decode("utf-8", errors="replace").splitlines()


def load_ref(rel: str) -> Any:
    return load_file(REFERENCES / rel)


def is_test_path(rel: str) -> bool:
    return bool(TEST_PATH_RE.search(rel))


def is_comment(rel: str, line: str) -> bool:
    s = line.lstrip()
    ext = Path(rel).suffix.lower()
    if ext in HASH_COMMENT:
        return s.startswith("#")
    if ext in SLASH_COMMENT:
        return s.startswith(("//", "/*", "*"))
    if ext in MARKUP_COMMENT:
        return s.startswith("<!--")
    return False


def iter_code_lines(rel: str, lines: list[str]) -> Iterator[tuple[int, str]]:
    """Yield (1-based line_no, line) skipping blank lines, long lines, and comments."""
    ext = Path(rel).suffix.lower()
    in_block: str | None = None
    for no, line in enumerate(lines, 1):
        if in_block is not None:
            if in_block in line:
                after = line.split(in_block, 1)[1]
                in_block = None
                if after.strip() and len(line) <= MAX_LINE_CHARS and not is_comment(rel, after):
                    yield no, after
            continue
        s = line.lstrip()
        if not s or len(line) > MAX_LINE_CHARS:
            continue
        if ext in SLASH_COMMENT and s.startswith("/*"):
            if "*/" in s[2:]:
                after = s[2:].split("*/", 1)[1]
                if after.strip() and not is_comment(rel, after):
                    yield no, after
            else:
                in_block = "*/"
            continue
        if ext in MARKUP_COMMENT and s.startswith("<!--"):
            if "-->" in s[4:]:
                after = s[4:].split("-->", 1)[1]
                if after.strip() and not is_comment(rel, after):
                    yield no, after
            else:
                in_block = "-->"
            continue
        if is_comment(rel, line):
            continue
        yield no, line


def line_count(repo: Path, rel: str, cache: dict[str, int | None]) -> int | None:
    """Number of lines in repo/rel, or None if it is not a file inside repo."""
    if rel not in cache:
        path = (repo / rel).resolve()
        try:
            path.relative_to(repo.resolve())
            cache[rel] = len(path.read_text(encoding="utf-8", errors="replace").splitlines()) if path.is_file() else None
        except (ValueError, OSError):
            cache[rel] = None
    return cache[rel]


_CAMEL1 = re.compile(r"([a-z0-9])([A-Z])")
_CAMEL2 = re.compile(r"([A-Z]+)([A-Z][a-z])")
_SEP = re.compile(r"[^A-Za-z0-9]+")


def normalize(name: str) -> str:
    """userEmail, user-email, USER_EMAIL, "User email" -> user_email."""
    name = _CAMEL2.sub(r"\1_\2", _CAMEL1.sub(r"\1_\2", name))
    return _SEP.sub("_", name).strip("_").lower()


_IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_$-]*")
_SHORT_STRING = re.compile(r"[\"'`]([^\"'`\n]{1,40})[\"'`]")


def names_in(line: str) -> set[str]:
    """Normalized identifiers and short string literals on a line."""
    names = {normalize(m.group(0).rstrip("-")) for m in _IDENT.finditer(line)}
    names.update(normalize(m.group(1)) for m in _SHORT_STRING.finditer(line))
    names.discard("")
    return names


def compile_any(patterns: list[str] | None, flags: int = re.I) -> re.Pattern[str] | None:
    """One regex matching any pattern, or None for an empty list."""
    if not patterns:
        return None
    return re.compile("|".join(f"(?:{p})" for p in patterns), flags)


def compile_required(patterns: list[str], flags: int = re.I) -> re.Pattern[str]:
    """Like compile_any, for pattern lists that are never empty."""
    rx = compile_any(patterns, flags)
    if rx is None:
        raise ValueError("empty pattern list")
    return rx


def compile_tokens(patterns: list[str] | None) -> re.Pattern[str] | None:
    """Regex that must cover whole `_`-separated tokens of a normalized name."""
    if not patterns:
        return None
    return re.compile("(?<![a-z0-9])(?:" + "|".join(f"(?:{p})" for p in patterns) + ")(?![a-z0-9])", re.I)


def compile_exact(patterns: list[str] | None) -> re.Pattern[str] | None:
    if not patterns:
        return None
    return re.compile("^(?:" + "|".join(f"(?:{p})" for p in patterns) + ")$", re.I)


_QUOTED = re.compile(r"([\"'`])[^\"'`]{4,}\1")
_LONG_DIGITS = re.compile(r"\d(?:[\d\s-]{5,})\d")


def mask_digits(text: str) -> str:
    """Hide all but the last 2 digits of runs of 7+ digits (phone, ID numbers)."""
    def repl(m: re.Match[str]) -> str:
        s = m.group(0)
        if sum(c.isdigit() for c in s) < 7:
            return s
        keep = 2
        out = []
        for c in reversed(s):
            if c.isdigit():
                out.append(c if keep > 0 else "#")
                keep -= 1
            else:
                out.append(c)
        return "".join(reversed(out))
    return _LONG_DIGITS.sub(repl, text)


def snippet(line: str, redact: bool = False, limit: int = 200) -> str:
    """Trimmed line for reports. Long digit runs are always masked; quoted
    values are masked when redact is set (secrets)."""
    text = line.strip()
    if redact:
        text = _QUOTED.sub(lambda m: m.group(1) + "***" + m.group(1), text)
    text = mask_digits(text)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def write_json(data: Any, out: str | Path | None = None) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
