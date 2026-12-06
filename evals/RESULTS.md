# Eval results

## 2026-12-06: deterministic layer

Plugin version 0.0.1. Command: `python3 scripts/run_evals.py`. All checks pass.

| Fixture | Category recall | Category precision | Extra categories | Failures |
|---|---|---|---|---|
| fx-android-location | 1.00 | 1.00 | - | 0 |
| fx-clean | 1.00 | 0.25 | address, communications, ip_address | 0 |
| fx-cookie-preconsent | 1.00 | 0.50 | behavioral | 0 |
| fx-device-tracking | 1.00 | 1.00 | - | 0 |
| fx-django-logging | 1.00 | 0.71 | ip_address, online_identifier | 0 |
| fx-express-analytics | 1.00 | 1.00 | - | 0 |
| fx-health-intake | 1.00 | 1.00 | - | 0 |
| fx-kyc-ids | 1.00 | 0.88 | user_record | 0 |
| fx-no-rights | 1.00 | 1.00 | - | 0 |

"Extra categories" are hits the answer key does not list. In the full skill, the scanner-review agent is meant to remove the false ones. One example is `ip_address` on fx-clean, where the text says "without your IP address".

## Full skill runs

### 2026-12-06: fx-express-analytics (graded)

Model claude-opus-5-5, plugin version 0.0.1, cost $1.69, 316 s. Command: `python3 scripts/run_evals.py --reports evals/runs --fixture fx-express-analytics`.

| Fixture | Required found | Recall | Findings | False positives | Citations | Evidence | Wording |
|---|---|---|---|---|---|---|---|
| fx-express-analytics | 7/7 | 1.00 | 9 | 0 | ok | ok | ok |

The report is published as [docs/sample-report.md](../docs/sample-report.md).

### Earlier runs

The other fixtures are not graded yet. Each run costs about $1.75 of Claude usage. A graded batch is planned before v0.1.0.

- **2026-12-05 (M4), fx-express-analytics, claude-opus-5-5:** every planted gap was found. All evidence locations were valid. All 79 citations passed verification.
- **2026-12-06, 7 fixtures, claude-opus-5-5:**
  - Fixtures: fx-android-location, fx-clean, fx-cookie-preconsent, fx-device-tracking, fx-django-logging, fx-express-analytics, fx-health-intake.
  - Every run finished, and the renderer passed its citation and wording checks on the first try.
  - Reported gap counts (high/medium/low):
    - android-location: 1/2/0
    - cookie-preconsent: 2/10/1
    - device-tracking: 5/4/0
    - express-analytics: 3/6/0
    - fx-clean: 4 gaps in total, severities not recorded.
  - The report files were lost before grading, so recall and false positives were not measured.
