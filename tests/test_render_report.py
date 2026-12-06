import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ph-privacy-audit"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from build_inventory import main as build_main  # noqa: E402
from miniyaml import load_file  # noqa: E402
from render_report import Problems, build_report, main, render_md  # noqa: E402
from test_find_personal_data import make_repo  # noqa: E402
from verify_citations import Verifier  # noqa: E402

OBS = load_file(SKILL / "references/ph/obligations.yaml")["obligations"]
CODE_OBS = [o["id"] for o in OBS if o["status"] == "approved" and o["detectability"] != "organizational"]
FILES = {"app/signup.html": '<form>\n  <input name="email" type="email">\n  <input name="mobileNumber">\n</form>\n'}


def findings(**over):
    doc = {
        "findings": [{
            "obligation": "PH-DPA-NOTICE-001",
            "summary": "Personal data is collected at app/signup.html:2, but no privacy notice was found in the codebase.",
            "severity": "high", "confidence": "medium",
            "evidence": [{"file": "app/signup.html", "line": 2, "snippet": '<input name="email">', "role": "collection point"}],
            "searches": [{"query": "privacy", "result": "no matches"}],
        }],
        "not_applicable": [{"obligation": o, "reason": "test"} for o in CODE_OBS if o != "PH-DPA-NOTICE-001"],
    }
    doc.update(over)
    return doc


