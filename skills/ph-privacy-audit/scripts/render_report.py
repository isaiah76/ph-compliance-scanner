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
from common import REFERENCES, line_count, load_ref, snippet, write_json  # noqa: E402

LEVELS = ("high", "medium", "low")
CATEGORY_LABELS: dict[str, str] = {
    "name": "Names",
    "online_identifier": "Usernames & account IDs",
    "email": "Email addresses",
    "phone": "Phone numbers",
    "address": "Addresses",
    "birthdate": "Dates of birth",
    "age": "Ages",
    "gender": "Gender",
    "marital_status": "Marital status",
    "gov_id_ph": "Philippine government IDs",
    "gov_id_generic": "Government IDs",
    "financial": "Financial & payment data",
    "ip_address": "IP addresses",
    "device_id": "Device & advertising IDs",
    "geolocation": "Location data",
    "biometric_on_device": "On-device biometrics",
    "biometric_data": "Biometric data",
    "health": "Health & medical data",
    "religion_philosophy": "Religious or philosophical beliefs",
    "ethnicity_race": "Race or ethnicity",
    "political_affiliation": "Political affiliation",
    "sexual_life": "Sexual life",
    "sexual_orientation": "Sexual orientation",
    "education": "Education records",
    "genetic": "Genetic data",
    "criminal_record": "Criminal records",
    "children": "Children's data",
    "behavioral": "Activity & tracking events",
    "communications": "Messages & uploaded files",
    "credentials": "Passwords & tokens",
    "user_record": "User records in logs",
}
INSTRUMENT_LABELS: dict[str, str] = {
    "RA-10173": "RA 10173",
    "IRR-AMENDED": "DPA IRR",
    "IRR-2016": "DPA IRR (2016)",
    "NPC-CIRC-16-03": "NPC Circular 16-03",
    "NPC-CIRC-2020-03": "NPC Circular 2020-03",
    "NPC-CIRC-2022-04": "NPC Circular 2022-04",
    "NPC-CIRC-2023-04": "NPC Circular 2023-04",
    "NPC-CIRC-2023-06": "NPC Circular 2023-06",
    "NPC-ADV-2023-01": "NPC Advisory 2023-01",
    "NPC-ADV-2024-03": "NPC Advisory 2024-03",
    "NPC-ADV-2025-01": "NPC Advisory 2025-01",
}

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

    no_gap_found = [
        dict(item, title=item.get("title") or by_id[item["obligation"]]["title"])
        for item in findings.get("no_gap_found", [])
    ]

    meta = dict(inventory.get("metadata", {}))
    meta["legal_source_snapshot"] = snapshot_date(jurisdiction)
    scope = [f"{meta.get('files_scanned', 0)} text files scanned."] + list(review.get("scope_notes", []))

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
        "no_gap_found": no_gap_found,
        "not_applicable": findings.get("not_applicable", []),
        "questions_for_your_organization": questions,
        "verification": findings.get("verification", {}),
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


def category_label(cat: str) -> str:
    return CATEGORY_LABELS.get(cat, cat.replace("_", " ").capitalize())


def instrument_label(inst: str) -> str:
    return INSTRUMENT_LABELS.get(inst, inst)


def is_sensitive(cat_doc: Doc) -> bool:
    return (
        cat_doc.get("classification") == "sensitive_personal_information"
        or cat_doc.get("severity_as") == "sensitive_personal_information"
    )


def format_locations(evidence: list[Doc], limit: int = 3) -> str:
    unique: list[str] = []
    seen: set[tuple[Any, Any]] = set()
    for e in evidence:
        key = (e.get("file"), e.get("line"))
        if key not in seen:
            seen.add(key)
            unique.append(loc(e))
    shown = ", ".join(unique[:limit])
    extra = len(unique) - limit
    if extra > 0:
        return f"{shown} (+{extra} more)"
    return shown


def format_service(name: str, purpose: str, region: str) -> str:
    clean_region = region.split(";", 1)[0].strip() if region else ""
    if clean_region.lower().startswith("not stated"):
        clean_region = ""
    details = [p for p in (purpose.strip(), clean_region) if p]
    if details:
        return f"{md_escape(name)} ({md_escape(' — '.join(details))})"
    return md_escape(name)


