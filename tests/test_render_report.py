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
        self.assertIn("`app/signup.html:2`", md)
        self.assertIn("Questions for your organization", md)
        self.assertTrue(md.rstrip().endswith(report["disclaimer"]))
        self.assertNotRegex(md.lower(), r"\b(non-)?compliant\b")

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
        self.assertIn("This is not a statement that the code meets them.", md)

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
