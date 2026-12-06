# Changelog

## 0.2.1 (2026-12-06)

Concise, plain-English audit reports grouped directly by severity, with Limitations and disclaimer removed from generated reports.

### Report output and readability

- Redesigned `report.md` in `render_report.py` to jump straight into `High priority`, `Medium priority`, and `Low priority` numbered findings with a plain-English summary, `- **Fix:**`, and `- **Law:**` (one verbatim legal quote with readable law labels), followed by `Checks with no issues found` and `Questions for your team`.
- Removed the metadata header table, skipped-directory list, data inventory / third-party / outbound hosts tables, raw code snippets and `grep` search logs, `not_applicable` rows, and `Limitations and disclaimer` from generated reports (full structured inventory and validated `file:line` evidence remain in `report.json`).
- Updated `ph-privacy-checker` and `ph-verifier` prompts to write concise, everyday language free of internal scanner filenames and regex/grep syntax, and updated `SKILL.md`, `docs/sample-report.md`, `README.md`, `docs/ARCHITECTURE.md`, and `AGENTS.md`.
- Expanded renderer unit tests to 66 passing tests covering direct severity grouping, absence of report disclaimers/limitations, and `verify_citations.py` validation on rendered Markdown.

## 0.2.0 (2026-12-06)

Multi-harness packaging, chat-first audit output, scanner and validation fixes, and full eval coverage.

### Multi-harness support and packaging

- Self-contained `skills/ph-privacy-audit/` directory with zero symlinks anywhere in the repository (`npx skills add isaiah76/ph-compliance-scanner`, plain `cp -r`, standalone CLI).
- Native manifests for Antigravity (`.antigravity-plugin/plugin.json`) and Cursor (`.cursor-plugin/plugin.json`), explicit `agents` paths in `.claude-plugin/plugin.json`, and bundled `icon.jpg` across manifests.
- Harness-agnostic `SKILL.md` and subagent prompts supporting Claude Code, Antigravity, OpenAI Codex, Cursor, GitHub Copilot, and OpenCode.
- Standalone `tool_version` resolution from `SKILL.md` `metadata.version` (fallback to `.claude-plugin/plugin.json`).

### Chat-first audit workflow

- Audit reports and follow-up organizational questions are presented directly in chat by default using a temporary scratch directory, keeping the scanned repository clean unless the user asks to save report files.

### Scanners and validation

- Single-pass repository walk and file read in `build_inventory.py`, with non-mutating `Detector.result()`.
- Multi-line block-comment skipping (`/* ... */`, `<!-- ... -->`) via `iter_code_lines()` across all scanners, including skipping commented-out SDKs in `detect_sdks.py`.
- Hardened `render_report.py`: rejects contradictory or duplicate obligation verdicts, organizational/unapproved obligations in any verdict list, boolean evidence lines, invalid `scanner_review.json` categories/`file:line`, and banned wording in reviewed third-party fields.
- Added `--repo` support to `verify_citations.py` to validate evidence comments and obligation IDs in Markdown privacy notices.

### Evals and tests

- Recorded graded full-pipeline runs for all 9 fixtures (24/24 recall, 100% citation/evidence/wording pass rate), corrected eval answer keys, and tightened `fx-clean`.
- Expanded unit test suite to 65 tests; verified on Python 3.9, Python 3.13, and `mypy --strict`.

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
