#!/usr/bin/env python3
"""Verify legal citations and banned wording.

Usage: verify_citations.py [--jurisdiction ph] [FILE ...]

Always checks every citation in references/<J>/obligations.yaml and
classification.yaml. Each FILE adds checks:
  *.json  every {instrument, section, anchor, quote} object is verified the
          same way, and text written by agents is checked for banned wording
  *.md    banned wording outside code, HTML comments and quoted legal text

A citation passes when its anchor file and anchor exist, the section number
matches the anchor, each instrument always points to the same file, and the
quote appears verbatim (whitespace-normalized) in the anchored section.
Exits 1 and lists every problem otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import REFERENCES, load_ref  # noqa: E402

BANNED = re.compile(
    r"\b(non-?compliant|noncompliant|compliant|in compliance|violat(?:e|es|ed|ing|ion|ions)"
    r"|illegal(?:ly)?|unlawful(?:ly)?)\b|(?<![\w-])compliance(?![\w-])",
    re.I,
)
# JSON keys whose values are not written by agents (code, legal text, paths).
NOT_AUTHORED = {"quote", "snippet", "match", "file", "anchor", "query", "host", "sources",
                "commit", "branch", "repo_name", "sdk", "id", "obligation", "instrument"}
ANCHOR_ID = re.compile(r'<a id="([^"]+)"></a>')
SEC_NUM = re.compile(r"^(\d+)")
ANCHOR_NUM = re.compile(r"-sec-(\d+)$")


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class Sections:
    """Anchored sections of the reference files, loaded on demand."""

    def __init__(self, jurisdiction: str):
        self.base = REFERENCES / jurisdiction
        self.files: dict[str, dict[str, str] | None] = {}

    def get(self, rel: str) -> dict[str, str] | None:
        if rel not in self.files:
            path = (self.base / rel).resolve()
            if not path.is_file() or self.base.resolve() not in path.parents:
                self.files[rel] = None
            else:
                text = path.read_text(encoding="utf-8")
                marks = list(ANCHOR_ID.finditer(text))
                self.files[rel] = {
                    m.group(1): norm(text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(text)])
                    for i, m in enumerate(marks)
                }
        return self.files[rel]


class Verifier:
    def __init__(self, jurisdiction: str):
        self.sections = Sections(jurisdiction)
        self.instrument_files: dict[str, str] = {}
        self.problems: list[str] = []
        self.checked = 0

    def citation(self, c: dict[str, Any], where: str) -> None:
        self.checked += 1
        missing = [k for k in ("instrument", "section", "anchor", "quote") if not c.get(k)]
        if missing:
            self.problems.append(f"{where}: missing {', '.join(missing)}")
            return
        rel, _, anchor = str(c["anchor"]).partition("#")
        prev = self.instrument_files.setdefault(c["instrument"], rel)
        if prev != rel:
            self.problems.append(f"{where}: {c['instrument']} points to {rel}, elsewhere to {prev}")
        sections = self.sections.get(rel)
        if sections is None:
            self.problems.append(f"{where}: reference file not found: {rel}")
            return
        if anchor not in sections:
            self.problems.append(f"{where}: anchor not found: {c['anchor']}")
            return
        sec, anc = SEC_NUM.match(str(c["section"])), ANCHOR_NUM.search(anchor)
        if sec and anc and sec.group(1) != anc.group(1):
            self.problems.append(f"{where}: section {c['section']} does not match anchor {anchor}")
        if norm(str(c["quote"])) not in sections[anchor]:
            self.problems.append(f"{where}: quote not found verbatim in {c['anchor']}: \"{c['quote'][:80]}\"")

    def wording(self, text: str, where: str) -> None:
        for m in BANNED.finditer(text):
            self.problems.append(f"{where}: banned wording \"{m.group(0)}\"")

    # -------------------------------------------------------------- sources

    def references(self, jurisdiction: str) -> None:
        obligations = load_ref(f"{jurisdiction}/obligations.yaml")["obligations"]
        for ob in obligations:
            for i, c in enumerate(ob.get("legal_basis", [])):
                self.citation(c, f"obligations.yaml {ob['id']} legal_basis[{i}]")
            for key in ("title", "finding_template", "suggested_fix", "drafting_impact", "question"):
                if isinstance(ob.get(key), str):
                    self.wording(ob[key], f"obligations.yaml {ob['id']} {key}")
        classification = load_ref(f"{jurisdiction}/classification.yaml")
        for key, c in classification.get("bases", {}).items():
            self.citation(c, f"classification.yaml bases.{key}")

    def json_file(self, path: Path) -> None:
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            self.problems.append(f"{path.name}: cannot read JSON: {e}")
            return
        self.json_doc(doc, path.name)

    def json_doc(self, doc: Any, name: str) -> None:
        for where, node in walk(doc, name):
            if isinstance(node, dict) and {"instrument", "quote"} <= node.keys():
                self.citation(node, where)
        for where, key, text in strings(doc, name):
            if key not in NOT_AUTHORED:
                self.wording(text, where)

    def md_file(self, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as e:
            self.problems.append(f"{path.name}: {e}")
            return
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        for no, line in enumerate(text.splitlines(), 1):
            line = re.sub(r"`[^`]*`", "", line)
            line = re.sub(r'(Sec\. [^:]+: )"[^"]*"', r"\1", line)  # quoted legal text
            self.wording(line, f"{path.name} line ~{no}")


def walk(node: Any, where: str) -> Iterator[tuple[str, Any]]:
    yield where, node
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk(v, f"{where}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{where}[{i}]")


def strings(node: Any, where: str, key: str = "") -> Iterator[tuple[str, str, str]]:
    """Yield (location, nearest dict key, text) for every string in a JSON tree."""
    if isinstance(node, str):
        yield where, key, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from strings(v, f"{where}.{k}", k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from strings(v, f"{where}[{i}]", key)


def verify(jurisdiction: str, files: list[Path]) -> Verifier:
    v = Verifier(jurisdiction)
    v.references(jurisdiction)
    for path in files:
        if path.suffix == ".json":
            v.json_file(path)
        elif path.suffix == ".md":
            v.md_file(path)
        else:
            v.problems.append(f"{path.name}: only .json and .md files can be checked")
    return v


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--jurisdiction", default="ph")
    args = ap.parse_args(argv)
    if not (REFERENCES / args.jurisdiction / "obligations.yaml").is_file():
        ap.error(f"no obligations for jurisdiction: {args.jurisdiction}")
    v = verify(args.jurisdiction, args.files)
    if v.problems:
        print(f"{len(v.problems)} problems:", file=sys.stderr)
        for p in v.problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print(f"ok: {v.checked} citations verified, no banned wording")
    return 0


if __name__ == "__main__":
    sys.exit(main())
