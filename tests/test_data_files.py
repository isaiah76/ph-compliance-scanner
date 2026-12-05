import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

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
            path = ROOT / "references/common" / name
            if not path.exists():
                continue
            for pattern in _regexes(load_file(path)):
                with self.subTest(file=name, pattern=pattern):
                    re.compile(pattern, re.I)

    def test_category_ids_unique(self):
        ids = [c["id"] for c in load_file(ROOT / "references/common/data-categories.yaml")["categories"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_ph_classification_covers_every_category(self):
        cats = {c["id"] for c in load_file(ROOT / "references/common/data-categories.yaml")["categories"]}
        doc = load_file(ROOT / "references/ph/classification.yaml")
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


if __name__ == "__main__":
    unittest.main()
