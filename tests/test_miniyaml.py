import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ph-privacy-audit"
sys.path.insert(0, str(SKILL / "scripts"))

from miniyaml import YamlError, load, load_file  # noqa: E402


class LoadTests(unittest.TestCase):
    def test_nested_mapping_and_lists(self):
        doc = load("""
a: 1
b:
  c: two   # comment
  d: [x, "y, z", 3]
items:
  - id: one
    tags:
      - p
      - q
  - id: two
    tags: []
same_indent:
- first
- second
""")
        self.assertEqual(doc["a"], 1)
        self.assertEqual(doc["b"], {"c": "two", "d": ["x", "y, z", 3]})
        self.assertEqual(doc["items"], [{"id": "one", "tags": ["p", "q"]},
                                        {"id": "two", "tags": []}])
        self.assertEqual(doc["same_indent"], ["first", "second"])

    def test_scalars(self):
        doc = load('''
q: "has # hash: and colon \\"quoted\\" \\\\ end"
s: 'it''s'
t: true
f: false
n: null
e:
url: https://example.com/x#frag
neg: -5
ver: 1.0
''')
        self.assertEqual(doc["q"], 'has # hash: and colon "quoted" \\ end')
        self.assertEqual(doc["s"], "it's")
        self.assertIs(doc["t"], True)
        self.assertIs(doc["f"], False)
        self.assertIsNone(doc["n"])
        self.assertIsNone(doc["e"])
        self.assertEqual(doc["url"], "https://example.com/x#frag")
        self.assertEqual(doc["neg"], -5)
        self.assertEqual(doc["ver"], "1.0")

    def test_list_of_scalars_with_colon_in_quotes(self):
        self.assertEqual(load('- "a: b"\n- c\n'), ["a: b", "c"])

    def test_rejects_unsupported(self):
        bad = ["a: |\n  text\n", "a: &x 1\n", "a: {b: 1}\n", "a:\n\t- x\n",
               "a: b: c\n", "a: one\n  two\n", "a: 1\na: 2\n", 'a: "open\n',
               "a: [x, [y]]\n"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(YamlError):
                load(text)

    def test_project_data_files_parse(self):
        paths = sorted((SKILL / "references").rglob("*.yaml"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=path.name):
                self.assertIsNotNone(load_file(path))

    def test_obligations_shape(self):
        doc = load_file(SKILL / "references/ph/obligations.yaml")
        self.assertEqual(doc["jurisdiction"], "ph")
        obs = doc["obligations"]
        self.assertGreaterEqual(len(obs), 12)
        for ob in obs:
            self.assertTrue(ob["id"].startswith("PH-DPA-"))
            for basis in ob["legal_basis"]:
                self.assertTrue(basis["quote"])


if __name__ == "__main__":
    unittest.main()
