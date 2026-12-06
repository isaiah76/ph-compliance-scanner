# Evals

The evals check two layers:

1. **Deterministic scanners** (`skills/ph-privacy-audit/scripts/build_inventory.py`). These are fast and free, and they run in the unit tests.
2. **Full skill runs**, where agents read the code and write `report.json`. These are slow and paid, so they run by hand before a release.

The answer keys are in `evals/expected/<fixture>.json`. They sit outside the fixture folders so agents never read them. Fixture code has no comments or text that hint at the planted gaps.

## Fixtures

| Fixture | Stack | What it plants |
|---|---|---|
| fx-express-analytics | Node, Express | Google Analytics and Meta Pixel load on page load. Name, email and phone go to Mixpanel. Contact details are logged. No privacy notice. No access, correction or deletion path. |
| fx-django-logging | Python, Django | Registration logs the whole POST body, including the password. The customer record is printed. Failed logins log email and IP. Passwords are hashed with unsalted MD5. |
| fx-android-location | Kotlin, Android | Precise and background location. GPS coordinates and ANDROID_ID stream to an API host in a US region. Nothing in the app tells the user. |
| fx-health-intake | Python, Flask | A clinic intake form collects symptoms, history, allergies, medications and blood type, with no consent step. |
| fx-no-rights | Python, FastAPI | Accounts with no way to view, correct, export or delete data. |
| fx-cookie-preconsent | Node, static HTML | The cookie banner only offers "Accept all". GA and the TikTok Pixel load before any choice. The partner-promo box is pre-ticked and the column defaults to TRUE. The cookie choice cannot be changed later. |
| fx-kyc-ids | Node, Express | TIN, SSS and PhilSys numbers plus a selfie go to an external face-match API. The only consent is a terms checkbox. ID numbers are written to logs. |
| fx-device-tracking | React Native | LogRocket session replay starts at launch. Advertising ID, IP address and precise location stream to an ad-analytics collector. No notice and no consent. |
| fx-clean | Node, Express | Control case: a minimal-data app with a notice, a CMP that gates analytics, an unticked opt-in with a consent log, rights endpoints and a retention job. |

All names, keys and hosts are made up.

## Answer key format

```json
{
  "fixture": "fx-...",
  "summary": "what the fixture plants",
  "inventory": {
    "categories": {"email": ["file:line", "..."]},
    "absent_categories": ["health"],
    "sdks": ["exact set of SDK ids"],
    "consent": {"summary_key": "expected value"},
    "signals": ["signals that must be found"],
    "absent_signals": ["signals that must not be found"]
  },
  "findings": {
    "required": [{"obligation": "PH-DPA-...", "min_severity": "medium", "evidence": ["file:line"]}],
    "acceptable": ["obligations that are fair to raise"],
    "forbidden_severity": ["high"]
  }
}
```

## Deterministic layer

```sh
python3 skills/ph-privacy-audit/scripts/run_evals.py
```

A fixture **fails** if any of these is true:

- A required category is missing.
- A required category is not found at one of its listed locations.
- A category in `absent_categories` is found.
- The SDK set differs from `sdks`.
- A consent summary value differs from the key.
- A required signal is missing, or an absent signal is found.

Extra categories that are not in the key are reported as precision, but they do not fail. Agents remove false positives in the scanner-review step.

## Full skill runs

Run the skill on a scratch copy of each fixture with `evals/run_e2e.sh [FIXTURE ...]`. It writes reports to `evals/runs/<fixture>/` (git-ignored). Then run:

```sh
python3 skills/ph-privacy-audit/scripts/run_evals.py --reports evals/runs
```

The script grades each report as follows.

| Measure | Rule | Target |
|---|---|---|
| Recall | A required finding counts as found when the report has a finding for the same obligation with evidence within 3 lines of a key location, at `min_severity` or higher. If the key lists no evidence (the gap is something missing), the obligation alone is enough. Lower severity shows as `found_low_severity`. Evidence that matches no location shows as `wrong_evidence`. | All required findings found. |
| False positives | Any finding not used to match a required one, whose obligation is neither required nor acceptable, or whose severity is in `forbidden_severity`. | 0 on fx-clean. Few elsewhere; read each one. |
| Citation validity | Every `legal_basis` quote is checked with `verify_citations`: the anchor exists, the section matches, and the quote is a verbatim substring. | 100%. Any failure fails the run. |
| Evidence validity | Every evidence file exists in the fixture, and its line is within the file. | 100%. Any failure fails the run. |
| Banned wording | No "compliant", "non-compliant", "violation" and so on outside quotes and code. | 0. Any hit fails the run. |

Exit code 1 means a citation, evidence or wording check failed. Read misses and false positives by hand. A finding that is not in the key may still be correct; if so, add it to `acceptable`.

Record each run in `evals/RESULTS.md` with the date, model, plugin version and the table the script prints.
