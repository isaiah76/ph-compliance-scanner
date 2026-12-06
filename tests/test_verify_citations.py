import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/ph-privacy-audit/scripts"))

from verify_citations import Verifier, verify  # noqa: E402

GOOD = {
    "instrument": "IRR-AMENDED",
    "section": "18(a)",
    "anchor": "regulations/irr-ra-10173-as-amended.md#irr-amended-sec-18",
    "quote": "The data subject must be aware of the nature, purpose, and extent of the processing of his or her personal data",
}


class CitationTests(unittest.TestCase):
    def check(self, **over):
        v = Verifier("ph")
        v.citation(dict(GOOD, **over), "t")
        return v.problems

    def test_bundled_references_pass(self):
        v = verify("ph", [])
        self.assertEqual(v.problems, [])
        self.assertGreaterEqual(v.checked, 40)

    def test_good_citation_and_whitespace(self):
        self.assertEqual(self.check(), [])
        self.assertEqual(self.check(quote=GOOD["quote"].replace(" ", "\n  ")), [])

    def test_failures(self):
        self.assertIn("quote not found", self.check(quote=GOOD["quote"].replace("aware", "informed"))[0])
        self.assertIn("anchor not found", self.check(anchor="regulations/irr-ra-10173-as-amended.md#irr-amended-sec-999")[0])
        self.assertIn("reference file not found", self.check(anchor="regulations/nope.md#x")[0])
        self.assertIn("reference file not found", self.check(anchor="../common/data-categories.yaml#x")[0])
        self.assertIn("does not match anchor", self.check(section="19(a)")[0])
        self.assertIn("missing quote", self.check(quote="")[0])
        # quote exists in the file but in another section
        other = "Personal Data shall not be retained longer than necessary."
        self.assertIn("quote not found", self.check(quote=other)[0])

    def test_instrument_must_map_to_one_file(self):
        v = Verifier("ph")
        v.citation(GOOD, "a")
        v.citation(dict(GOOD, anchor="statutes/ra-10173.md#ra-10173-sec-16", section="16"), "b")
        self.assertTrue(any("points to statutes/ra-10173.md" in p for p in v.problems))


class WordingTests(unittest.TestCase):
    def run_files(self, files):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for name, text in files.items():
                p = Path(d) / name
                p.write_text(text)
                paths.append(p)
            return verify("ph", paths).problems

    def test_json_authored_fields_only(self):
        doc = {"findings": [{
            "summary": "The signup flow is non-compliant.",
            "evidence": [{"file": "a.js", "line": 1, "snippet": "const compliant = true"}],
            "legal_basis": [dict(GOOD)],
        }], "metadata": {"repo_name": "acme-compliance-tool"}}
        problems = self.run_files({"report.json": json.dumps(doc)})
        self.assertEqual(len(problems), 1)
        self.assertIn('banned wording "non-compliant"', problems[0])

    def test_json_bad_citation(self):
        doc = {"findings": [{"legal_basis": [dict(GOOD, quote="made up law")]}]}
        problems = self.run_files({"report.json": json.dumps(doc)})
        self.assertIn("quote not found", problems[0])

    def test_markdown(self):
        md = "\n".join([
            "Output goes to ph-compliance-report/.",
            "- IRR-AMENDED Sec. 99: \"processing that is unlawful\"",
            "Snippet `if (compliant)` here.",
            "<!-- this violates nothing -->",
            "```js\nconst illegal = 1\n```",
            "This app violates the law.",
            "We take compliance seriously.",
        ])
        problems = self.run_files({"report.md": md})
        self.assertEqual(len(problems), 2, problems)
        self.assertIn('"violates"', problems[0])
        self.assertIn('"compliance"', problems[1])

    def test_markdown_evidence_comments(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            repo = root / "repo"
            (repo / "web").mkdir(parents=True)
            (repo / "web/signup.html").write_text("<form>\n  <input name='email'>\n  <input name='phone'>\n</form>\n")

            good_md = root / "good.md"
            good_md.write_text(
                "We collect your email and phone.\n"
                "<!-- evidence: web/signup.html:2, web/signup.html:2-3; obligation: PH-DPA-NOTICE-002 -->\n"
                "Contact our DPO.\n"
                "<!-- evidence: not in code; obligation: PH-DPA-ORG-001 -->\n"
            )
            self.assertEqual(verify("ph", [good_md], repo=repo).problems, [])

            bad_md = root / "bad.md"
            bad_md.write_text(
                "<!-- evidence: web/signup.html:99; obligation: PH-DPA-NOPE -->\n"
                "<!-- evidence: missing.js:1 -->\n"
                "<!-- evidence: ../secret.txt:1 -->\n"
                "<!-- evidence: malformed_token -->\n"
            )
            problems = verify("ph", [bad_md], repo=repo).problems
        text = "\n".join(problems)
        self.assertIn("unknown or unapproved obligation 'PH-DPA-NOPE'", text)
        self.assertIn("evidence line web/signup.html:99 out of range", text)
        self.assertIn("evidence file not found in repo: missing.js", text)
        self.assertIn("evidence file not found in repo: ../secret.txt", text)
        self.assertIn("invalid evidence location 'malformed_token'", text)


if __name__ == "__main__":
    unittest.main()
