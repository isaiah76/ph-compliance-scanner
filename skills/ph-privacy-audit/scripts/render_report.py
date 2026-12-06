#!/usr/bin/env python3
"""Validate verified findings and render report.md and report.json.

Usage: render_report.py REPO [--out-dir DIR] [--jurisdiction ph] [--findings FILE]

Reads from DIR (default REPO/ph-compliance-report/):
  inventory.json        from build_inventory.py
  scanner_review.json   optional, from the ph-scanner agent
  findings.json         from the ph-verifier agent (or --findings FILE)
Writes report.md and report.json to DIR.

Legal basis text is copied from references/<jurisdiction>/obligations.yaml
by obligation ID; agents never supply quotes. The script exits with status 1
and lists every problem if the findings file is invalid: unknown or
unapproved obligation, missing or out-of-range file:line evidence, bad
severity or confidence, an approved code obligation that was not
evaluated, a legal citation that verify_citations.py rejects, or banned
wording in agent-written text.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from verify_citations import Verifier  # noqa: E402
from common import REFERENCES, SKIP_DIRS, MAX_FILE_BYTES, MAX_LINE_CHARS, line_count, load_ref, snippet, write_json  # noqa: E402

LEVELS = ("high", "medium", "low")
CLASS_LABELS = {
    "personal_information": "Personal information",
    "sensitive_personal_information": "Sensitive personal information",
    "ambiguous": "Unsettled",
    "not_personal_information": "Not personal information",
    None: "Not classified",
}
DISCLAIMER = (
    "This report is a technical gap analysis of the provided code only. It is not legal "
    "advice and does not state whether any organization meets its legal obligations. "
    "Findings are possible gaps based on code evidence; some may be false positives, and "
    "gaps outside the code (policies, contracts, processes) are not covered. The obligation "
    "rules were reviewed by the project maintainer for plain-sense accuracy, not by a lawyer "
    "or DPO. Have a qualified person (a Data Protection Officer or lawyer) review this report "
    "before acting on it."
)

Doc = dict[str, Any]


class Problems(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


def snapshot_date(jurisdiction: str) -> str | None:
    try:
        text = (REFERENCES / jurisdiction / "SOURCES.md").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"Snapshot date:\s*(\d{4}-\d{2}-\d{2})", text)
    return m.group(1) if m else None


def load_json(path: Path, required: bool = True) -> Doc:
    if not path.is_file():
        if required:
            raise Problems([f"missing file: {path}"])
        return {}
    try:
        doc: Doc = json.loads(path.read_text(encoding="utf-8"))
        return doc
    except ValueError as e:
        raise Problems([f"{path.name} is not valid JSON: {e}"])


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _check_file_line(repo: Path, file_val: Any, line_val: Any, where: str,
                     cache: dict[str, int | None], problems: list[str]) -> None:
    if not isinstance(file_val, str) or not _is_int(line_val):
        problems.append(f'{where}: needs "file" (string) and "line" (integer)')
        return
    n = line_count(repo, file_val, cache)
    if n is None:
        problems.append(f"{where}: file not found in repo: {file_val}")
    elif not 1 <= line_val <= max(n, 1):
        problems.append(f"{where}: line {line_val} out of range (file has {n} lines): {file_val}")


def check_evidence(repo: Path, items: Any, where: str, cache: dict[str, int | None], problems: list[str]) -> None:
    if not isinstance(items, list) or not items:
        problems.append(f"{where}: needs at least one evidence item with file and line")
        return
    for i, ev in enumerate(items):
        if not isinstance(ev, dict):
            problems.append(f'{where} evidence[{i}]: needs "file" (string) and "line" (integer)')
            continue
        _check_file_line(repo, ev.get("file"), ev.get("line"), f"{where} evidence[{i}]", cache, problems)


def validate(repo: Path, findings: Doc, obligations: list[Doc]) -> None:
    by_id = {o["id"]: o for o in obligations}
    approved = {o["id"] for o in obligations if o.get("status") == "approved"}
    code_obs = {o["id"] for o in obligations
                if o["id"] in approved and o.get("detectability") != "organizational"}
    problems: list[str] = []
    cache: dict[str, int | None] = {}
    verdict_of: dict[str, str] = {}

    for key in ("findings", "no_gap_found", "not_applicable"):
        if not isinstance(findings.get(key, []), list):
            problems.append(f"\"{key}\" must be a list")
    if problems:
        raise Problems(problems)

    for i, f in enumerate(findings.get("findings", [])):
        where = f"findings[{i}]"
        ob = f.get("obligation")
        if ob not in by_id:
            problems.append(f"{where}: unknown obligation {ob!r}")
            continue
        where = f"{where} ({ob})"
        if ob not in approved:
            problems.append(f"{where}: obligation is not approved")
        if ob not in code_obs and ob in approved:
            problems.append(f"{where}: organizational obligations go in questions, not findings")
        if f.get("severity") not in LEVELS:
            problems.append(f"{where}: severity must be one of {LEVELS}")
        if f.get("confidence") not in LEVELS:
            problems.append(f"{where}: confidence must be one of {LEVELS}")
        if not f.get("summary"):
            problems.append(f"{where}: summary is required")
        check_evidence(repo, f.get("evidence"), where, cache, problems)
        verdict_of.setdefault(ob, "findings")

    for key in ("no_gap_found", "not_applicable"):
        for i, item in enumerate(findings.get(key, [])):
            ob = item.get("obligation")
            where = f"{key}[{i}] ({ob})"
            if ob not in by_id:
                problems.append(f"{key}[{i}]: unknown obligation {ob!r}")
                continue
            if ob not in approved:
                problems.append(f"{where}: obligation is not approved")
            if ob not in code_obs and ob in approved:
                problems.append(f"{where}: organizational obligations go in questions, not {key}")
            if not item.get("reason"):
                problems.append(f"{where}: reason is required")
            if key == "no_gap_found":
                check_evidence(repo, item.get("evidence"), where, cache, problems)
            if ob in verdict_of:
                prev = verdict_of[ob]
                if prev == key:
                    problems.append(f"{where}: duplicate entry in {key}")
                else:
                    problems.append(f"{where}: also listed under {prev}")
            else:
                verdict_of[ob] = key

    missing = sorted(code_obs - set(verdict_of))
    if missing:
        problems.append("approved obligations not evaluated (add each to findings, no_gap_found "
                        "or not_applicable): " + ", ".join(missing))
    if problems:
        raise Problems(problems)


def validate_review(repo: Path, review: Doc, valid_categories: set[str]) -> None:
    if not review:
        return
    if not isinstance(review, dict):
        raise Problems(["scanner_review.json must be a JSON object"])
    problems: list[str] = []
    for key in ("false_positives", "additions", "third_parties", "scope_notes", "notes"):
        if key in review and not isinstance(review[key], list):
            problems.append(f'scanner_review.json "{key}" must be a list')
    if problems:
        raise Problems(problems)

    cache: dict[str, int | None] = {}
    for i, fp in enumerate(review.get("false_positives", [])):
        where = f"scanner_review.json false_positives[{i}]"
        if not isinstance(fp, dict):
            problems.append(f"{where}: must be an object")
            continue
        if not isinstance(fp.get("category"), str) or not fp["category"]:
            problems.append(f"{where}: category is required")
        if not isinstance(fp.get("file"), str) or not _is_int(fp.get("line")):
            problems.append(f'{where}: needs "file" (string) and "line" (integer)')

    for i, add in enumerate(review.get("additions", [])):
        where = f"scanner_review.json additions[{i}]"
        if not isinstance(add, dict):
            problems.append(f"{where}: must be an object")
            continue
        cat = add.get("category")
        if not isinstance(cat, str) or cat not in valid_categories:
            problems.append(f"{where}: unknown category {cat!r}")
        _check_file_line(repo, add.get("file"), add.get("line"), where, cache, problems)

    for i, tp in enumerate(review.get("third_parties", [])):
        where = f"scanner_review.json third_parties[{i}]"
        if not isinstance(tp, dict):
            problems.append(f"{where}: must be an object")
            continue
        name = tp.get("name")
        if not isinstance(name, str) or not name.strip():
            problems.append(f"{where}: name is required")
        if tp.get("file") is not None or tp.get("line") is not None:
            _check_file_line(repo, tp.get("file"), tp.get("line"), where, cache, problems)

    if problems:
        raise Problems(problems)


def apply_review(categories: list[Doc], review: Doc, classification: Doc) -> list[Doc]:
    """Drop scanner-confirmed false positives, add scanner-found evidence."""
    fps = {(fp.get("category"), fp.get("file"), fp.get("line")) for fp in review.get("false_positives", [])}
    out = {}
    for c in categories:
        ev = [e for e in c["evidence"] if (c["category"], e["file"], e["line"]) not in fps]
        if ev or not c["evidence"]:
            out[c["category"]] = dict(c, evidence=ev, contexts=dict(Counter(e["context"] for e in ev)))
    cls = {c["category"]: c for c in classification.get("classifications", [])}
    for add in review.get("additions", []):
        cat = add.get("category")
        entry = out.get(cat)
        if entry is None:
            c = cls.get(cat, {})
            entry = out[cat] = {"category": cat, "classification": c.get("classification"),
                                "identity_fraud_data": bool(c.get("identity_fraud_data")),
                                "severity_as": c.get("severity_as"), "evidence": [], "contexts": {}}
        entry["evidence"] = entry["evidence"] + [{
            "file": add.get("file"), "line": add.get("line"), "context": add.get("context", "code"),
            "snippet": snippet(add.get("snippet", "")), "added_by": "ph-scanner"}]
        entry["contexts"] = dict(Counter(e["context"] for e in entry["evidence"]))
    return sorted(out.values(), key=lambda c: c["category"])



def build_report(repo: Path, out_dir: Path, jurisdiction: str, findings_path: Path) -> Doc:
    inventory = load_json(out_dir / "inventory.json")
    review = load_json(out_dir / "scanner_review.json", required=False)
    findings = load_json(findings_path)
    obligations = load_ref(f"{jurisdiction}/obligations.yaml")["obligations"]
    classification = load_ref(f"{jurisdiction}/classification.yaml")
    valid_categories = {c["id"] for c in load_ref("common/data-categories.yaml")["categories"]}
    validate(repo, findings, obligations)
    validate_review(repo, review, valid_categories)

    by_id = {o["id"]: o for o in obligations}
    rank = {lvl: i for i, lvl in enumerate(LEVELS)}
    items = sorted(findings.get("findings", []),
                   key=lambda f: (rank[f["severity"]], rank[f["confidence"]], f["obligation"]))
    report_findings = []
    for n, f in enumerate(items, 1):
        ob = by_id[f["obligation"]]
        report_findings.append({
            "id": f"F-{n:03d}",
            "obligation": ob["id"],
            "title": f.get("title") or ob["title"],
            "category": ob["category"],
            "severity": f["severity"],
            "severity_reason": f.get("severity_reason", ""),
            "confidence": f["confidence"],
            "summary": f["summary"],
            "evidence": [dict(e, snippet=snippet(e.get("snippet", ""))) for e in f["evidence"]],
            "searches": f.get("searches", []),
            "legal_basis": [{k: b[k] for k in ("instrument", "section", "quote", "anchor")}
                            for b in ob["legal_basis"]],
            "why_it_matters": f.get("why_it_matters", ""),
            "suggested_fix": f.get("suggested_fix") or ob.get("suggested_fix", ""),
        })

    questions = [{"obligation": o["id"], "title": o["title"], "question": o.get("question", o["title"]),
                  "legal_basis": [{k: b[k] for k in ("instrument", "section", "quote", "anchor")}
                                  for b in o["legal_basis"]]}
                 for o in obligations
                 if o.get("status") == "approved" and o.get("detectability") == "organizational"]

    meta = dict(inventory.get("metadata", {}))
    meta["legal_source_snapshot"] = snapshot_date(jurisdiction)
    scope = [
        f"{meta.get('files_scanned', 0)} text files scanned.",
        "Skipped directories: " + ", ".join(sorted(SKIP_DIRS)) + ".",
        f"Skipped: lockfiles, .env files, minified .js files, files over {MAX_FILE_BYTES // 1000} KB "
        f"and lines over {MAX_LINE_CHARS} characters.",
        "Only code in this repository was reviewed. Server configuration, infrastructure, "
        "third-party dashboards and contracts were not.",
    ] + list(review.get("scope_notes", []))

    report = {
        "schema": 1,
        "metadata": meta,
        "summary": {
            "findings": len(report_findings),
            "by_severity": {lvl: sum(f["severity"] == lvl for f in report_findings) for lvl in LEVELS},
            "by_category": dict(Counter(f["category"] for f in report_findings)),
            "scope_notes": scope,
        },
        "inventory": {
            "data_categories": apply_review(inventory.get("data_categories", []), review, classification),
            "sdks": inventory.get("sdks", []),
            "third_parties_from_review": review.get("third_parties", []),
            "outbound_hosts": [h for h in inventory.get("outbound_hosts", []) if h.get("outside_tests")],
            "consent": inventory.get("consent", {}),
        },
        "findings": report_findings,
        "no_gap_found": findings.get("no_gap_found", []),
        "not_applicable": findings.get("not_applicable", []),
        "questions_for_your_organization": questions,
        "verification": findings.get("verification", {}),
        "disclaimer": DISCLAIMER,
    }
    check = Verifier(jurisdiction)
    check.json_doc({k: report[k] for k in ("findings", "no_gap_found", "not_applicable",
                                          "questions_for_your_organization", "verification")}, "report")
    check.json_doc(report["summary"]["scope_notes"], "scope_notes")
    check.json_doc(report["inventory"]["third_parties_from_review"], "third_parties_from_review")
    if check.problems:
        raise Problems(check.problems)
    return report


# ------------------------------------------------------------------ markdown

def md_escape(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def loc(e: Doc) -> str:
    return f"`{e['file']}:{e['line']}`"


def render_md(r: Doc) -> str:
    m, s, inv = r["metadata"], r["summary"], r["inventory"]
    out = [f"# Data privacy gap analysis: {m.get('repo_name', 'repository')}", ""]
    out += [
        "| | |", "|---|---|",
        f"| Repository | {md_escape(m.get('repo_name'))} |",
        f"| Commit | {m.get('commit') or 'not available'}{' (' + m['branch'] + ')' if m.get('branch') else ''} |",
        f"| Scan date | {m.get('scan_date')} |",
        f"| Jurisdiction | {m.get('jurisdiction')} |",
        f"| Legal source snapshot | {m.get('legal_source_snapshot') or 'unknown'} |",
        f"| Tool version | {m.get('tool_version') or 'unknown'} |",
        "",
        "> " + r["disclaimer"], "",
        "## Summary", "",
        f"{s['findings']} possible gaps: "
        + ", ".join(f"{s['by_severity'][lvl]} {lvl}" for lvl in LEVELS) + ".", "",
    ]
    if s["by_category"]:
        out += ["| Category | Possible gaps |", "|---|---|"]
        out += [f"| {k} | {v} |" for k, v in sorted(s["by_category"].items())]
        out.append("")
    out += ["**Scope.**", ""] + [f"- {md_escape(n)}" for n in s["scope_notes"]] + [""]

    out += ["## Data inventory", "", "### Personal data found", "",
            "| Category | Classification | Where | Example locations |", "|---|---|---|---|"]
    for c in inv["data_categories"]:
        label = CLASS_LABELS.get(c.get("classification"), c.get("classification"))
        if c.get("severity_as"):
            label += f" (treated as {CLASS_LABELS.get(c['severity_as'], c['severity_as']).lower()})"
        if c.get("identity_fraud_data"):
            label += "; identity-fraud data"
        where = ", ".join(f"{k} ({v})" for k, v in sorted(c.get("contexts", {}).items()))
        ex = ", ".join(loc(e) for e in c["evidence"][:3])
        out.append(f"| {c['category']} | {md_escape(label)} | {where} | {ex} |")
    out.append("")
    if inv["sdks"] or inv["third_parties_from_review"]:
        out += ["### Third parties", "", "| SDK or service | Purpose | Data (vendor docs) | Processing region (vendor docs) | Evidence |",
                "|---|---|---|---|---|"]
        for sdk in inv["sdks"]:
            ev = ", ".join(loc(e) for e in sdk.get("evidence", [])[:2])
            out.append(f"| {md_escape(sdk.get('name', sdk['id']))} | {sdk.get('purpose', '')} | "
                       f"{', '.join(sdk.get('data_categories', []))} | {md_escape(sdk.get('region', ''))} | {ev} |")
        for tp in inv["third_parties_from_review"]:
            ev = loc(tp) if tp.get("file") and tp.get("line") else ""
            out.append(f"| {md_escape(tp.get('name', ''))} | {md_escape(tp.get('purpose', ''))} | "
                       f"{', '.join(tp.get('data_sent', []))} | {md_escape(tp.get('region', 'not stated'))} | {ev} |")
        out.append("")
    if inv["outbound_hosts"]:
        out += ["### Outbound hosts", "", "| Host | Known SDK | References | First location |", "|---|---|---|---|"]
        for h in inv["outbound_hosts"][:25]:
            first = loc(h["evidence"][0]) if h.get("evidence") else ""
            out.append(f"| {h['host']} | {h.get('sdk') or ''} | {h['outside_tests']} | {first} |")
        out.append("")

    out += ["## Findings", ""]
    if not r["findings"]:
        out += ["No possible gaps were found for the obligations checked. This is not a statement that the code meets them.", ""]
    for f in r["findings"]:
        out += [f"### {f['id']}: {md_escape(f['title'])}", "",
                f"- **Severity:** {f['severity']}" + (f" ({md_escape(f['severity_reason'])})" if f["severity_reason"] else ""),
                f"- **Confidence:** {f['confidence']}",
                f"- **Obligation:** {f['obligation']}", "",
                md_escape(f["summary"]), "", "**Evidence**", ""]
        for e in f["evidence"]:
            role = f" ({md_escape(e['role'])})" if e.get("role") else ""
            out.append(f"- {loc(e)}{role}" + (f": `{e['snippet'].replace('`', chr(39))}`" if e.get("snippet") else ""))
        for q in f["searches"]:
            out.append(f"- Search `{md_escape(q.get('query', ''))}`: {md_escape(q.get('result', ''))}")
        out += ["", "**Legal basis**", ""]
        for b in f["legal_basis"]:
            out.append(f"- {b['instrument']} Sec. {b['section']}: \"{b['quote']}\"")
        if f["why_it_matters"]:
            out += ["", f"**Why it matters.** {md_escape(f['why_it_matters'])}"]
        if f["suggested_fix"]:
            out += ["", f"**Suggested fix.** {md_escape(f['suggested_fix'])}"]
        out.append("")

    if r["no_gap_found"] or r["not_applicable"]:
        out += ["## Obligations with no gap found or not applicable", "", "| Obligation | Result | Reason |", "|---|---|---|"]
        out += [f"| {i['obligation']} | no evidence of a gap | {md_escape(i['reason'])} |" for i in r["no_gap_found"]]
        out += [f"| {i['obligation']} | not applicable | {md_escape(i['reason'])} |" for i in r["not_applicable"]]
        out.append("")

    out += ["## Questions for your organization", "",
            "These obligations cannot be checked from code.", ""]
    for q in r["questions_for_your_organization"]:
        basis = "; ".join(f"{b['instrument']} Sec. {b['section']}" for b in q["legal_basis"])
        out.append(f"- **{md_escape(q['question'])}** ({q['obligation']}; {basis})")
    out += ["", "## Limitations and disclaimer", "",
            "- Detection is pattern-based and then reviewed by an AI agent; it can miss data flows and report false positives.",
            "- Third-party data and region columns come from vendor documentation, not from observing the app.",
            "- Legal text is quoted from the bundled sources as of the snapshot date above; later amendments are not reflected.",
            "", r["disclaimer"], ""]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--out-dir")
    ap.add_argument("--jurisdiction", default="ph")
    ap.add_argument("--findings")
    args = ap.parse_args(argv)
    repo = Path(args.repo)
    out_dir = Path(args.out_dir or repo / "ph-compliance-report")
    findings_path = Path(args.findings) if args.findings else out_dir / "findings.json"
    try:
        report = build_report(repo, out_dir, args.jurisdiction, findings_path)
    except Problems as e:
        print("findings are not valid:", file=sys.stderr)
        for p in e.problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    write_json(report, out_dir / "report.json")
    (out_dir / "report.md").write_text(render_md(report), encoding="utf-8")
    print(f"wrote {out_dir}/report.md and report.json ({report['summary']['findings']} findings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
