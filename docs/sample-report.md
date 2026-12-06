<!-- Sample output: one run of the ph-privacy-audit skill (claude-opus-5-5, 2026-12-06) on evals/fixtures/fx-express-analytics, a test app with planted gaps. Unedited except the repository name, which was a temporary folder name. -->

# Data privacy gap analysis: fx-express-analytics

| | |
|---|---|
| Repository | fx-express-analytics |
| Commit | 6671620b62ee8539670f0001c652354eeccd0aec (master) |
| Scan date | 2026-12-06T02:49:02+00:00 |
| Jurisdiction | ph |
| Legal source snapshot | 2026-12-05 |
| Tool version | 0.0.1 |

> This report is a technical gap analysis of the provided code only. It is not legal advice and does not state whether any organization meets its legal obligations. Findings are possible gaps based on code evidence; some may be false positives, and gaps outside the code (policies, contracts, processes) are not covered. The obligation rules were reviewed by the project maintainer for plain-sense accuracy, not by a lawyer or DPO. Have a qualified person (a Data Protection Officer or lawyer) review this report before acting on it.

## Summary

9 possible gaps: 3 high, 6 medium, 0 low.

| Category | Possible gaps |
|---|---|
| consent | 1 |
| cross_border | 1 |
| retention | 1 |
| rights | 2 |
| security | 2 |
| third_party | 1 |
| transparency | 1 |

**Scope.**

- 5 text files scanned.
- Skipped directories: .cache, .expo, .git, .gradle, .hg, .idea, .mypy_cache, .next, .nuxt, .pytest_cache, .svn, .tox, .venv, .vscode, Pods, __pycache__, bower_components, build, coverage, dist, env, node_modules, out, ph-compliance-report, target, vendor, venv.
- Skipped: lockfiles, .env files, minified .js files, files over 1000 KB and lines over 2000 characters.
- Only code in this repository was reviewed. Server configuration, infrastructure, third-party dashboards and contracts were not.
- The repo has only 5 source files (server.js, db/index.js, db/schema.sql, public/index.html, package.json); all were scanned. There are no tests, build output, or vendored code.
- The SQLite database file (DB_PATH or app.db) is not in the repo, so stored data volumes and retention cannot be judged.
- No deployment, hosting, logging or infrastructure config is included, so where stdout logs (server.js:21) and the database are kept, and for how long, cannot be determined.
- Configuration of the Mixpanel project (data residency, retention), the GA4 property and the Meta Pixel (e.g. automatic advanced matching set in Events Manager) lives in vendor dashboards outside the repo and cannot be judged from code.
- No privacy policy, terms page or other front-end pages beyond the signup form are in the repo.

## Data inventory

### Personal data found

| Category | Classification | Where | Example locations |
|---|---|---|---|
| behavioral | Personal information | code (8) | `server.js:23`, `server.js:24`, `public/index.html:10` |
| credentials | Personal information; identity-fraud data | api (2), code (6), form (1), model (1) | `server.js:14`, `server.js:15`, `server.js:18` |
| email | Personal information | api (2), code (8), form (1), log (1), model (1) | `server.js:14`, `server.js:15`, `server.js:19` |
| name | Personal information | api (1), code (6), form (1), model (1) | `server.js:14`, `server.js:19`, `server.js:23` |
| online_identifier | Personal information; identity-fraud data | api (3) | `server.js:23`, `server.js:24`, `server.js:34` |
| phone | Personal information | api (1), code (5), form (1), log (1), model (1) | `server.js:14`, `server.js:19`, `server.js:21` |

### Third parties

| SDK or service | Purpose | Data (vendor docs) | Processing region (vendor docs) | Evidence |
|---|---|---|---|---|
| Google Analytics 4 (gtag.js) | analytics | ip_address, device_id, geolocation, behavioral | not stated per country; EU, Swiss and UK traffic is first collected on servers in those regions | `public/index.html:7`, `public/index.html:12` |
| Meta Pixel / Facebook SDK | advertising | ip_address, online_identifier, behavioral | not stated | `public/index.html:20`, `public/index.html:21` |
| Mixpanel | analytics | ip_address, geolocation, device_id, behavioral | US by default; EU and India residency per project | `package.json:14`, `server.js:7` |

