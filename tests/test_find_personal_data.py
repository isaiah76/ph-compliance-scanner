import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/ph-privacy-audit/scripts"))

from common import iter_code_lines, mask_digits, names_in, normalize, snippet, walk  # noqa: E402
from find_personal_data import Scanner  # noqa: E402


def make_repo(files):
    tmp = tempfile.TemporaryDirectory()
    for rel, text in files.items():
        p = Path(tmp.name) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp


class CommonTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize("userEmail"), "user_email")
        self.assertEqual(normalize("user-email"), "user_email")
        self.assertEqual(normalize("USER_EMAIL"), "user_email")
        self.assertEqual(normalize("HTTPServerName"), "http_server_name")
        self.assertEqual(normalize("Date of birth"), "date_of_birth")

    def test_names_in(self):
        names = names_in('const x = form.get("Mobile number"); obj.firstName')
        self.assertIn("mobile_number", names)
        self.assertIn("first_name", names)

    def test_mask_digits(self):
        self.assertEqual(mask_digits("call 09171234567"), "call #########67")
        self.assertEqual(mask_digits("tin 123-456-789"), "tin ###-###-#89")
        self.assertEqual(mask_digits("port 8080"), "port 8080")

    def test_snippet_redact(self):
        self.assertEqual(snippet('API_KEY = "abcd1234efgh5678"', redact=True), 'API_KEY = "***"')

    def test_walk_skips(self):
        with make_repo({"src/a.py": "x", "node_modules/m/i.js": "x", ".env": "S=1",
                        "app.min.js": "x", "package-lock.json": "{}", "img.png": "x"}) as d:
            self.assertEqual([r for r, _ in walk(d)], ["src/a.py"])

    def test_iter_code_lines_block_comments(self):
        js = [
            "/* start comment",
            "const email = 'ignored@example.com';",
            "end comment */ const phone = '09171234567';",
            "const re = /*.js/;",
            "const url = 'https://example.com/*';",
        ]
        self.assertEqual(
            list(iter_code_lines("a.js", js)),
            [(3, " const phone = '09171234567';"), (4, "const re = /*.js/;"), (5, "const url = 'https://example.com/*';")],
        )
        html = [
            "<!-- old form",
            '<input name="email">',
            "-->",
            '<input name="fullName">',
        ]
        self.assertEqual(list(iter_code_lines("a.html", html)), [(4, '<input name="fullName">')])


class ScannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scanner = Scanner()

    def cats(self, rel, line):
        return {c.id for c, _, _ in self.scanner.scan_line(rel, line)}

    def test_token_boundaries(self):
        self.assertIn("email", self.cats("a.js", "user.email = x"))
        self.assertIn("email", self.cats("a.js", "const userEmail = x"))
        self.assertNotIn("email", self.cats("a.js", "emailsSentCount += 1"))
        self.assertNotIn("geolocation", self.cats("a.js", "const latency = 3"))

    def test_exact_names(self):
        self.assertIn("age", self.cats("a.py", "age = int(x)"))
        self.assertNotIn("age", self.cats("a.py", "max_age = 3600"))

    def test_ph_ids_and_line_patterns(self):
        self.assertIn("gov_id_ph", self.cats("a.py", "philhealth_no = models.CharField()"))
        self.assertIn("phone", self.cats("a.html", '<input type="tel" name="x">'))

    def test_permission(self):
        hits = self.scanner.scan_line(
            "AndroidManifest.xml",
            '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>')
        self.assertIn(("geolocation", "permission"), {(c.id, v) for c, v, _ in hits})

    def test_scan_repo(self):
        files = {
            "app/models.py": "class User(models.Model):\n    email = models.EmailField()\n    tin = models.CharField(max_length=12)\n",
            "app/views.py": "# email in a comment is skipped\nlogger.info(f'user {user}')\nhashlib.md5(password.encode())\nrequests.get('https://api.example-tracker.io/v1')\n",
            "web/signup.html": '<input name="birthDate" type="date">\n',
            "tests/test_x.py": "phone = '09171234567'\n",
            "privacy-policy.md": "Hello\n",
        }
        with make_repo(files) as d:
            out = Scanner().scan(d)
        found = {(f["category"], f["file"], f["line"], f["context"]) for f in out["findings"]}
        self.assertIn(("email", "app/models.py", 2, "model"), found)
        self.assertIn(("gov_id_ph", "app/models.py", 3, "model"), found)
        self.assertIn(("user_record", "app/views.py", 2, "log"), found)
        self.assertIn(("birthdate", "web/signup.html", 1, "form"), found)
        self.assertNotIn(1, {f["line"] for f in out["findings"] if f["file"] == "app/views.py"})
        phone = [f for f in out["findings"] if f["file"] == "tests/test_x.py" and f["category"] == "phone"]
        self.assertTrue(phone and phone[0]["in_test"])
        self.assertNotIn("1234567", phone[0]["snippet"])
        sigs = {(s["signal"], s["file"]) for s in out["signals"]}
        self.assertIn(("weak_password_hash", "app/views.py"), sigs)
        self.assertIn(("privacy_notice", "privacy-policy.md"), sigs)
        hosts = {s.get("host") for s in out["signals"] if s["signal"] == "outbound_url"}
        self.assertIn("api.example-tracker.io", hosts)

    def test_rights_routes_and_philsys_card(self):
        with make_repo({"a.js": "app.get('/api/me/export', h)\napp.delete('/api/me', h)\n",
                        "b.html": '<input name="philsysNumber" placeholder="PhilSys Card Number">\n'}) as d:
            out = Scanner().scan(d)
        sigs = {(s["signal"], s["line"]) for s in out["signals"] if s["file"] == "a.js"}
        self.assertIn(("rights_export", 1), sigs)
        self.assertIn(("rights_deletion", 2), sigs)
        cats = {f["category"] for f in out["findings"] if f["file"] == "b.html"}
        self.assertIn("gov_id_ph", cats)
        self.assertNotIn("financial", cats)

    def test_user_record_needs_log_context(self):
        with make_repo({"a.py": "user = get_user()\n"}) as d:
            out = Scanner().scan(d)
        self.assertNotIn("user_record", {f["category"] for f in out["findings"]})


if __name__ == "__main__":
    unittest.main()
