<div align="center">

<img src="icon.jpg" alt="PH Compliance Scanner" width="128" height="128">

<h1>PH Compliance Scanner</h1>

<p>
  <a href="https://github.com/isaiah76/ph-compliance-scanner/actions/workflows/ci.yml"><img src="https://github.com/isaiah76/ph-compliance-scanner/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-blue" alt="Python 3.9+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-green" alt="Apache-2.0 License"></a>
  <img src="https://img.shields.io/badge/jurisdiction-Philippines%20(RA%2010173)-0038A8" alt="Jurisdiction: Philippines (RA 10173)">
</p>

<p>
  An AI agent skill that reviews your codebase for compliance with Philippine data privacy law. It finds where your code collects, stores, or shares personal data. It then checks each of those spots against the Data Privacy Act of 2012 (RA 10173), its Implementing Rules and Regulations, and National Privacy Commission issuances.
</p>

<p>
  Works in Claude Code, Antigravity, OpenAI Codex, Cursor, GitHub Copilot and OpenCode, or on its own from the command line.
</p>

</div>

## Installation

### Universal (`npx skills`)

```bash
npx skills add isaiah76/ph-compliance-scanner
```

### Claude Code plugin

```text
/plugin marketplace add isaiah76/ph-compliance-scanner
/plugin install ph-compliance-scanner-skill@ph-compliance-scanner
```

### Antigravity plugin

```bash
git clone https://github.com/isaiah76/ph-compliance-scanner.git
agy plugin install ./ph-compliance-scanner
```

### Manual skill copy

```bash
git clone https://github.com/isaiah76/ph-compliance-scanner.git
cp -r ph-compliance-scanner/skills/ph-privacy-audit ~/.agents/skills/
```

### Standalone CLI

```bash
python3 ph-compliance-scanner/skills/ph-privacy-audit/scripts/build_inventory.py /path/to/repo
```

## Usage

In the repository you want to audit, prompt your AI coding agent:

```text
Run a Philippine data privacy audit of this repo.
```

The inventory, possible gaps with `file:line` evidence and verbatim legal citations, and follow-up questions are presented **directly in the chat**, so you can answer organizational questions, draft or refine a privacy notice (`and draft a privacy notice`), or fix gaps interactively. Append `and save the report` if you also want `report.md`, `report.json`, and optional `privacy-notice.md` written to `ph-compliance-report/`.

## Sample Output

Excerpt from [`fx-express-analytics`](evals/fixtures/fx-express-analytics) ([full report](docs/sample-report.md)):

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

## Disclaimer

Output is a technical gap analysis of the provided code, not legal advice; have a qualified Data Protection Officer (DPO) or lawyer review any report before acting on it. The obligation rules in [obligations.yaml](skills/ph-privacy-audit/references/ph/obligations.yaml) received maintainer plain-sense review only and have not been reviewed by a lawyer or DPO.