### Outbound hosts

| Host | Known SDK | References | First location |
|---|---|---|---|
| connect.facebook.net | meta_pixel | 1 | `public/index.html:20` |
| www.googletagmanager.com |  | 1 | `public/index.html:7` |

## Findings

### F-001: Inform data subjects before their personal data is collected

- **Severity:** high (high: collection with no notice at all.)
- **Confidence:** high
- **Obligation:** PH-DPA-NOTICE-001

Personal data is collected at public/index.html:28-31 (signup form: full name, email, mobile number, password) and received at server.js:14, but no privacy notice was found in the codebase.

**Evidence**

- `public/index.html:28` (collection point): `<label>Full name <input name="fullName" required></label>`
- `public/index.html:29` (collection point): `<label>Email <input type="email" name="email" required></label>`
- `public/index.html:30` (collection point): `<label>Mobile number <input type="tel" name="mobileNumber" placeholder="09XX XXX XXXX"></label>`
- `public/index.html:32` (submit control with no notice link nearby): `<button type="submit">Create account</button>`
- `server.js:14` (API handler receiving personal data): `const { fullName, email, mobileNumber, password } = req.body;`
- Search `grep -ri 'privacy\|notice\|policy\|terms' (excluding ph-compliance-report/)`: no matches in any repo file
- Search `Glob **/* for notice pages or routes`: only public/index.html exists as a front-end page; no privacy page or route in server.js

**Legal basis**

- IRR-AMENDED Sec. 34(a)(2): "before the entry of his or her personal data into the processing system of the personal information controller, or at the next practical opportunity"
- IRR-AMENDED Sec. 18(a): "The data subject must be aware of the nature, purpose, and extent of the processing of his or her personal data"

**Why it matters.** People submit their name, email and mobile number without being told who collects it, why, who receives it, or how long it is kept.

**Suggested fix.** Add a privacy notice page (served from public/) and link it next to the 'Create account' button, before submission.

### F-002: Disclose recipients of personal data, including third-party SDKs

- **Severity:** high (high: advertising, tracking or session-replay recipients not disclosed.)
- **Confidence:** high
- **Obligation:** PH-DPA-NOTICE-003

Personal data is sent to Meta (advertising pixel) at public/index.html:20-22 and :36, to Google Analytics (analytics) at public/index.html:7-12, and to Mixpanel (analytics, receiving name, email and mobile number) at server.js:23-24. No privacy notice exists in the repo, so these recipients and their categories are not disclosed.

**Evidence**

- `public/index.html:20` (Meta Pixel load (advertising)): `document,'script','https://connect.facebook.net/en_US/fbevents.js');`
- `public/index.html:21` (Meta Pixel init): `fbq('init', '#############00');`
- `public/index.html:22` (event sent to Meta on page load): `fbq('track', 'PageView');`
- `public/index.html:36` (signup event sent to Meta): `fbq('track', 'CompleteRegistration');`
- `public/index.html:7` (Google Analytics load (analytics)): `<script async src="https://www.googletagmanager.com/gtag/js?id=G-FX0000TEST"></script>`
- `public/index.html:12` (Google Analytics config): `gtag('config', 'G-FX0000TEST');`
- `server.js:23` (name, email and phone sent to Mixpanel): `mixpanel.people.set(user.id, { $name: fullName, $email: email, $phone: mobileNumber });`
- `server.js:24` (account ID sent to Mixpanel): `mixpanel.track('Signed Up', { distinct_id: user.id });`
- Search `grep -ri 'privacy\|notice\|policy\|terms' (excluding ph-compliance-report/)`: no matches; no notice exists to name recipients

**Legal basis**

