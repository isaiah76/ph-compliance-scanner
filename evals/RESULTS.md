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

### 2026-12-06: all 9 fixtures (graded)

Model claude-opus-5-5. Plugin 0.0.1 for fx-express-analytics, 0.1.0 for the rest; the skill and agents did not change between them. Each fixture ran on its own with `evals/run_e2e.sh <fixture>`. Graded with `python3 scripts/run_evals.py --reports evals/runs`.

| Fixture | Required found | Recall | Findings | False positives | Citations | Evidence | Wording | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|
| fx-android-location | 3/3 | 1.00 | 4 | 0 | ok | ok | ok | $1.59 | 311 s |
| fx-clean | 0/0 | 1.00 | 4 | 2 | ok | ok | ok | $2.11 | 446 s |
| fx-cookie-preconsent | 3/3 | 1.00 | 12 | 0 | ok | ok | ok | $1.67 | 343 s |
| fx-device-tracking | 4/4 | 1.00 | 7 | 0 | ok | ok | ok | $1.66 | 352 s |
| fx-django-logging | 2/2 | 1.00 | 8 | 0 | ok | ok | ok | $1.59 | 320 s |
| fx-express-analytics | 7/7 | 1.00 | 9 | 0 | ok | ok | ok | $1.69 | 316 s |
| fx-health-intake | 1/1 | 1.00 | 6 | 0 | ok | ok | ok | $1.45 | 288 s |
| fx-kyc-ids | 2/2 | 1.00 | 14 | 0 | ok | ok | ok | $3.00 | 637 s |
| fx-no-rights | 2/2 | 1.00 | 4 | 0 | ok | ok | ok | $1.33 | 239 s |

**Overall:** recall 24/24, with 2 false positives in 68 findings. Every citation, evidence location and wording check passed, and every report rendered on the first try. Total cost was $16.09, plus $1.13 for an fx-kyc-ids attempt cut off by the usage limit.

The fx-express-analytics report is published as [docs/sample-report.md](../docs/sample-report.md).

#### Answer-key corrections after the runs

Against the original keys, recall was 23/24 with 4 false positives. On review, two keys were wrong. Both were corrected in the commit "Correct eval keys after full runs":

- **fx-kyc-ids, PH-DPA-SPI-001:** the key required high severity. The agent chose medium, citing the rule's severity guide: "medium: consent exists but is not specific to the SPI purpose". The fixture does have a general terms-and-privacy checkbox, so medium matches the guide. The key's `min_severity` is now medium. In the same report, PH-DPA-CONSENT-003 ("no in-app withdrawal" of that checkbox consent) also follows the rule, so it is now acceptable.
- **fx-health-intake, PH-DPA-CHILD-001:** the fixture's notice calls the service a "Family Clinic", and the form accepts any birth date. Children as patients is a fair inference, and the agent rated it low confidence. It is now acceptable.

#### fx-clean findings

The 2 false positives on fx-clean were real weaknesses in the fixture, not agent errors:

- **PH-DPA-SEC-002 (high):** access tokens were stored in plaintext.
- **PH-DPA-CONSENT-003 (medium):** partner-email consent had no withdrawal UI. The linked `/me` page did not exist, and emails had no unsubscribe link.

The fixture was fixed in the commit "Hash fx-clean tokens and add manage-data page". The graded run used the version before that fix and has not been rerun.

#### Observations

- **fx-kyc-ids:** the agent found that `GET /api/me/:id` returns government ID numbers without authentication. No obligation covers access control, so the agent filed it under PH-DPA-SPI-001. A future access-control obligation would give this a better home.
- **Run cost** grows with the number of findings. fx-kyc-ids (14 findings) cost twice as much as fx-no-rights (4 findings).

### Earlier runs

- **2026-12-05 (M4), fx-express-analytics, claude-opus-5-5:** every planted gap was found. All evidence locations were valid. All 79 citations passed verification.
- **2026-12-06, first batch:** 7 runs finished, but their report files were lost before grading. The surviving summaries matched the graded runs above.
