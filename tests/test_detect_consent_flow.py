import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/ph-privacy-audit/scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from detect_consent_flow import ConsentScanner  # noqa: E402
from test_find_personal_data import make_repo  # noqa: E402

UNGATED = {
    "index.html": """<html><head>
<script src="https://connect.facebook.net/en_US/fbevents.js"></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-ABC123"></script>
</head><body>
<div id="cookie-banner">We use cookies. <button id="accept-all">Accept all</button></div>
<form>
  <input type="checkbox" name="marketing_emails" checked> Send me offers
  <label><input type="checkbox" name="agree"> I agree to the Terms of Service and to receive marketing from partners</label>
  <p>By signing up, you agree to our Privacy Policy.</p>
</form>
</body></html>
""",
    "models.py": "class Profile(models.Model):\n    newsletter_opt_in = models.BooleanField(default=True)\n",
}

GATED = {
    "index.html": """<script src="https://consent.cookiebot.com/uc.js" data-cbid="x"></script>
<script type="text/plain" data-cookieconsent="statistics" src="https://static.hotjar.com/c/hotjar-1.js"></script>
<button>Reject all</button><a>Manage preferences</a>
""",
    "app.js": """import posthog from 'posthog-js'
export function start(prefs) {
  if (prefs.analyticsConsent) {
    posthog.init('phc_x', { api_host: 'https://eu.i.posthog.com' })
  }
}
export const withdrawConsent = () => posthog.opt_out_capturing()
""",
    "models.py": "class Consent(models.Model):\n    marketing_consent = models.BooleanField(default=False)\n    consented_at = models.DateTimeField()\n",
}


class ConsentFlowTests(unittest.TestCase):
    def scan(self, files):
        with make_repo(files) as d:
            return ConsentScanner().scan(d)

    def test_ungated_site(self):
        out = self.scan(UNGATED)
        trackers = {(t["sdk"], t["line"], t["gated"]) for t in out["trackers"]}
        self.assertIn(("meta_pixel", 2, False), trackers)
        self.assertIn(("google_analytics", 3, False), trackers)
        self.assertFalse(out["summary"]["cmp_found"])
        self.assertTrue(out["summary"]["banner_found"])
        self.assertEqual(out["summary"]["trackers_ungated"], len(out["trackers"]))
        self.assertTrue(out["choices"]["accept_all"])
        self.assertFalse(out["summary"]["has_reject_choice"])
        kinds = {(p["file"], p["line"], p["kind"]) for p in out["pre_ticked"]}
        self.assertIn(("index.html", 7, "checked_box"), kinds)
        self.assertNotIn(("index.html", 8, "checked_box"), kinds)
        self.assertIn(("models.py", 2, "default_true"), kinds)
        self.assertEqual([b["line"] for b in out["bundled"]], [8])
        self.assertEqual([i["line"] for i in out["implied"]], [9])

    def test_gated_site(self):
        out = self.scan(GATED)
        self.assertTrue(out["summary"]["cmp_found"])
        by_sdk = {t["sdk"]: t for t in out["trackers"]}
        self.assertTrue(by_sdk["hotjar"]["gated"])
        self.assertTrue(by_sdk["posthog"]["gated"])
        self.assertEqual(by_sdk["posthog"]["gate"]["line"], 3)
        self.assertEqual(out["summary"]["trackers_ungated"], 0)
        self.assertTrue(out["summary"]["has_reject_choice"])
        self.assertTrue(out["summary"]["has_preferences"])
        self.assertIn("statistics", out["summary"]["purposes"])
        self.assertIn("marketing_consent", out["summary"]["purposes"])
        self.assertNotIn("consented_at", out["summary"]["purposes"])
        self.assertTrue(any(w["file"] == "app.js" for w in out["withdrawal"]))
        self.assertTrue(any(r["line"] == 3 for r in out["consent_records"]))
        self.assertEqual(out["pre_ticked"], [])

    def test_gated_script_file_and_sql_default(self):
        out = self.scan({
            "public/index.html": '<script type="text/plain" data-category="analytics" src="/js/analytics.js"></script>\n',
            "public/js/analytics.js": "posthog.init('k', { api_host: 'https://eu.i.posthog.com' })\n",
            "schema.sql": "CREATE TABLE s (marketing_opt_in BOOLEAN NOT NULL DEFAULT TRUE);\n",
        })
        t = out["trackers"][0]
        self.assertTrue(t["gated"])
        self.assertEqual((t["gate"]["file"], t["gate"]["line"]), ("public/index.html", 1))
        self.assertEqual(out["summary"]["pre_ticked"], 1)
        self.assertEqual(out["pre_ticked"][0]["kind"], "default_true")


if __name__ == "__main__":
    unittest.main()