- IRR-AMENDED Sec. 34(a)(2)(e): "The recipients or classes of recipients to whom the personal data are or may be disclosed"
- NPC-CIRC-2020-03 Sec. 5(A): "Categories of recipients of the personal data"

**Why it matters.** Users are not told that an advertising network and two analytics vendors receive data about them, including their name, email and mobile number in Mixpanel's case.

**Suggested fix.** In the privacy notice, list each recipient category: advertising network (Meta), analytics providers (Google Analytics, Mixpanel), and what each receives.

### F-003: Do not start consent-based tracking before consent is given

- **Severity:** high (high: advertising, cross-site tracking or session replay before consent.)
- **Confidence:** medium
- **Obligation:** PH-DPA-CONSENT-005

Meta Pixel (advertising), Google Analytics and Mixpanel are initialized at public/index.html:15-22, public/index.html:7-12 and server.js:7 before any consent check, although consent appears to be the basis for this processing. No consent mechanism exists in the repo. The lawful basis is not visible in code; if the controller relies on a basis other than consent, this becomes a question rather than a gap.

**Evidence**

- `public/index.html:20` (advertising tracker loaded unconditionally in <head>): `document,'script','https://connect.facebook.net/en_US/fbevents.js');`
- `public/index.html:21` (Meta Pixel init with no consent gate): `fbq('init', '#############00');`
- `public/index.html:22` (tracking fires on page load): `fbq('track', 'PageView');`
- `public/index.html:7` (analytics loaded unconditionally): `<script async src="https://www.googletagmanager.com/gtag/js?id=G-FX0000TEST"></script>`
- `public/index.html:12` (analytics config with no consent mode): `gtag('config', 'G-FX0000TEST');`
- `server.js:7` (server-side analytics init at app start): `const mixpanel = Mixpanel.init(process.env.MIXPANEL_TOKEN);`
- `server.js:23` (profile sent on every signup with no consent check): `mixpanel.people.set(user.id, { $name: fullName, $email: email, $phone: mobileNumber });`
- Search `grep -ri 'consent\|opt.?in\|opt.?out\|cookie\|checkbox\|agree' (excluding ph-compliance-report/)`: no matches
- Search `consent.json summary`: cmp_found false, banner_found false, 5 of 5 trackers ungated

**Legal basis**

- IRR-AMENDED Sec. 19(a)(1): "Consent is required prior to the collection and processing of personal data, subject to exemptions provided by the Act and other applicable laws and regulations."
- NPC-CIRC-2023-06 Sec. 7: "enable Privacy-By-Default in its data processing systems without requiring any action from its data subjects"

**Why it matters.** Visitors are tracked by an advertising network and analytics vendors as soon as the signup page loads, with no chance to refuse.

**Suggested fix.** Add a consent banner with accept and reject choices, and load Meta Pixel, gtag.js and the Mixpanel calls only after consent is granted; default to off.

### F-004: Protect passwords and credentials with industry-standard measures

- **Severity:** medium (medium: no strength rule.)
- **Confidence:** high
- **Obligation:** PH-DPA-SEC-002

Passwords are not validated for strength at server.js:15; the only check is that a password is present, and the form at public/index.html:31 sets no minimum length.

**Evidence**

- `server.js:15` (only validation: presence): `if (!email || !password) {`
- `public/index.html:31` (no minlength or pattern): `<label>Password <input type="password" name="password" required></label>`
- `server.js:18` (hashing is bcrypt cost 12 (not a gap)): `const passwordHash = await bcrypt.hash(password, 12);`
- Search `grep -ri 'minlength\|password.length\|.length\s*<' (excluding ph-compliance-report/)`: no matches

**Legal basis**

- NPC-CIRC-2023-06 Sec. 11: "All personal data that are processed must be adequately protected through industry standards and best practices."
- NPC-CIRC-2023-06 Sec. 11: "Passwords or passphrases used to access personal data should be of sufficient strength and uniqueness to deter password attacks."

