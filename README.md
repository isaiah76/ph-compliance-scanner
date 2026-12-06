# PH Compliance Scanner

A Claude Code plugin that scans a software project for personal data handling and maps it to Philippine data privacy law: the Data Privacy Act of 2012 (RA 10173), its Implementing Rules and Regulations, and National Privacy Commission (NPC) issuances.

> **Status: alpha (v0.1.0).** The full pipeline runs and is tested against 9 fixture apps (see [evals](evals/RESULTS.md)). Expect some false positives, and review every finding.

## What it does

- Inventories the personal data an app collects, stores, logs and shares, and the third parties and overseas hosts it reaches.
- Maps that inventory to Philippine data privacy obligations.
- Reports possible gaps. Each finding cites `file:line` evidence and an exact section of a bundled legal source, with a verbatim quote.
- Optionally drafts a privacy notice where each clause traces back to code evidence and a legal basis.

## What it does not do

- It does not give legal advice or say whether an app is "compliant".
- It does not cover consumer, e-commerce or contract law, or jurisdictions other than the Philippines.
- It does not detect organizational measures (DPO designation, NPC registration, breach procedures). It lists these as questions for your organization.

## Install

### As a Claude Code plugin

```
/plugin marketplace add isaiah76/ph-compliance-scanner-skill
/plugin install ph-compliance-scanner-skill@ph-compliance-scanner
```

### Manual skill install

The skill folder links to the repo's `scripts/`, `references/` and `agents/`. Copy it with links resolved:

```bash
git clone https://github.com/isaiah76/ph-compliance-scanner-skill.git
cp -rL ph-compliance-scanner-skill/skills/ph-privacy-audit ~/.claude/skills/
```

Other harnesses that support the `SKILL.md` format work the same way. Without plugin subagents, the skill runs each agent's steps itself.

## Usage

In the repository you want to check, ask Claude Code:

```text
Run a Philippine data privacy audit of this repo.
```

Add "and draft a privacy notice" to get a draft notice too. Output goes to `ph-compliance-report/` in the scanned repo:

| File | Contents |
|---|---|
| `report.md`, `report.json` | The gap report: data inventory, possible gaps with `file:line` evidence and legal basis, questions for your organization |
| `inventory.json` | Merged scan results (data categories, SDKs, outbound hosts, signals) |
| `findings.json` | Verified findings the report is rendered from |
| `privacy-notice.md` | Draft notice, only when asked |

Add `ph-compliance-report/` to the scanned repo's `.gitignore` if you do not want to commit it.

## Example

Here is part of a real report on [`fx-express-analytics`](evals/fixtures/fx-express-analytics), a small signup app with planted gaps. Full report: [docs/sample-report.md](docs/sample-report.md).

> **Summary:** 9 possible gaps: 3 high, 6 medium, 0 low.
>
> ### F-001: Inform data subjects before their personal data is collected
>
> - **Severity:** high (high: collection with no notice at all.)
> - **Obligation:** PH-DPA-NOTICE-001
>
> Personal data is collected at public/index.html:28-31 (signup form: full name, email, mobile number, password) and received at server.js:14, but no privacy notice was found in the codebase.
>
> **Evidence**
>
> - `public/index.html:29` (collection point): `<label>Email <input type="email" name="email" required></label>`
> - `server.js:14` (API handler receiving personal data): `const { fullName, email, mobileNumber, password } = req.body;`
>
> **Legal basis**
>
> - IRR-AMENDED Sec. 34(a)(2): "before the entry of his or her personal data into the processing system of the personal information controller, or at the next practical opportunity"
>
> **Suggested fix.** Add a privacy notice page (served from public/) and link it next to the 'Create account' button, before submission.

## Privacy

The scan runs locally. It makes no network calls and sends no code or data anywhere. Bundled scripts use the Python 3 standard library only.

## Disclaimer

Output is a technical gap analysis of the provided code, not legal advice. Have a qualified person (a Data Protection Officer or lawyer) review it.

The obligation rules in `references/ph/obligations.yaml` were reviewed by the project maintainer for plain-sense accuracy against the quoted legal text. A lawyer or DPO has not reviewed them.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). How it works: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Adding a jurisdiction

All Philippine material lives under `references/ph/`. Other jurisdictions plug in alongside it: see [docs/ADDING_A_JURISDICTION.md](docs/ADDING_A_JURISDICTION.md).

## License

[Apache-2.0](LICENSE)
