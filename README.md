# PH Compliance Scanner

A Claude Code plugin that scans a software project for personal data handling and maps it to Philippine data privacy law: the Data Privacy Act of 2012 (RA 10173), its Implementing Rules and Regulations, and National Privacy Commission (NPC) issuances.

> **Status: pre-alpha (Milestone 0, scaffold).** Nothing works yet.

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

Copy `skills/ph-privacy-audit/` into `~/.claude/skills/` (or another harness that supports the `SKILL.md` format).

## Usage

TODO (Milestone 4).

## Privacy

The scan runs locally. It makes no network calls and sends no code or data anywhere. Bundled scripts use the Python 3 standard library only.

## Disclaimer

Output is a technical gap analysis of the provided code, not legal advice. Have a qualified person (a Data Protection Officer or lawyer) review it.

The obligation rules in `references/ph/obligations.yaml` were reviewed by the project maintainer for plain-sense accuracy against the quoted legal text. A lawyer or DPO has not reviewed them.

## Contributing

TODO.

## Adding a jurisdiction

TODO. All Philippine material lives under `references/ph/`; other jurisdictions will plug in alongside it.

## License

[Apache-2.0](LICENSE)