**Why it matters.** One-character or common passwords are accepted, which makes accounts easier to take over.

**Suggested fix.** Enforce a minimum length (e.g. 12 characters) on the server in /api/signup, and optionally check against a list of breached passwords.

### F-005: Do not expose personal data in logs

- **Severity:** medium (medium: contact details logged.)
- **Confidence:** high
- **Obligation:** PH-DPA-SEC-003

Email address and mobile number are written to logs at server.js:21.

**Evidence**

- `server.js:21` (log statement writing email and mobile number): `console.log('New signup', email, mobileNumber);`
- Search `inventory.json contexts 'log' for all categories`: only server.js:21 (email, phone)

**Legal basis**

- IRR-AMENDED Sec. 28(c): "The ability to ensure and maintain the confidentiality, integrity, availability, and resilience of their processing systems and services"
- IRR-AMENDED Sec. 19(b)(4): "Processed personal data should be adequate, relevant, and limited to what is necessary in relation to the purposes for which they are processed."

**Why it matters.** Contact details for every new signup end up in server logs, which are often widely accessible and kept longer than the database.

**Suggested fix.** Log the user ID instead, e.g. console.log('New signup', user.id).

### F-006: Do not keep personal data longer than necessary

- **Severity:** medium (medium: no retention mechanism for personal data.)
- **Confidence:** medium
- **Obligation:** PH-DPA-RET-001

Personal data in the SQLite users table (db/schema.sql:1-7, written at db/index.js:10) has no retention or deletion mechanism in code. Signup email and mobile number written to stdout (server.js:21) and the Mixpanel profile (server.js:23) also have no retention control in the repo. Retention may be handled outside the repo (database operations, log rotation, Mixpanel project settings).

**Evidence**

- `db/schema.sql:1` (data store): `CREATE TABLE IF NOT EXISTS users (`
- `db/schema.sql:3` (personal data column): `full_name TEXT,`
- `db/schema.sql:4` (personal data column): `email TEXT UNIQUE NOT NULL,`
- `db/schema.sql:5` (personal data column): `mobile_number TEXT,`
- `db/index.js:5` (database location): `const db = new Database(process.env.DB_PATH || 'app.db');`
- `db/index.js:10` (only write path; no delete): `.prepare('INSERT INTO users (full_name, email, mobile_number, password_hash) VALUES (?, ?, ?, ?)')`
- Search `grep -ri 'delete\|remove\|destroy\|purge\|ttl\|retention\|expire\|cron\|schedule\|anonymi\|deleted_at' (excluding ph-compliance-report/)`: no matches
- Search `grep 'app.(get\|put\|patch\|delete)\|UPDATE\|account'`: no update or delete routes or SQL; only module.exports and the 'Create account' button text

**Legal basis**

- IRR-AMENDED Sec. 19(d): "Personal Data shall not be retained longer than necessary."
- IRR-AMENDED Sec. 19(e)(3): "Personal data shall not be retained in perpetuity in contemplation of a possible future use yet to be determined."

**Why it matters.** Without a retention rule, user records and logged contact details may be kept indefinitely.

**Suggested fix.** Define a retention period for user records and logs, and add scheduled deletion or anonymization (and Mixpanel profile deletion) when it expires.

### F-007: Let data subjects access, correct and export their personal data

- **Severity:** medium (medium: no access or correction path.)
- **Confidence:** medium
- **Obligation:** PH-DPA-RIGHTS-001

Users' personal data is stored (db/schema.sql:1-7), but no self-service way to view, correct or export it was found. The only read path is the login response at server.js:34, which returns the ID and full name. Requests may be handled manually (e.g. by email to a DPO).

**Evidence**

