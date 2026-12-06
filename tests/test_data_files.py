import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ph-privacy-audit"
sys.path.insert(0, str(SKILL / "scripts"))

from miniyaml import load_file  # noqa: E402

REGEX_KEYS = {"field_names", "exact_names", "line_patterns", "path_patterns"}


def _regexes(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in REGEX_KEYS:
                yield from value
            else:
                yield from _regexes(value)
    elif isinstance(node, list):
        for item in node:
            yield from _regexes(item)


class DataFileTests(unittest.TestCase):
    def test_all_regexes_compile(self):
        for name in ("data-categories.yaml", "code-signals.yaml", "sdk-catalog.yaml"):
            path = SKILL / "references/common" / name
            if not path.exists():
                continue
            for pattern in _regexes(load_file(path)):
                with self.subTest(file=name, pattern=pattern):
                    re.compile(pattern, re.I)

    def test_category_ids_unique(self):
        ids = [c["id"] for c in load_file(SKILL / "references/common/data-categories.yaml")["categories"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_ph_classification_covers_every_category(self):
        cats = {c["id"] for c in load_file(SKILL / "references/common/data-categories.yaml")["categories"]}
        doc = load_file(SKILL / "references/ph/classification.yaml")
        classified = [c["category"] for c in doc["classifications"]]
        self.assertEqual(len(classified), len(set(classified)))
        self.assertEqual(set(classified), cats)
        allowed = {"personal_information", "sensitive_personal_information",
                   "ambiguous", "not_personal_information"}
        for entry in doc["classifications"]:
            with self.subTest(category=entry["category"]):
                self.assertIn(entry["classification"], allowed)
                self.assertTrue(set(entry["basis"]) <= set(doc["bases"]))
                self.assertIn(entry["status"], {"draft", "approved"})

    def test_sdk_catalog_shape(self):
        cats = {c["id"] for c in load_file(SKILL / "references/common/data-categories.yaml")["categories"]}
        sdks = load_file(SKILL / "references/common/sdk-catalog.yaml")["sdks"]
        ids = [s["id"] for s in sdks]
        self.assertEqual(len(ids), len(set(ids)))
        purposes = {"analytics", "advertising", "attribution", "session_replay",
                    "crash_reporting", "auth", "payments", "maps", "chat", "push",
                    "messaging", "tag_manager", "cmp"}
        for sdk in sdks:
            with self.subTest(sdk=sdk["id"]):
                self.assertIn(sdk["purpose"], purposes)
                self.assertIsInstance(sdk["tracker"], bool)
                self.assertTrue(set(sdk["data_categories"]) <= cats)
                self.assertTrue(sdk["region"])
                self.assertTrue(sdk["sources"])
                self.assertTrue(all(u.startswith("https://") for u in sdk["sources"]))
                self.assertTrue(set(sdk["packages"] or {}) <= {"npm", "pypi", "maven"})
                for maven in (sdk["packages"] or {}).get("maven", []):
                    self.assertRegex(maven, r"^[\w.-]+:[\w.-]+$")
                self.assertTrue(sdk["packages"] or sdk["script_hosts"] or sdk["line_patterns"])


class NoticeTemplateTests(unittest.TestCase):
    def test_template_covers_irr_items(self):
        text = (SKILL / "assets/privacy-notice-template.md").read_text()
        for item in "abcdefghi":
            self.assertIn(f"34(a)(2)({item})", text)
        self.assertIn("[[TO CONFIRM", text)


if __name__ == "__main__":
    unittest.main()
