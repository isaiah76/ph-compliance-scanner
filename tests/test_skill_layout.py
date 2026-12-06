from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/ph-privacy-audit"


def skill_version() -> str | None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            m = re.search(
                r"(?m)^metadata:\s*\n(?:[ \t]+[^\n]*\n)*?[ \t]+version:\s*[\"']?([^\"'\s#]+)",
                text[4:end],
            )
            if m:
                return m.group(1)
    return None


class SkillLayoutTests(unittest.TestCase):
    def test_skill_is_self_contained(self):
        self.assertTrue((SKILL / "SKILL.md").is_file())
        self.assertFalse((SKILL / "SKILL.md").is_symlink())
        for name in ("scripts", "references", "agents", "assets"):
            d = SKILL / name
            with self.subTest(name=name):
                self.assertTrue(d.is_dir())
                self.assertFalse(d.is_symlink())
        for dirpath, dirnames, filenames in os.walk(SKILL):
            for entry in dirnames + filenames:
                p = Path(dirpath) / entry
                self.assertFalse(p.is_symlink(), f"unexpected symlink inside skill: {p}")

    def test_no_root_symlinks_and_claude_agents_exist(self):
        for name in ("scripts", "references", "agents"):
            self.assertFalse((ROOT / name).exists(), f"unexpected root path: {name}")
            self.assertFalse((ROOT / name).is_symlink(), f"unexpected root symlink: {name}")
        claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        agents = claude.get("agents")
        self.assertIsInstance(agents, list)
        self.assertTrue(agents)
        for rel in agents:
            self.assertTrue(rel.startswith("./") and rel.endswith(".md"), rel)
            target = ROOT / rel[2:]
            self.assertTrue(target.is_file(), f"missing plugin agent: {rel}")
            self.assertFalse(target.is_symlink(), f"agent must not be a symlink: {rel}")

    def test_plain_copy_runs_and_reports_version(self):
        """A plain copy of the skill folder (no -L needed) works and reports tool_version."""
        expected_version = skill_version()
        self.assertIsNotNone(expected_version)
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "ph-privacy-audit"
            shutil.copytree(SKILL, skill, symlinks=True,
                            ignore=shutil.ignore_patterns("__pycache__"))
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "a.py").write_text("email = request.form['email']\n")
            subprocess.run([sys.executable, str(skill / "scripts/build_inventory.py"), str(repo)],
                           check=True, capture_output=True)
            inv = json.loads((repo / "ph-compliance-report/inventory.json").read_text())
            self.assertIn("email", {c["category"] for c in inv["data_categories"]})
            self.assertEqual(inv["metadata"]["tool_version"], expected_version)

    def test_manifests_share_version(self):
        ver = skill_version()
        self.assertTrue(ver)
        claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        cursor = json.loads((ROOT / ".cursor-plugin/plugin.json").read_text(encoding="utf-8"))
        agy = json.loads((ROOT / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(claude["version"], ver)
        self.assertEqual(cursor["version"], ver)
        self.assertEqual(agy["version"], ver)
        self.assertFalse((ROOT / "gemini-extension.json").exists())
        for rel in (claude["icon"], cursor["logo"], agy["logo"]):
            path_str = rel[2:] if rel.startswith("./") else rel
            icon_path = ROOT / path_str
            self.assertTrue(icon_path.is_file(), f"missing manifest icon: {rel}")
            self.assertFalse(icon_path.is_symlink(), f"manifest icon must not be a symlink: {rel}")


if __name__ == "__main__":
    unittest.main()
