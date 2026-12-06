import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/ph-privacy-audit/scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from detect_sdks import Detector  # noqa: E402
from test_find_personal_data import make_repo  # noqa: E402

FILES = {
    "web/package.json": """{
  "name": "shop",
  "dependencies": {
    "@sentry/react": "^8.0.0",
    "mixpanel-browser": "2.50.0"
  },
  "devDependencies": {
    "@stripe/stripe-js": "^4.0.0"
  }
}
""",
    "api/requirements.txt": "# deps\nDjango==5.0\nsentry-sdk[django]==2.0\nXendit_Python>=3\n",
    "api/pyproject.toml": '[project]\ndependencies = [\n  "posthog>=3",\n  "requests",\n]\n',
    "android/app/build.gradle.kts": """dependencies {
    implementation("com.google.firebase:firebase-analytics-ktx:21.0.0")
    // implementation("com.appsflyer:af-android-sdk:6.0.0")
    implementation(libs.play.services.ads)
}
""",
    "android/gradle/libs.versions.toml": '[libraries]\nplay-services-ads = { group = "com.google.android.gms", name = "play-services-ads", version = "23.0.0" }\n',
    "server/pom.xml": """<dependencies>
  <dependency>
    <groupId>com.stripe</groupId>
    <artifactId>stripe-java</artifactId>
  </dependency>
</dependencies>
""",
    "web/index.html": """<script src="https://connect.facebook.net/en_US/fbevents.js"></script>
<script>fbq('init', '123');</script>
<script src="https://static.hotjar.com/c/hotjar-1.js"></script>
""",
    "api/pay.py": "r = requests.post('https://api.paymongo.com/v1/payment_intents')\n",
}


class DetectSdkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with make_repo(FILES) as d:
            cls.out = Detector().scan(d)
        cls.by_id = {s["id"]: s for s in cls.out["sdks"]}

    def ev(self, sdk):
        return {(e["file"], e["line"], e["via"]) for e in self.by_id[sdk]["evidence"]}

    def test_npm(self):
        self.assertIn(("web/package.json", 4, "npm"), self.ev("sentry"))
        self.assertIn(("web/package.json", 5, "npm"), self.ev("mixpanel"))
        self.assertTrue(any(e["dev"] for e in self.by_id["stripe"]["evidence"]))

    def test_python(self):
        self.assertIn(("api/requirements.txt", 3, "pypi"), self.ev("sentry"))
        self.assertIn(("api/requirements.txt", 4, "pypi"), self.ev("xendit"))
        self.assertIn(("api/pyproject.toml", 3, "pypi"), self.ev("posthog"))

    def test_maven(self):
        self.assertIn(("android/app/build.gradle.kts", 2, "maven"), self.ev("firebase_analytics"))
        self.assertNotIn("appsflyer", self.by_id)
        self.assertIn(("android/gradle/libs.versions.toml", 2, "maven"), self.ev("google_mobile_ads"))
        self.assertIn(("server/pom.xml", 4, "maven"), self.ev("stripe"))

    def test_hosts_and_code(self):
        self.assertIn(("web/index.html", 1, "script_host"), self.ev("meta_pixel"))
        self.assertIn(("web/index.html", 2, "code"), self.ev("meta_pixel"))
        self.assertIn(("web/index.html", 3, "script_host"), self.ev("hotjar"))
        self.assertIn(("api/pay.py", 1, "script_host"), self.ev("paymongo"))

    def test_entry_carries_catalog_fields(self):
        mp = self.by_id["mixpanel"]
        self.assertEqual(mp["purpose"], "analytics")
        self.assertTrue(mp["tracker"])
        self.assertTrue(mp["sources"])
        self.assertFalse(mp["dev_only"])

    def test_no_false_sdks(self):
        self.assertNotIn("segment", self.by_id)

    def test_ignores_commented_sdks_and_keeps_hits(self):
        files = {
            "web/index.html": (
                "<!-- <script src=\"https://connect.facebook.net/en_US/fbevents.js\"></script> -->\n"
                "<!-- multi-line\n"
                "<script src=\"https://static.hotjar.com/c/hotjar-1.js\"></script>\n"
                "-->\n"
            ),
            "web/app.js": (
                "// fbq('init', '123');\n"
                "/*\n"
                "mixpanel.init('tok');\n"
                "*/\n"
            ),
            "api/app.py": "# requests.post('https://api.paymongo.com/v1/payment_intents')\n",
        }
        with make_repo(files) as d:
            det = Detector()
            out = det.scan(d)
        self.assertEqual(out["sdks"], [])
        self.assertEqual(det.hits, [])

    def test_result_does_not_mutate_hits(self):
        with make_repo({"web/index.html": '<script src="https://static.hotjar.com/c/hotjar-1.js"></script>\n'}) as d:
            det = Detector()
            first = det.scan(d)
            second = det.result(1)
        self.assertEqual(first, second)
        self.assertIn("sdk", det.hits[0])


if __name__ == "__main__":
    unittest.main()