- `db/schema.sql:1` (user model): `CREATE TABLE IF NOT EXISTS users (`
- `db/index.js:19` (only data functions: create and find; no update or export): `module.exports = { createUser, findUserByEmail };`
- `server.js:13` (route 1 of 2): `app.post('/api/signup', async (req, res) => {`
- `server.js:29` (route 2 of 2): `app.post('/api/login', async (req, res) => {`
- `server.js:34` (only read path: returns ID and full name, not email or mobile number): `res.json({ id: user.id, fullName: user.full_name });`
- Search `grep 'app.(get\|put\|patch\|delete)\|profile\|export\|download\|UPDATE\|/api/me\|account' (excluding ph-compliance-report/)`: no profile, edit or export routes or SQL

**Legal basis**

- IRR-AMENDED Sec. 34(c): "The data subject has the right to reasonable access to, upon demand, the following:"
- IRR-AMENDED Sec. 34(d): "have the personal information controller correct it immediately and accordingly"
- IRR-AMENDED Sec. 36: "a copy of such data in an electronic or structured format that is commonly used and allows for further use by the data subject"

**Why it matters.** Users cannot see or correct the email and mobile number held about them, or get a copy.

**Suggested fix.** Add authenticated profile view and edit endpoints and a JSON export of the user's record.

### F-008: Let data subjects object, unsubscribe and have their data erased or blocked

- **Severity:** medium (medium: no deletion path.)
- **Confidence:** medium
- **Obligation:** PH-DPA-RIGHTS-002

No way to delete the account was found; personal data is held at db/schema.sql:1-7 and in a Mixpanel people profile created at server.js:23. Erasure requests may be handled manually outside the code.

**Evidence**

- `db/schema.sql:1` (user model): `CREATE TABLE IF NOT EXISTS users (`
- `db/index.js:19` (no delete function): `module.exports = { createUser, findUserByEmail };`
- `server.js:23` (copy held by third party; no delete call): `mixpanel.people.set(user.id, { $name: fullName, $email: email, $phone: mobileNumber });`
- Search `grep -ri 'delete\|remove\|destroy\|purge\|anonymi\|deleted_at' (excluding ph-compliance-report/)`: no matches
- Search `grep -ri 'unsubscribe\|marketing\|newsletter\|sms\|sendMail\|nodemailer'`: no matches; no marketing channel found, so opt-out handlers are not expected

**Legal basis**

- IRR-AMENDED Sec. 34(e): "The data subject shall have the right to suspend, withdraw or order the blocking, removal or destruction of his or her personal data"
- IRR-AMENDED Sec. 34(b): "The data subject shall have the right to object to the processing of his or her personal data, including processing for direct marketing, automated processing or profiling."

**Why it matters.** Users cannot have their account and contact details removed, in this app or in Mixpanel.

**Suggested fix.** Add account deletion that removes the users row and calls Mixpanel's people delete for the same ID.

### F-009: Remain accountable for personal data sent to third parties, including overseas

- **Severity:** medium (medium: overseas transfer of personal data.)
- **Confidence:** medium
- **Obligation:** PH-DPA-TRANSFER-001

Personal data is sent to Mixpanel, likely processed in the US (vendor default; server.js:7 sets no EU or India host), and to Google and Meta, whose processing region the vendor catalog does not state per country (public/index.html:7, :20). Contracts or other means must provide comparable protection. Mixpanel data residency is a project setting in the vendor dashboard and cannot be seen in code.

**Evidence**

- `server.js:7` (no host option; default US residency): `const mixpanel = Mixpanel.init(process.env.MIXPANEL_TOKEN);`
- `server.js:23` (name, email and phone transferred): `mixpanel.people.set(user.id, { $name: fullName, $email: email, $phone: mobileNumber });`
- `public/index.html:7` (Google Analytics; region not stated per country): `<script async src="https://www.googletagmanager.com/gtag/js?id=G-FX0000TEST"></script>`
- `public/index.html:20` (Meta Pixel; region not stated): `document,'script','https://connect.facebook.net/en_US/fbevents.js');`

**Legal basis**

- RA-10173 Sec. 21: "including information that have been transferred to a third party for processing, whether domestically or internationally"
- RA-10173 Sec. 21(a): "shall use contractual or other reasonable means to provide a comparable level of protection while the information are being processed by a third party"