def render_md(r: Doc) -> str:
    m, s, inv = r["metadata"], r["summary"], r["inventory"]
    files = int(m.get("files_scanned", 0))
    files_text = f"({files} file{'s' if files != 1 else ''} scanned)"
    out: list[str] = [f"# Privacy Audit: {md_escape(m.get('repo_name', 'repository'))}", ""]

    if s["findings"]:
        gap_word = "gap" if s["findings"] == 1 else "gaps"
        out += [
            f"**{s['findings']} possible {gap_word} found** — "
            f"**{s['by_severity']['high']} High**, "
            f"**{s['by_severity']['medium']} Medium**, "
            f"**{s['by_severity']['low']} Low** *{files_text}*",
            "",
        ]
    else:
        out += [f"**No possible gaps found** *{files_text}*", ""]

    if r["findings"]:
        out += ["## At a glance", "", "| Priority | Issue | Where |", "|---|---|---|"]
        for f in r["findings"]:
            out.append(
                f"| {f['severity'].capitalize()} | {md_escape(f['title'])} | {format_locations(f['evidence'])} |"
            )
        out.append("")

    cats: list[Doc] = inv["data_categories"]
    sensitive = [c for c in cats if is_sensitive(c)]
    regular = [c for c in cats if not is_sensitive(c)]
    services = [
        format_service(str(sdk.get("name", sdk["id"])), str(sdk.get("purpose", "")), str(sdk.get("region", "")))
        for sdk in inv["sdks"]
    ] + [
        format_service(str(tp.get("name", "")), str(tp.get("purpose", "")), str(tp.get("region", "")))
        for tp in inv["third_parties_from_review"]
    ]
    if sensitive or regular or services:
        out += ["## What personal data your app handles", ""]
        if sensitive:
            out.append("- **Sensitive data:** " + ", ".join(category_label(str(c["category"])) for c in sensitive) + ".")
        if regular:
            out.append("- **Personal data:** " + ", ".join(category_label(str(c["category"])) for c in regular) + ".")
        if services:
            out.append("- **Third-party services:** " + ", ".join(services) + ".")
        out.append("")

    out += ["## Issues to address", ""]
    if not r["findings"]:
        out += ["No possible gaps were found for the code checks run.", ""]
    else:
        idx = 0
        for lvl in LEVELS:
            group = [f for f in r["findings"] if f["severity"] == lvl]
            if not group:
                continue
            out += [f"### {lvl.capitalize()} priority", ""]
            for f in group:
                idx += 1
                summary = md_escape(f["summary"]).strip()
                why = md_escape(f.get("why_it_matters", "")).strip()
                body = f"{summary} {why}" if why and why not in summary else summary
                out += [f"#### {idx}. {md_escape(f['title'])}", "", body, ""]
                if f.get("suggested_fix"):
                    out.append(f"- **Fix:** {md_escape(f['suggested_fix'])}")
                out.append(f"- **Where:** {format_locations(f['evidence'])}")
                if f.get("legal_basis"):
                    b = f["legal_basis"][0]
                    out.append(f"- **Law:** {instrument_label(b['instrument'])} Sec. {b['section']}: \"{b['quote']}\"")
                out.append("")

    if r["no_gap_found"]:
        out += ["## Checks with no issues found", ""]
        for item in r["no_gap_found"]:
            title = md_escape(item.get("title") or item["obligation"])
            out.append(f"- **{title}:** {md_escape(item['reason'])}")
        out.append("")

    if r["questions_for_your_organization"]:
        out += ["## Questions for your team", "", "These cannot be checked from code alone:", ""]
        for q in r["questions_for_your_organization"]:
            basis = q.get("legal_basis") or []
            suffix = f" *({instrument_label(basis[0]['instrument'])} Sec. {basis[0]['section']})*" if basis else ""
            out.append(f"- **{md_escape(q['question'])}**{suffix}")
        out.append("")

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
