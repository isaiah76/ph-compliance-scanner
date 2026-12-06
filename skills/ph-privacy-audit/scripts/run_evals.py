#!/usr/bin/env python3
"""Score the scanner against the eval fixtures.

Usage:
  run_evals.py [--fixture NAME]                 deterministic layer
  run_evals.py --reports DIR [--fixture NAME]   full LLM runs

Answer keys live in evals/expected/<fixture>.json, outside the fixture
folders so agents never see them.

Deterministic mode runs build_inventory on each fixture in evals/fixtures/
and checks the "inventory" key: required categories and their locations,
absent categories, the exact SDK set, consent summary values, and required
or absent signals. Extra categories are reported (precision) but do not fail.

Report mode reads DIR/<fixture>/report.json (rendered by render_report.py)
and grades the "findings" key per evals/RUBRIC.md: recall of required
findings with matching evidence and severity, false positives, citation
validity, evidence validity and banned wording.

Exits 1 if any deterministic check fails, or, in report mode, if any
citation, evidence or wording check fails.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_inventory import build  # noqa: E402
from common import ROOT  # noqa: E402
from verify_citations import Verifier  # noqa: E402

REPO_ROOT = next((p for p in Path(__file__).resolve().parents if (p / "evals").is_dir()), ROOT)
FIXTURES = REPO_ROOT / "evals" / "fixtures"
EXPECTED = REPO_ROOT / "evals" / "expected"
LEVEL = {"low": 1, "medium": 2, "high": 3}
LINE_TOLERANCE = 3  # report evidence may point a few lines away from the key location

Doc = dict[str, Any]


def parse_loc(loc: str) -> tuple[str, int]:
    rel, _, line = loc.rpartition(":")
    return rel, int(line)


def load_expected(only: str | None) -> list[Doc]:
    docs = [json.loads(p.read_text()) for p in sorted(EXPECTED.glob("*.json"))]
    if only:
        docs = [d for d in docs if d["fixture"] == only]
        if not docs:
            raise SystemExit(f"no expected file for fixture {only}")
    return docs


# ------------------------------------------------------------ deterministic

def score_inventory(exp: Doc) -> Doc:
    want = exp["inventory"]
    inventory, pd, _sdks, consent = build(FIXTURES / exp["fixture"])
    hits: dict[str, set[tuple[str, int]]] = {}
    for f in pd["findings"]:
        if not f["in_test"]:
            hits.setdefault(f["category"], set()).add((f["file"], f["line"]))
    failures: list[str] = []
    for cat, locs in want["categories"].items():
        if cat not in hits:
            failures.append(f"category {cat} not found")
            continue
        for loc in locs:
            if parse_loc(loc) not in hits[cat]:
                failures.append(f"category {cat} not found at {loc}")
    for cat in want.get("absent_categories", []):
        if cat in hits:
            first = sorted(hits[cat])[0]
            failures.append(f"category {cat} should be absent (found at {first[0]}:{first[1]})")
    extra = sorted(set(hits) - set(want["categories"]))

    found_sdks = {s["id"] for s in inventory["sdks"]}
    expected_sdks = set(want.get("sdks", []))
    failures += [f"SDK {s} not detected" for s in sorted(expected_sdks - found_sdks)]
    failures += [f"SDK {s} detected but not expected" for s in sorted(found_sdks - expected_sdks)]

    for key, value in want.get("consent", {}).items():
        if consent["summary"].get(key) != value:
            failures.append(f"consent {key} = {consent['summary'].get(key)!r}, expected {value!r}")

    signals = {s["signal"] for s in pd["signals"] if not s["in_test"]}
    failures += [f"signal {s} not found" for s in want.get("signals", []) if s not in signals]
    failures += [f"signal {s} should be absent" for s in want.get("absent_signals", []) if s in signals]

    tp = len(set(want["categories"]) & set(hits))
    return {
        "fixture": exp["fixture"],
        "category_recall": tp / len(want["categories"]) if want["categories"] else 1.0,
        "category_precision": tp / len(hits) if hits else 1.0,
        "extra_categories": extra,
        "failures": failures,
    }


# ------------------------------------------------------------------ reports

def evidence_matches(finding: Doc, locs: list[str]) -> bool:
    if not locs:
        return True
    want = [parse_loc(loc) for loc in locs]
    for ev in finding.get("evidence", []):
        for rel, line in want:
            if ev.get("file") == rel and abs(int(ev.get("line", -99)) - line) <= LINE_TOLERANCE:
                return True
    return False


def score_report(exp: Doc, reports: Path) -> Doc:
    path = reports / exp["fixture"] / "report.json"
    if not path.is_file():
        return {"fixture": exp["fixture"], "missing": True}
    report = json.loads(path.read_text())
    want = exp["findings"]
    findings = report.get("findings", [])

    required = []
    used: set[str] = set()
    for req in want["required"]:
        cands = [f for f in findings if f["obligation"] == req["obligation"]]
        match = next((f for f in cands if evidence_matches(f, req["evidence"])), None)
        status = "missed"
        if match:
            used.add(match["id"])
            ok_sev = LEVEL[match["severity"]] >= LEVEL[req.get("min_severity", "low")]
            status = "found" if ok_sev else "found_low_severity"
        elif cands:
            status = "wrong_evidence"
        required.append({"obligation": req["obligation"], "status": status})

    allowed = {r["obligation"] for r in want["required"]} | set(want.get("acceptable", []))
    forbidden = set(want.get("forbidden_severity", []))
    false_positives = [
        {"id": f["id"], "obligation": f["obligation"], "severity": f["severity"]}
        for f in findings
        if f["id"] not in used and (f["obligation"] not in allowed or f["severity"] in forbidden)
    ]

    check = Verifier(report.get("metadata", {}).get("jurisdiction", "ph"))
    check.json_doc(report, "report.json")
    citation_problems = [p for p in check.problems if "banned wording" not in p]
    wording_problems = [p for p in check.problems if "banned wording" in p]

    bad_evidence = []
    for f in findings:
        for ev in f.get("evidence", []):
            target = FIXTURES / exp["fixture"] / ev["file"]
            n = len(target.read_text(errors="replace").splitlines()) if target.is_file() else 0
            if not 1 <= ev["line"] <= n:
                bad_evidence.append(f"{f['id']}: {ev['file']}:{ev['line']}")

    found = sum(r["status"] == "found" for r in required)
    return {
        "fixture": exp["fixture"],
        "model": report.get("metadata", {}).get("model"),
        "required": required,
        "recall": found / len(required) if required else 1.0,
        "findings": len(findings),
        "false_positives": false_positives,
        "citations_checked": check.checked,
        "citation_problems": citation_problems,
        "evidence_problems": bad_evidence,
        "wording_problems": wording_problems,
    }


# ------------------------------------------------------------------- output

def print_inventory(results: list[Doc]) -> bool:
    print("| Fixture | Category recall | Category precision | Extra categories | Failures |")
    print("|---|---|---|---|---|")
    for r in results:
        print(f"| {r['fixture']} | {r['category_recall']:.2f} | {r['category_precision']:.2f} | "
              f"{', '.join(r['extra_categories']) or '-'} | {len(r['failures'])} |")
    failed = [r for r in results if r["failures"]]
    for r in failed:
        print(f"\n{r['fixture']}:")
        for f in r["failures"]:
            print(f"  - {f}")
    return not failed


def print_reports(results: list[Doc]) -> bool:
    print("| Fixture | Required found | Recall | Findings | False positives | Citations | Evidence | Wording |")
    print("|---|---|---|---|---|---|---|---|")
    ok = True
    totals = {"req": 0, "found": 0, "fp": 0, "findings": 0}
    for r in results:
        if r.get("missing"):
            print(f"| {r['fixture']} | no report | | | | | | |")
            ok = False
            continue
        found = sum(x["status"] == "found" for x in r["required"])
        totals["req"] += len(r["required"])
        totals["found"] += found
        totals["fp"] += len(r["false_positives"])
        totals["findings"] += r["findings"]
        cit = "ok" if not r["citation_problems"] else f"{len(r['citation_problems'])} bad"
        evid = "ok" if not r["evidence_problems"] else f"{len(r['evidence_problems'])} bad"
        word = "ok" if not r["wording_problems"] else f"{len(r['wording_problems'])} bad"
        ok = ok and not (r["citation_problems"] or r["evidence_problems"] or r["wording_problems"])
        print(f"| {r['fixture']} | {found}/{len(r['required'])} | {r['recall']:.2f} | {r['findings']} | "
              f"{len(r['false_positives'])} | {cit} | {evid} | {word} |")
    if totals["req"]:
        print(f"\nOverall recall {totals['found']}/{totals['req']} = {totals['found'] / totals['req']:.2f}; "
              f"false positives {totals['fp']} of {totals['findings']} findings.")
    for r in results:
        if r.get("missing"):
            continue
        misses = [x for x in r["required"] if x["status"] != "found"]
        details = misses + r["false_positives"]
        if details or r["citation_problems"] or r["evidence_problems"] or r["wording_problems"]:
            print(f"\n{r['fixture']}:")
            for x in misses:
                print(f"  - required {x['obligation']}: {x['status']}")
            for x in r["false_positives"]:
                print(f"  - false positive {x['id']} {x['obligation']} ({x['severity']})")
            for p in r["citation_problems"] + r["evidence_problems"] + r["wording_problems"]:
                print(f"  - {p}")
    return ok


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fixture")
    ap.add_argument("--reports", type=Path)
    ap.add_argument("--json", type=Path, help="also write raw results to this file")
    args = ap.parse_args(argv)
    expected = load_expected(args.fixture)
    if args.reports:
        results = [score_report(e, args.reports) for e in expected]
        ok = print_reports(results)
    else:
        results = [score_inventory(e) for e in expected]
        ok = print_inventory(results)
    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
