import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/ph-privacy-audit/scripts"))

import run_evals  # noqa: E402


class DeterministicEvalTests(unittest.TestCase):
    def test_all_fixtures_pass(self):
        for exp in run_evals.load_expected(None):
            with self.subTest(fixture=exp["fixture"]):
                r = run_evals.score_inventory(exp)
                self.assertEqual(r["failures"], [])
                self.assertEqual(r["category_recall"], 1.0)

    def test_expected_files_match_fixtures(self):
        names = {e["fixture"] for e in run_evals.load_expected(None)}
        dirs = {p.name for p in run_evals.FIXTURES.iterdir() if p.is_dir()}
        self.assertEqual(names, dirs)


class ReportScoringTests(unittest.TestCase):
    def test_grades_recall_false_positive_and_evidence(self):
        exp = next(e for e in run_evals.load_expected("fx-no-rights"))
        report = {"metadata": {"jurisdiction": "ph"}, "findings": [
            {"id": "F-001", "obligation": "PH-DPA-RIGHTS-001", "severity": "medium",
             "evidence": [{"file": "app/main.py", "line": 27}]},
            {"id": "F-002", "obligation": "PH-DPA-SEC-002", "severity": "high",
             "evidence": [{"file": "app/main.py", "line": 9999}]},
        ]}
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "fx-no-rights"
            out.mkdir()
            (out / "report.json").write_text(json.dumps(report))
            r = run_evals.score_report(exp, Path(d))
            with redirect_stdout(io.StringIO()):
                ok = run_evals.print_reports([r])
        status = {x["obligation"]: x["status"] for x in r["required"]}
        self.assertEqual(status, {"PH-DPA-RIGHTS-001": "found", "PH-DPA-RIGHTS-002": "missed"})
        self.assertEqual([f["id"] for f in r["false_positives"]], ["F-002"])
        self.assertEqual(r["evidence_problems"], ["F-002: app/main.py:9999"])
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
