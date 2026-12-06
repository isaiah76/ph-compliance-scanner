#!/usr/bin/env python3
"""Run all scanners and merge their output into one data inventory.

Usage: build_inventory.py REPO [--out-dir DIR] [--jurisdiction ph]

Writes to DIR (default REPO/ph-compliance-report/):
  personal_data.json  full find_personal_data.py output
  sdks.json           full detect_sdks.py output
  consent.json        full detect_consent_flow.py output
  inventory.json      merged view: metadata (commit, scan date), data
                      categories with the jurisdiction's classification,
                      signals by group, outbound hosts, SDKs, consent summary
Local only: reads files, makes no network calls.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import ROOT, load_ref, read_lines, walk, write_json  # noqa: E402
from detect_consent_flow import DOC_EXTS, ConsentScanner  # noqa: E402
from detect_sdks import Catalog, Detector  # noqa: E402
from find_personal_data import Scanner  # noqa: E402

EVIDENCE_CAP = 50  # per category in inventory.json; full lists stay in personal_data.json


def git_commit(repo: str | Path) -> tuple[str | None, str | None]:
    """Return (commit sha, branch) read from .git files, or (None, None)."""
    git = Path(repo) / ".git"
    try:
        if git.is_file():  # worktree or submodule: "gitdir: <path>"
            target = git.read_text().split(":", 1)[1].strip()
            git = (Path(repo) / target).resolve()
        head = (git / "HEAD").read_text().strip()
    except (OSError, IndexError):
        return None, None
    if not head.startswith("ref:"):
        return head, None
    ref = head.split(":", 1)[1].strip()
    branch = ref.rsplit("refs/heads/", 1)[-1]
    common = git
    if (git / "commondir").is_file():
        common = (git / (git / "commondir").read_text().strip()).resolve()
    for base in (git, common):
        ref_file = base / ref
        if ref_file.is_file():
            return ref_file.read_text().strip(), branch
        packed = base / "packed-refs"
        if packed.is_file():
            for line in packed.read_text().splitlines():
                if line.endswith(" " + ref):
                    return line.split(" ", 1)[0], branch
    return None, branch


def plugin_version() -> str | None:
    try:
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        if text.startswith("---\n"):
            end = text.find("\n---", 4)
            if end != -1:
                frontmatter = text[4:end]
                m = re.search(r"(?m)^metadata:\s*\n(?:[ \t]+[^\n]*\n)*?[ \t]+version:\s*[\"']?([^\"'\s#]+)", frontmatter)
                if m:
                    return m.group(1)
    except OSError:
        pass
    for base in (ROOT, *ROOT.parents[:2]):
        try:
            return str(json.loads((base / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"])
        except (OSError, ValueError, KeyError):
            continue
    return None


def categories_view(findings: list[dict[str, Any]], classification: dict[str, Any]) -> list[dict[str, Any]]:
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for f in findings:
        by_cat.setdefault(f["category"], []).append(f)
    cls = {c["category"]: c for c in classification["classifications"]}
    out = []
    for cat, items in sorted(by_cat.items()):
        c = cls.get(cat, {})
        prod = [i for i in items if not i["in_test"]]
        out.append({
            "category": cat,
            "classification": c.get("classification"),
            "classification_status": c.get("status"),
            "basis": c.get("basis", []),
            "identity_fraud_data": bool(c.get("identity_fraud_data")),
            "severity_as": c.get("severity_as"),
            "occurrences": len(items),
            "occurrences_outside_tests": len(prod),
            "contexts": dict(Counter(i["context"] for i in items)),
            "files": sorted({i["file"] for i in items}),
            "evidence": (prod or items)[:EVIDENCE_CAP],
            "evidence_truncated": max(0, len(prod or items) - EVIDENCE_CAP),
        })
    return out


def signals_view(signals: list[dict[str, Any]]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    groups: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for s in signals:
        if s["signal"] == "outbound_url":
            continue
        groups.setdefault(s["group"], {}).setdefault(s["signal"], []).append(
            {k: s[k] for k in ("file", "line", "snippet", "in_test")})
    return groups


def hosts_view(signals: list[dict[str, Any]], catalog: Catalog) -> list[dict[str, Any]]:
    sdk_hosts = {h.lower(): s["id"] for s in catalog.sdks.values() for h in s.get("script_hosts") or []}
    hosts: dict[str, dict[str, Any]] = {}
    for s in signals:
        if s["signal"] != "outbound_url" or not s.get("host"):
            continue
        h = hosts.setdefault(s["host"], {"host": s["host"], "sdk": sdk_hosts.get(s["host"]),
                                         "count": 0, "outside_tests": 0, "evidence": []})
        h["count"] += 1
        h["outside_tests"] += not s["in_test"]
        if len(h["evidence"]) < 5:
            h["evidence"].append({"file": s["file"], "line": s["line"]})
    return sorted(hosts.values(), key=lambda h: (-h["outside_tests"], h["host"]))


def build(repo: str | Path, jurisdiction: str = "ph") -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    repo = Path(repo).resolve()
    catalog = Catalog()
    scanner = Scanner()
    detector = Detector(catalog)
    consent_scanner = ConsentScanner(catalog)
    pd_findings: list[dict[str, Any]] = []
    pd_signals: list[dict[str, Any]] = []
    consent_files: dict[str, list[str]] = {}
    consent_out = consent_scanner.new_state()
    files_scanned = 0
    for rel, path in walk(repo):
        files_scanned += 1
        lines = read_lines(path)
        f, s = scanner.scan_lines(rel, lines)
        pd_findings += f
        pd_signals += s
        detector.scan_lines(rel, lines)
        if Path(rel).suffix.lower() not in DOC_EXTS:
            consent_files[rel] = lines
            consent_scanner.scan_lines(rel, lines, consent_out)
    pd: dict[str, Any] = {"tool": "find_personal_data", "files_scanned": files_scanned,
                          "findings": pd_findings, "signals": pd_signals}
    sdks = detector.result(files_scanned)
    consent = consent_scanner.finalize(consent_files, detector.hits, consent_out)
    classification = load_ref(f"{jurisdiction}/classification.yaml")
    commit, branch = git_commit(repo)
    inventory = {
        "schema": 1,
        "metadata": {
            "repo_name": repo.name,
            "commit": commit,
            "branch": branch,
            "scan_date": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "jurisdiction": jurisdiction,
            "tool_version": plugin_version(),
            "files_scanned": pd["files_scanned"],
            "network_calls": 0,
        },
        "data_categories": categories_view(pd_findings, classification),
        "signals": signals_view(pd_signals),
        "outbound_hosts": hosts_view(pd_signals, catalog),
        "sdks": [{k: v for k, v in s.items() if k != "evidence"} | {
            "evidence": s["evidence"][:10]} for s in sdks["sdks"]],
        "consent": consent["summary"],
    }
    return inventory, pd, sdks, consent


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--out-dir")
    ap.add_argument("--jurisdiction", default="ph")
    args = ap.parse_args(argv)
    if not Path(args.repo).is_dir():
        ap.error(f"not a directory: {args.repo}")
    if not (ROOT / "references" / args.jurisdiction / "classification.yaml").is_file():
        ap.error(f"no classification for jurisdiction: {args.jurisdiction}")
    out = Path(args.out_dir or Path(args.repo) / "ph-compliance-report")
    inventory, pd, sdks, consent = build(args.repo, args.jurisdiction)
    write_json(pd, out / "personal_data.json")
    write_json(sdks, out / "sdks.json")
    write_json(consent, out / "consent.json")
    write_json(inventory, out / "inventory.json")
    print(f"wrote {out}/inventory.json ({len(inventory['data_categories'])} categories, "
          f"{len(inventory['sdks'])} SDKs, {inventory['metadata']['files_scanned']} files)")


if __name__ == "__main__":
    main()
