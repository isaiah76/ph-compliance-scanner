<!-- Sample output: one run of the ph-privacy-audit skill (claude-opus-5-5, 2026-12-06) on evals/fixtures/fx-express-analytics, a test app with planted gaps. Unedited except the repository name, which was a temporary folder name. -->

# Privacy Audit: fx-express-analytics

**9 possible gaps found** — **3 High**, **6 Medium**, **0 Low** *(5 files scanned)*

## At a glance

| Priority | Issue | Where |
|---|---|---|
| High | Inform data subjects before their personal data is collected | `public/index.html:28`, `public/index.html:29`, `public/index.html:30` (+2 more) |
| High | Disclose recipients of personal data, including third-party SDKs | `public/index.html:20`, `public/index.html:21`, `public/index.html:22` (+5 more) |
| High | Do not start consent-based tracking before consent is given | `public/index.html:20`, `public/index.html:21`, `public/index.html:22` (+4 more) |
| Medium | Protect passwords and credentials with industry-standard measures | `server.js:15`, `public/index.html:31`, `server.js:18` |
| Medium | Do not expose personal data in logs | `server.js:21` |
| Medium | Do not keep personal data longer than necessary | `db/schema.sql:1`, `db/schema.sql:3`, `db/schema.sql:4` (+3 more) |
| Medium | Let data subjects access, correct and export their personal data | `db/schema.sql:1`, `db/index.js:19`, `server.js:13` (+2 more) |
| Medium | Let data subjects object, unsubscribe and have their data erased or blocked | `db/schema.sql:1`, `db/index.js:19`, `server.js:23` |
| Medium | Remain accountable for personal data sent to third parties, including overseas | `server.js:7`, `server.js:23`, `public/index.html:7` (+1 more) |

## What personal data your app handles

- **Personal data:** Activity & tracking events, Passwords & tokens, Email addresses, Names, Usernames & account IDs, Phone numbers.
- **Third-party services:** Google Analytics 4 (gtag.js) (analytics), Meta Pixel / Facebook SDK (advertising), Mixpanel (analytics — US by default).

## Issues to address

### High priority

#### 1. Inform data subjects before their personal data is collected

Personal data is collected at public/index.html:28-31 (signup form: full name, email, mobile number, password) and received at server.js:14, but no privacy notice was found in the codebase. People submit their name, email and mobile number without being told who collects it, why, who receives it, or how long it is kept.

- **Fix:** Add a privacy notice page (served from public/) and link it next to the 'Create account' button, before submission.
- **Where:** `public/index.html:28`, `public/index.html:29`, `public/index.html:30` (+2 more)
- **Law:** DPA IRR Sec. 34(a)(2): "before the entry of his or her personal data into the processing system of the personal information controller, or at the next practical opportunity"

#### 2. Disclose recipients of personal data, including third-party SDKs

Personal data is sent to Meta (advertising pixel) at public/index.html:20-22 and :36, to Google Analytics (analytics) at public/index.html:7-12, and to Mixpanel (analytics, receiving name, email and mobile number) at server.js:23-24. No privacy notice exists in the repo, so these recipients and their categories are not disclosed. Users are not told that an advertising network and two analytics vendors receive data about them, including their name, email and mobile number in Mixpanel's case.

- **Fix:** In the privacy notice, list each recipient category: advertising network (Meta), analytics providers (Google Analytics, Mixpanel), and what each receives.
- **Where:** `public/index.html:20`, `public/index.html:21`, `public/index.html:22` (+5 more)
- **Law:** DPA IRR Sec. 34(a)(2)(e): "The recipients or classes of recipients to whom the personal data are or may be disclosed"

#### 3. Do not start consent-based tracking before consent is given

Meta Pixel (advertising), Google Analytics and Mixpanel are initialized at public/index.html:15-22, public/index.html:7-12 and server.js:7 before any consent check, although consent appears to be the basis for this processing. No consent mechanism exists in the repo. The lawful basis is not visible in code; if the controller relies on a basis other than consent, this becomes a question rather than a gap. Visitors are tracked by an advertising network and analytics vendors as soon as the signup page loads, with no chance to refuse.

- **Fix:** Add a consent banner with accept and reject choices, and load Meta Pixel, gtag.js and the Mixpanel calls only after consent is granted; default to off.
- **Where:** `public/index.html:20`, `public/index.html:21`, `public/index.html:22` (+4 more)
- **Law:** DPA IRR Sec. 19(a)(1): "Consent is required prior to the collection and processing of personal data, subject to exemptions provided by the Act and other applicable laws and regulations."

### Medium priority

#### 4. Protect passwords and credentials with industry-standard measures

Passwords are not validated for strength at server.js:15; the only check is that a password is present, and the form at public/index.html:31 sets no minimum length. One-character or common passwords are accepted, which makes accounts easier to take over.

