#!/usr/bin/env python3
"""Verify legal citations and banned wording.

Usage: verify_citations.py [--jurisdiction ph] [--repo REPO] [FILE ...]

Always checks every citation in references/<J>/obligations.yaml and
classification.yaml. Each FILE adds checks:
  *.json  every {instrument, section, anchor, quote} object is verified the
          same way, and text written by agents is checked for banned wording
  *.md    banned wording outside code, HTML comments and quoted legal text;
          <!-- evidence: ...; obligation: ... --> comments are checked for
          valid approved obligation IDs and (with --repo) valid file:line refs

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

from common import REFERENCES, line_count, load_ref  # noqa: E402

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
EVIDENCE_COMMENT = re.compile(r"<!--\s*evidence\s*:(.*?)-->", re.I | re.S)
EVIDENCE_LOC = re.compile(r"^(.+?):(\d+)(?:-(\d+))?$")
NO_CODE_EVIDENCE = {"not in code", "none", "n/a"}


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
    def __init__(self, jurisdiction: str, repo: Path | None = None):
        self.jurisdiction = jurisdiction
        self.repo = repo
        self.sections = Sections(jurisdiction)
        self.instrument_files: dict[str, str] = {}
        self.problems: list[str] = []
        self.checked = 0
        self._line_cache: dict[str, int | None] = {}
        self._approved_obs: set[str] | None = None

    def approved_obligations(self) -> set[str]:
        if self._approved_obs is None:
            obs = load_ref(f"{self.jurisdiction}/obligations.yaml")["obligations"]
            self._approved_obs = {o["id"] for o in obs if o.get("status") == "approved"}
        return self._approved_obs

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

    def _check_evidence_comments(self, text: str, name: str) -> None:
        for m in EVIDENCE_COMMENT.finditer(text):
            lineno = text[:m.start()].count("\n") + 1
            where = f"{name} line {lineno}"
            body = m.group(1).strip()
            parts = re.split(r";\s*obligations?\s*:", body, maxsplit=1, flags=re.I)
            ev_part = parts[0].strip()
            if len(parts) == 2:
                obs = [o.strip() for o in parts[1].split(",") if o.strip()]
                if not obs:
                    self.problems.append(f"{where}: empty obligation list in evidence comment")
                else:
                    approved = self.approved_obligations()
                    for oid in obs:
                        if oid not in approved:
                            self.problems.append(f"{where}: unknown or unapproved obligation {oid!r}")
            if self.repo is not None and ev_part and ev_part.lower() not in NO_CODE_EVIDENCE:
                for raw in ev_part.split(","):
                    tok = raw.strip()
                    if not tok or tok.lower() in NO_CODE_EVIDENCE:
                        continue
                    lm = EVIDENCE_LOC.match(tok)
                    if not lm:
                        self.problems.append(f"{where}: invalid evidence location {tok!r} (expected file:line)")
                        continue
                    rel = lm.group(1).strip()
                    start = int(lm.group(2))
                    end = int(lm.group(3)) if lm.group(3) else start
                    n = line_count(self.repo, rel, self._line_cache)
                    if n is None:
                        self.problems.append(f"{where}: evidence file not found in repo: {rel}")
                    elif start < 1 or end < start or end > max(n, 1):
                        self.problems.append(f"{where}: evidence line {tok} out of range (file has {n} lines)")

    def md_file(self, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as e:
            self.problems.append(f"{path.name}: {e}")
            return
        self._check_evidence_comments(text, path.name)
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


def verify(jurisdiction: str, files: list[Path], repo: Path | None = None) -> Verifier:
    v = Verifier(jurisdiction, repo=repo)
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
    ap.add_argument("--repo", type=Path)
    args = ap.parse_args(argv)
    if not (REFERENCES / args.jurisdiction / "obligations.yaml").is_file():
        ap.error(f"no obligations for jurisdiction: {args.jurisdiction}")
    if args.repo is not None and not args.repo.is_dir():
        ap.error(f"not a directory: {args.repo}")
    v = verify(args.jurisdiction, args.files, repo=args.repo)
    if v.problems:
        print(f"{len(v.problems)} problems:", file=sys.stderr)
        for p in v.problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print(f"ok: {v.checked} citations verified, no banned wording")
    return 0


if __name__ == "__main__":
    sys.exit(main())
