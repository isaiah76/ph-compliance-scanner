#!/usr/bin/env python3
"""Find personal data categories and code signals in a repository.

Usage: find_personal_data.py REPO [--out FILE]

Reads references/common/data-categories.yaml and code-signals.yaml.
Writes JSON with "findings" (personal data, each with file:line and a
context: log, form, api, model, code or permission) and "signals"
(security, rights, retention, data store and outbound host evidence).
Local only: reads files, makes no network calls.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (compile_any, compile_exact, compile_tokens,  # noqa: E402
                    is_test_path, iter_code_lines, load_ref, names_in,
                    read_lines, snippet, walk, write_json)

HOST_RE = re.compile(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})")


class Category:
    def __init__(self, spec: dict[str, Any]) -> None:
        self.id = spec["id"]
        self.log_only = bool(spec.get("log_only"))
        self.tokens = compile_tokens(spec.get("field_names"))
        self.exact = compile_exact(spec.get("exact_names"))
        self.line = compile_any(spec.get("line_patterns"))
        perms = spec.get("permissions") or []
        self.perms = compile_any([re.escape(p) for p in perms], 0)

    def name_match(self, name: str) -> bool:
        if self.exact and self.exact.match(name):
            return True
        return bool(self.tokens and self.tokens.search(name))


class Scanner:
    def __init__(self, categories: dict[str, Any] | None = None, signals: dict[str, Any] | None = None) -> None:
        categories = categories or load_ref("common/data-categories.yaml")
        signals = signals or load_ref("common/code-signals.yaml")
        self.contexts = [
            (c["id"], compile_any(c.get("line_patterns")), compile_any(c.get("path_patterns")))
            for c in categories.get("contexts") or []
        ]
        self.categories = [Category(c) for c in categories["categories"]]
        self.signals = []
        for s in signals["signals"]:
            flags = 0 if s.get("case_sensitive") else re.I
            self.signals.append({
                "id": s["id"], "group": s["group"],
                "redact": bool(s.get("redact")), "extract": s.get("extract"),
                "line": compile_any(s.get("line_patterns"), flags),
                "path": compile_any(s.get("path_patterns"), flags),
            })
        self._name_cache: dict[str, tuple[Category, ...]] = {}

    def context(self, rel: str, line: str) -> str:
        for cid, line_re, path_re in self.contexts:
            if (line_re and line_re.search(line)) or (path_re and path_re.search(rel)):
                return str(cid)
        return "code"

    def categories_for_name(self, name: str) -> tuple[Category, ...]:
        hit = self._name_cache.get(name)
        if hit is None:
            hit = tuple(c for c in self.categories if c.name_match(name))
            self._name_cache[name] = hit
        return hit

    def scan_line(self, rel: str, line: str) -> list[tuple[Category, str, str]]:
        """Return [(category, via, match)] for one line."""
        hits: dict[str, tuple[Category, str, str]] = {}
        names = names_in(line)
        for name in names:
            for cat in self.categories_for_name(name):
                hits.setdefault(cat.id, (cat, "field_name", name))
        for cat in self.categories:
            if cat.id in hits:
                continue
            if cat.line:
                m = cat.line.search(line)
                if m:
                    hits[cat.id] = (cat, "line_pattern", m.group(0))
                    continue
            if cat.perms:
                m = cat.perms.search(line)
                if m:
                    hits[cat.id] = (cat, "permission", m.group(0))
        return list(hits.values())

    def scan_lines(self, rel: str, lines: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        findings, signals = [], []
        in_test = is_test_path(rel)
        for sig in self.signals:
            if sig["path"] and sig["path"].search(rel):
                signals.append({"signal": sig["id"], "group": sig["group"], "file": rel,
                                "line": 1, "via": "path", "snippet": rel, "in_test": in_test})
        for no, line in iter_code_lines(rel, lines):
            ctx = None
            for cat, via, match in self.scan_line(rel, line):
                ctx = ctx or self.context(rel, line)
                if via == "permission":
                    where = "permission"
                else:
                    where = ctx
                if cat.log_only and where != "log":
                    continue
                findings.append({
                    "category": cat.id, "file": rel, "line": no, "context": where,
                    "via": via, "match": snippet(match, limit=80),
                    "snippet": snippet(line, redact=cat.id == "credentials"),
                    "in_test": in_test,
                })
            for sig in self.signals:
                if not sig["line"]:
                    continue
                m = sig["line"].search(line)
                if not m:
                    continue
                item = {"signal": sig["id"], "group": sig["group"], "file": rel, "line": no,
                        "via": "line_pattern", "snippet": snippet(line, redact=sig["redact"]),
                        "in_test": in_test}
                if sig["extract"] == "host":
                    host = HOST_RE.search(m.group(0))
                    item["host"] = host.group(1).lower() if host else None
                signals.append(item)
        return findings, signals

    def scan_file(self, rel: str, path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        return self.scan_lines(rel, read_lines(path))

    def scan(self, root: str | Path) -> dict[str, Any]:
        findings, signals, files = [], [], 0
        for rel, path in walk(root):
            files += 1
            f, s = self.scan_file(rel, path)
            findings += f
            signals += s
        return {"tool": "find_personal_data", "files_scanned": files,
                "findings": findings, "signals": signals}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if not Path(args.repo).is_dir():
        ap.error(f"not a directory: {args.repo}")
    write_json(Scanner().scan(args.repo), args.out)


if __name__ == "__main__":
    main()