- **Fix:** Enforce a minimum length (e.g. 12 characters) on the server in /api/signup, and optionally check against a list of breached passwords.
- **Where:** `server.js:15`, `public/index.html:31`, `server.js:18`
- **Law:** NPC Circular 2023-06 Sec. 11: "All personal data that are processed must be adequately protected through industry standards and best practices."

#### 5. Do not expose personal data in logs

Email address and mobile number are written to logs at server.js:21. Contact details for every new signup end up in server logs, which are often widely accessible and kept longer than the database.

- **Fix:** Log the user ID instead, e.g. console.log('New signup', user.id).
- **Where:** `server.js:21`
- **Law:** DPA IRR Sec. 28(c): "The ability to ensure and maintain the confidentiality, integrity, availability, and resilience of their processing systems and services"

#### 6. Do not keep personal data longer than necessary

Personal data in the SQLite users table (db/schema.sql:1-7, written at db/index.js:10) has no retention or deletion mechanism in code. Signup email and mobile number written to stdout (server.js:21) and the Mixpanel profile (server.js:23) also have no retention control in the repo. Retention may be handled outside the repo (database operations, log rotation, Mixpanel project settings). Without a retention rule, user records and logged contact details may be kept indefinitely.

- **Fix:** Define a retention period for user records and logs, and add scheduled deletion or anonymization (and Mixpanel profile deletion) when it expires.
- **Where:** `db/schema.sql:1`, `db/schema.sql:3`, `db/schema.sql:4` (+3 more)
- **Law:** DPA IRR Sec. 19(d): "Personal Data shall not be retained longer than necessary."

#### 7. Let data subjects access, correct and export their personal data

Users' personal data is stored (db/schema.sql:1-7), but no self-service way to view, correct or export it was found. The only read path is the login response at server.js:34, which returns the ID and full name. Requests may be handled manually (e.g. by email to a DPO). Users cannot see or correct the email and mobile number held about them, or get a copy.

- **Fix:** Add authenticated profile view and edit endpoints and a JSON export of the user's record.
- **Where:** `db/schema.sql:1`, `db/index.js:19`, `server.js:13` (+2 more)
- **Law:** DPA IRR Sec. 34(c): "The data subject has the right to reasonable access to, upon demand, the following:"

#### 8. Let data subjects object, unsubscribe and have their data erased or blocked

No way to delete the account was found; personal data is held at db/schema.sql:1-7 and in a Mixpanel people profile created at server.js:23. Erasure requests may be handled manually outside the code. Users cannot have their account and contact details removed, in this app or in Mixpanel.

- **Fix:** Add account deletion that removes the users row and calls Mixpanel's people delete for the same ID.
- **Where:** `db/schema.sql:1`, `db/index.js:19`, `server.js:23`
- **Law:** DPA IRR Sec. 34(e): "The data subject shall have the right to suspend, withdraw or order the blocking, removal or destruction of his or her personal data"

#### 9. Remain accountable for personal data sent to third parties, including overseas

Personal data is sent to Mixpanel, likely processed in the US (vendor default; server.js:7 sets no EU or India host), and to Google and Meta, whose processing region the vendor catalog does not state per country (public/index.html:7, :20). Contracts or other means must provide comparable protection. Mixpanel data residency is a project setting in the vendor dashboard and cannot be seen in code. The controller stays responsible for user data processed by these vendors, which is likely outside the Philippines.

- **Fix:** Confirm data processing agreements with Mixpanel, Google and Meta, and disclose overseas transfers and regions in the privacy notice.
- **Where:** `server.js:7`, `server.js:23`, `public/index.html:7` (+1 more)
- **Law:** RA 10173 Sec. 21: "including information that have been transferred to a third party for processing, whether domestically or internationally"

## Checks with no issues found

- **Encrypt personal data in transit and at rest:** No http:// endpoints, cleartext URLs or disabled TLS verification found; external scripts load over https; the form posts to a relative path. Passwords are stored as bcrypt hashes and no SPI or financial columns exist. The server uses plain app.listen, so TLS must be terminated upstream (not visible in the repo).

## Questions for your team

These cannot be checked from code alone:

- **Has your organization designated a Data Protection Officer and registered them with the NPC?** *(DPA IRR Sec. 26(a))*
- **Does your organization meet a mandatory registration threshold (250+ employees, SPI of 1,000+ individuals, or likely risk), or use automated decision-making or profiling? If so, are your data processing systems registered with the NPC?** *(NPC Circular 2022-04 Sec. 5)*
- **Do you have a security incident management policy and a breach response team able to notify the NPC and affected data subjects within 72 hours?** *(DPA IRR Sec. 38(a))*
- **Has a privacy impact assessment been done for this system, and is it updated when features change?** *(NPC Circular 2023-06 Sec. 5)*