class RenderTests(unittest.TestCase):
    def run_build(self, d, doc):
        out = Path(d) / "ph-compliance-report"
        build_main([d])
        (out / "findings.json").write_text(json.dumps(doc))
        return out

    def test_valid_report(self):
        with make_repo(FILES) as d:
            out = self.run_build(d, findings())
            (out / "scanner_review.json").write_text(json.dumps({
                "false_positives": [{"category": "phone", "file": "app/signup.html", "line": 3, "reason": "test"}],
                "additions": [{"category": "name", "file": "app/signup.html", "line": 1, "context": "form", "snippet": "<form>", "reason": "x"}],
                "scope_notes": ["Mobile app not included."],
            }))
            self.assertEqual(main([d]), 0)
            report = json.loads((out / "report.json").read_text())
            md = (out / "report.md").read_text()
            check = Verifier("ph")
            check.md_file(out / "report.md")
        f = report["findings"][0]
        self.assertEqual(f["id"], "F-001")
        self.assertEqual(f["legal_basis"][0]["instrument"], "IRR-AMENDED")
        self.assertTrue(f["legal_basis"][0]["quote"])
        cats = {c["category"] for c in report["inventory"]["data_categories"]}
        self.assertIn("name", cats)
        self.assertNotIn("phone", cats)
        self.assertEqual(report["metadata"]["legal_source_snapshot"], "2026-12-05")
        self.assertTrue(report["questions_for_your_organization"])
        self.assertIn("Mobile app not included.", report["summary"]["scope_notes"])
        self.assertNotIn("disclaimer", report)
        self.assertNotIn("disclaimer", md.lower())
        self.assertNotIn("limitations", md.lower())
        self.assertIn("# Privacy Audit:", md)
        self.assertIn("## High priority", md)
        self.assertIn("### 1. ", md)
        self.assertIn("**Fix:**", md)
        self.assertIn("**Law:** DPA IRR Sec. 34(a)(2): \"", md)
        self.assertIn("## Questions for your team", md)
        self.assertNotIn("## At a glance", md)
        self.assertNotIn("## What personal data", md)
        self.assertNotIn("**Where:**", md)
        self.assertNotIn("`app/signup.html:2`", md)
        self.assertNotIn("Outbound hosts", md)
        self.assertNotIn("Third parties", md)
        self.assertNotIn("Data inventory", md)
        self.assertNotIn("Skipped directories", md)
        self.assertNotIn("node_modules", md)
        self.assertNotIn("PH-DPA-SEC-001", md)
        self.assertNotIn("Search `", md)
        self.assertEqual(check.problems, [])

    def test_rejects_bad_findings(self):
        bad = findings(findings=[
            {"obligation": "PH-DPA-NOPE", "summary": "x", "severity": "high", "confidence": "high",
             "evidence": [{"file": "app/signup.html", "line": 1}]},
            {"obligation": "PH-DPA-ORG-001", "summary": "x", "severity": "high", "confidence": "high",
             "evidence": [{"file": "app/signup.html", "line": 1}]},
            {"obligation": "PH-DPA-NOTICE-001", "summary": "x", "severity": "critical", "confidence": "high",
             "evidence": [{"file": "app/signup.html", "line": 99}, {"file": "../etc/passwd", "line": 1}]},
        ])
        with make_repo(FILES) as d:
            out = self.run_build(d, bad)
            with self.assertRaises(Problems) as ctx:
                build_report(Path(d), out, "ph", out / "findings.json")
        text = "\n".join(ctx.exception.problems)
        self.assertIn("unknown obligation 'PH-DPA-NOPE'", text)
        self.assertIn("organizational obligations go in questions", text)
        self.assertIn("severity must be one of", text)
        self.assertIn("line 99 out of range", text)
        self.assertIn("file not found in repo: ../etc/passwd", text)

    def test_rejects_banned_wording(self):
        doc = findings()
        doc["findings"][0]["summary"] = "The signup flow violates the notice rule."
        with make_repo(FILES) as d:
            out = self.run_build(d, doc)
            with self.assertRaises(Problems) as ctx:
                build_report(Path(d), out, "ph", out / "findings.json")
        self.assertIn('banned wording "violates"', ctx.exception.problems[0])

    def test_requires_every_code_obligation(self):
        with make_repo(FILES) as d:
            out = self.run_build(d, findings(not_applicable=[]))
            with self.assertRaises(Problems) as ctx:
                build_report(Path(d), out, "ph", out / "findings.json")
        self.assertIn("not evaluated", ctx.exception.problems[-1])
        self.assertIn("PH-DPA-SEC-001", ctx.exception.problems[-1])

    def test_empty_findings_wording(self):
        with make_repo(FILES) as d:
            out = self.run_build(d, findings(findings=[], not_applicable=[{"obligation": o, "reason": "t"} for o in CODE_OBS]))
            md = render_md(build_report(Path(d), out, "ph", out / "findings.json"))
        self.assertIn("**No possible gaps found**", md)
        self.assertIn("No possible gaps were found for the code checks run.", md)
        self.assertNotIn("disclaimer", md.lower())
        self.assertNotIn("limitations", md.lower())

    def test_severity_grouping_and_no_gap_found(self):
        extra_files = {
            "app/intake.py": (
                "email = request.form['email']\n"
                "diagnosis = request.form['diagnosis']\n"
            ),
        }
        doc = {
            "findings": [
                {
                    "obligation": "PH-DPA-SEC-003",
                    "summary": "Email addresses are written to application logs.",
                    "why_it_matters": "Logs are often shared widely.",
                    "severity": "medium",
                    "confidence": "high",
                    "evidence": [{"file": "app/intake.py", "line": 1}],
                },
                {
                    "obligation": "PH-DPA-NOTICE-001",
                    "summary": "The intake form collects personal details without a privacy notice.",
                    "why_it_matters": "Visitors cannot see who collects their data.",
                    "severity": "high",
                    "confidence": "high",
                    "evidence": [{"file": "app/intake.py", "line": 1}, {"file": "app/intake.py", "line": 2}],
                },
            ],
            "no_gap_found": [{
                "obligation": "PH-DPA-SEC-001",
                "reason": "All external endpoints use HTTPS.",
                "evidence": [{"file": "app/intake.py", "line": 1}],
            }],
            "not_applicable": [
                {"obligation": o, "reason": "test"}
                for o in CODE_OBS
                if o not in {"PH-DPA-NOTICE-001", "PH-DPA-SEC-003", "PH-DPA-SEC-001"}
            ],
        }
        with make_repo(extra_files) as d:
            out = self.run_build(d, doc)
            self.assertEqual(main([d]), 0)
            report = json.loads((out / "report.json").read_text())
            md = (out / "report.md").read_text()
            check = Verifier("ph")
            check.md_file(out / "report.md")
        self.assertEqual(check.problems, [])
        self.assertIn("app/intake.py", {e["file"] for e in report["findings"][0]["evidence"]})
        self.assertTrue(report["inventory"]["data_categories"])
        self.assertIn("## High priority\n\n### 1. ", md)
        self.assertIn("## Medium priority\n\n### 2. ", md)
        self.assertIn("## Checks with no issues found", md)
        self.assertIn("- **Encrypt personal data in transit and at rest:** All external endpoints use HTTPS.", md)
        self.assertNotIn("**Where:**", md)
        self.assertNotIn("What personal data your app handles", md)
        self.assertNotIn("PH-DPA-SEC-001", md)
        self.assertNotIn("PH-DPA-CONSENT-001", md)

    def test_rejects_contradictory_duplicate_and_org_verdicts(self):
        doc = findings(
            no_gap_found=[
                {"obligation": "PH-DPA-NOTICE-001", "reason": "x", "evidence": [{"file": "app/signup.html", "line": 1}]},
                {"obligation": "PH-DPA-SEC-001", "reason": "x", "evidence": [{"file": "app/signup.html", "line": 1}]},
                {"obligation": "PH-DPA-SEC-001", "reason": "dup", "evidence": [{"file": "app/signup.html", "line": 1}]},
                {"obligation": "PH-DPA-ORG-001", "reason": "org", "evidence": [{"file": "app/signup.html", "line": 1}]},
            ],
            not_applicable=[
                {"obligation": o, "reason": "test"} for o in CODE_OBS if o != "PH-DPA-NOTICE-001"
            ] + [
                {"obligation": "PH-DPA-SEC-002", "reason": "dup_na"},
                {"obligation": "PH-DPA-ORG-002", "reason": "org_na"},
            ],
        )
        with make_repo(FILES) as d:
            out = self.run_build(d, doc)
            with self.assertRaises(Problems) as ctx:
                build_report(Path(d), out, "ph", out / "findings.json")
        text = "\n".join(ctx.exception.problems)
        self.assertIn("no_gap_found[0] (PH-DPA-NOTICE-001): also listed under findings", text)
        self.assertIn("no_gap_found[2] (PH-DPA-SEC-001): duplicate entry in no_gap_found", text)
        self.assertIn("no_gap_found[3] (PH-DPA-ORG-001): organizational obligations go in questions, not no_gap_found", text)
        self.assertIn("not_applicable[", text)
        self.assertIn("(PH-DPA-SEC-001): also listed under no_gap_found", text)
        self.assertIn("(PH-DPA-SEC-002): duplicate entry in not_applicable", text)
        self.assertIn("(PH-DPA-ORG-002): organizational obligations go in questions, not not_applicable", text)

    def test_rejects_boolean_evidence_line(self):
        doc = findings()
        doc["findings"][0]["evidence"][0]["line"] = True
        with make_repo(FILES) as d:
            out = self.run_build(d, doc)
            with self.assertRaises(Problems) as ctx:
                build_report(Path(d), out, "ph", out / "findings.json")
        self.assertIn('needs "file" (string) and "line" (integer)', ctx.exception.problems[0])

    def test_rejects_invalid_scanner_review(self):
        with make_repo(FILES) as d:
            out = self.run_build(d, findings())
            (out / "scanner_review.json").write_text(json.dumps({
                "additions": [
                    {"category": "nope", "file": "app/signup.html", "line": 99},
                ],
                "third_parties": [
                    {"name": "", "file": "missing.js", "line": 1},
                ],
            }))
            with self.assertRaises(Problems) as ctx:
                build_report(Path(d), out, "ph", out / "findings.json")
        text = "\n".join(ctx.exception.problems)
        self.assertIn("scanner_review.json additions[0]: unknown category 'nope'", text)
        self.assertIn("scanner_review.json additions[0]: line 99 out of range", text)
        self.assertIn("scanner_review.json third_parties[0]: name is required", text)
        self.assertIn("scanner_review.json third_parties[0]: file not found in repo: missing.js", text)

    def test_rejects_banned_wording_in_review_third_parties(self):
        with make_repo(FILES) as d:
            out = self.run_build(d, findings())
            (out / "scanner_review.json").write_text(json.dumps({
                "third_parties": [
                    {"name": "Acme", "purpose": "compliance tracking", "region": "US"},
                ],
            }))
            with self.assertRaises(Problems) as ctx:
                build_report(Path(d), out, "ph", out / "findings.json")
        self.assertIn('banned wording "compliance"', ctx.exception.problems[0])


if __name__ == "__main__":
    unittest.main()
