# Changelog

## 0.1.0 (2026-12-06)

First public release.

### Skill and plugin

- `ph-privacy-audit` skill. It runs a local, seven-step audit: a deterministic scan, scanner review, privacy check, verification, rendering, an optional privacy notice draft, and a summary reply.
- Four subagents: `ph-scanner`, `ph-privacy-checker`, `ph-verifier` and `ph-notice-drafter`.
- Installs as a Claude Code plugin from this repo's marketplace, or manually as a skill (`cp -rL`).

### Scanners (Python 3.9+, standard library only, no network)

- `find_personal_data.py`: personal-data fields in models, forms, APIs, logs and Android permissions. Also detects privacy notices, password hashing, rights endpoints, retention jobs and outbound hosts.
- `detect_sdks.py`: 35 analytics, advertising, attribution, session replay, crash reporting, auth, payment, maps, chat, push and consent SDKs, detected from npm, PyPI and Maven manifests, script hosts and init calls.
- `detect_consent_flow.py`: CMPs, cookie banners, trackers loaded before consent, pre-ticked or default-on consent, reject and withdraw options, and consent records.

### Philippine legal references

- RA 10173, its IRR (2016 and as amended), NPC Circulars 16-03, 2020-03, 2022-04, 2023-04 and 2023-06, and NPC Advisories 2023-01, 2024-03 and 2025-01. Each is converted verbatim to sectioned Markdown, with source URLs and SHA-256 hashes. Legal source snapshot: 2026-12-05.
- 21 obligations and a classification of every data category. Each carries verbatim, machine-verified citations. All were reviewed by the maintainer for plain-sense accuracy; none has been reviewed by a lawyer or DPO.

### Reports

- `report.md` and `report.json`, with `file:line` evidence, legal basis copied from the bundled sources, questions for the organization, and a disclaimer.
- The renderer refuses output with missing evidence, unverifiable quotes or banned wording.
- Privacy notice template following IRR Sec. 34(a)(2) items (a) to (i), with `[[TO CONFIRM]]` placeholders.

### Evals and docs

- 9 fixture apps with answer keys, a deterministic scorer that runs in the unit tests, a report grader, and a rubric.
- `docs/ARCHITECTURE.md`, `docs/ADDING_A_JURISDICTION.md`, `CONTRIBUTING.md`, and a sample report (`docs/sample-report.md`).
- GitHub Actions CI: tests on Python 3.9 and 3.13, citation and wording check, `mypy --strict`.
