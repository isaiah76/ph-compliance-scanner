import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ph-privacy-audit"


class SkillLayoutTests(unittest.TestCase):
    def test_symlinks_stay_inside_plugin(self):
        for name in ("scripts", "references", "agents"):
            link = SKILL / name
            with self.subTest(name=name):
                self.assertTrue(link.is_symlink())
                self.assertFalse(os.path.isabs(os.readlink(link)))
                self.assertEqual(link.resolve(), ROOT / name)

    def test_manual_copy_runs(self):
        """A dereferenced copy of the skill folder (manual install) works on its own."""
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "ph-privacy-audit"
            shutil.copytree(SKILL, skill, symlinks=False,
                            ignore=shutil.ignore_patterns("__pycache__"))
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "a.py").write_text("email = request.form['email']\n")
            subprocess.run([sys.executable, str(skill / "scripts/build_inventory.py"), str(repo)],
                           check=True, capture_output=True)
            inv = json.loads((repo / "ph-compliance-report/inventory.json").read_text())
            self.assertIn("email", {c["category"] for c in inv["data_categories"]})


if __name__ == "__main__":
    unittest.main()