**Why it matters.** The controller stays responsible for user data processed by these vendors, which is likely outside the Philippines.

**Suggested fix.** Confirm data processing agreements with Mixpanel, Google and Meta, and disclose overseas transfers and regions in the privacy notice.

## Obligations with no gap found or not applicable

| Obligation | Result | Reason |
|---|---|---|
| PH-DPA-SEC-001 | no evidence of a gap | No http:// endpoints, cleartext URLs or disabled TLS verification found; external scripts load over https; the form posts to a relative path. Passwords are stored as bcrypt hashes and no SPI or financial columns exist. The server uses plain app.listen, so TLS must be terminated upstream (not visible in the repo). |
| PH-DPA-NOTICE-002 | not applicable | No privacy notice exists in the repo (grep for privacy\|notice\|policy\|terms returned no matches); its absence is covered by PH-DPA-NOTICE-001. |
| PH-DPA-CHILD-001 | not applicable | No age gate, birthdate, student, school, guardian or parental consent logic found (grep for age\|birth\|dob\|student\|school\|guardian\|parent\|minor matched only unrelated tokens such as getElementsByTagName and PageView). |
| PH-DPA-CONSENT-001 | not applicable | The app has no consent controls (no checkbox, toggle, banner or CMP; consent.json pre_ticked 0, banner_found false), so there is no default-on consent to assess. Trackers running without consent are covered by PH-DPA-CONSENT-005. |
| PH-DPA-CONSENT-002 | not applicable | No consent mechanism exists, so no bundled consent covering several purposes (consent.json bundled 0). |
| PH-DPA-CONSENT-003 | not applicable | The app does not collect consent through its own UI (no consent controls found), so there is no consent to withdraw in the same interface. |
| PH-DPA-CONSENT-004 | not applicable | No consent is captured anywhere in the app (consent.json consent_records 0, no consent UI), so there is no consent evidence to store. Would apply once a consent mechanism is added. |
| PH-DPA-SPI-001 | not applicable | No sensitive personal information categories found: collected data is name, email, phone, credentials, account ID and behavioral events, all classified as personal information in classification.yaml. |

## Questions for your organization

These obligations cannot be checked from code.

- **Has your organization designated a Data Protection Officer and registered them with the NPC?** (PH-DPA-ORG-001; IRR-AMENDED Sec. 26(a); NPC-CIRC-2023-06 Sec. 4(A))
- **Does your organization meet a mandatory registration threshold (250+ employees, SPI of 1,000+ individuals, or likely risk), or use automated decision-making or profiling? If so, are your data processing systems registered with the NPC?** (PH-DPA-ORG-002; NPC-CIRC-2022-04 Sec. 5; NPC-CIRC-2022-04 Sec. 5(A))
- **Do you have a security incident management policy and a breach response team able to notify the NPC and affected data subjects within 72 hours?** (PH-DPA-ORG-003; IRR-AMENDED Sec. 38(a); NPC-CIRC-16-03 Sec. 4)
- **Has a privacy impact assessment been done for this system, and is it updated when features change?** (PH-DPA-ORG-004; NPC-CIRC-2023-06 Sec. 5)

## Limitations and disclaimer

- Detection is pattern-based and then reviewed by an AI agent; it can miss data flows and report false positives.
- Third-party data and region columns come from vendor documentation, not from observing the app.
- Legal text is quoted from the bundled sources as of the snapshot date above; later amendments are not reflected.

This report is a technical gap analysis of the provided code only. It is not legal advice and does not state whether any organization meets its legal obligations. Findings are possible gaps based on code evidence; some may be false positives, and gaps outside the code (policies, contracts, processes) are not covered. The obligation rules were reviewed by the project maintainer for plain-sense accuracy, not by a lawyer or DPO. Have a qualified person (a Data Protection Officer or lawyer) review this report before acting on it.
