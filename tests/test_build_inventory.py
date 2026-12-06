import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/ph-privacy-audit/scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from build_inventory import build, git_commit, main  # noqa: E402
from detect_consent_flow import ConsentScanner  # noqa: E402
from detect_sdks import Detector  # noqa: E402
from find_personal_data import Scanner  # noqa: E402
from test_find_personal_data import make_repo  # noqa: E402

SHA = "0123456789abcdef0123456789abcdef01234567"
FILES = {
    "app/models.py": "class User(models.Model):\n    email = models.EmailField()\n    sss_no = models.CharField()\n",
    "web/index.html": '<script src="https://www.googletagmanager.com/gtag/js?id=G-X1"></script>\n',
    "web/package.json": '{"dependencies": {"mixpanel-browser": "2"}}\n',
    "tests/test_a.py": "email = 'a@b.c'\n",
    ".git/HEAD": "ref: refs/heads/main\n",
    ".git/refs/heads/main": SHA + "\n",
}


class GitCommitTests(unittest.TestCase):
    def test_loose_ref(self):
        with make_repo({".git/HEAD": "ref: refs/heads/dev\n", ".git/refs/heads/dev": SHA}) as d:
            self.assertEqual(git_commit(d), (SHA, "dev"))

    def test_packed_ref(self):
        with make_repo({".git/HEAD": "ref: refs/heads/main\n",
                        ".git/packed-refs": f"# pack-refs\n{SHA} refs/heads/main\n"}) as d:
            self.assertEqual(git_commit(d), (SHA, "main"))

    def test_detached_and_missing(self):
        with make_repo({".git/HEAD": SHA + "\n"}) as d:
            self.assertEqual(git_commit(d), (SHA, None))
        with make_repo({"a.txt": ""}) as d:
            self.assertEqual(git_commit(d), (None, None))


class BuildTests(unittest.TestCase):
    def test_inventory(self):
        with make_repo(FILES) as d:
            inv, pd, sdks, consent = build(d)
        meta = inv["metadata"]
        self.assertEqual(meta["commit"], SHA)
        self.assertEqual(meta["branch"], "main")
        self.assertEqual(meta["jurisdiction"], "ph")
        self.assertEqual(meta["network_calls"], 0)
        self.assertTrue(meta["scan_date"].endswith("+00:00"))
        cats = {c["category"]: c for c in inv["data_categories"]}
        self.assertEqual(cats["gov_id_ph"]["classification"], "sensitive_personal_information")
        self.assertTrue(cats["gov_id_ph"]["identity_fraud_data"])
        self.assertEqual(cats["email"]["occurrences"], 2)
        self.assertEqual(cats["email"]["occurrences_outside_tests"], 1)
        self.assertFalse(any(e["in_test"] for e in cats["email"]["evidence"]))
        self.assertEqual({s["id"] for s in inv["sdks"]}, {"google_analytics", "mixpanel"})
        self.assertEqual(inv["consent"]["trackers_ungated"], 1)
        hosts = {h["host"]: h for h in inv["outbound_hosts"]}
        self.assertIsNone(hosts["www.googletagmanager.com"]["sdk"])  # host shared by GA4 and GTM, so not mapped
        json.dumps(inv)

    def test_main_writes_files(self):
        with make_repo(FILES) as d:
            out = Path(d) / "report"
            main([d, "--out-dir", str(out)])
            names = sorted(p.name for p in out.iterdir())
            self.assertEqual(names, ["consent.json", "inventory.json", "personal_data.json", "sdks.json"])

    def test_single_pass_matches_standalone_scanners(self):
        files = dict(FILES, **{"README.md": "Docs mention https://static.hotjar.com/c/hotjar-1.js\n"})
        with make_repo(files) as d:
            _inv, pd, sdks, consent = build(d)
            self.assertEqual(pd, Scanner().scan(d))
            self.assertEqual(sdks, Detector().scan(d))
            self.assertEqual(consent, ConsentScanner().scan(d))


if __name__ == "__main__":
    unittest.main()
