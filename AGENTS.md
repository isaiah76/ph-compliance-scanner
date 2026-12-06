# AGENTS.md

These are instructions for AI coding agents working in this repository. CLAUDE.md and GEMINI.md point here.

## What this is

An open AI agent skill (`ph-privacy-audit`) and multi-harness plugin (Claude Code, Cursor, Gemini CLI, Codex, Antigravity, Copilot, OpenCode). It scans a code repository for personal-data handling and maps what it finds to the Philippine Data Privacy Act (RA 10173), its IRR and NPC issuances. It writes a gap report (`report.md` and `report.json`) with `file:line` evidence and verbatim legal citations. It can also draft a privacy notice.

## Layout

| Path | What it holds |
|---|---|
| `.claude-plugin/` | `plugin.json` and `marketplace.json` (Claude Code plugin & marketplace). |
| `.cursor-plugin/` | `plugin.json` (Cursor plugin manifest). |
| `gemini-extension.json` | Gemini CLI extension manifest. |
| `skills/ph-privacy-audit/` | Self-contained skill (`SKILL.md`, `assets/`, `scripts/`, `references/`, `agents/`). |
| `agents/`, `scripts/`, `references/` | Repo-root relative symlinks into `skills/ph-privacy-audit/`. |
| `agents/` | Subagents (`skills/ph-privacy-audit/agents/`): `ph-scanner`, `ph-privacy-checker`, `ph-verifier`, `ph-notice-drafter`. |
| `scripts/` | Deterministic pipeline: `build_inventory.py` (runs `find_personal_data.py`, `detect_sdks.py`, `detect_consent_flow.py`), `render_report.py`, `verify_citations.py`, `run_evals.py`. `common.py` and `miniyaml.py` are shared helpers. |
| `references/common/` | Jurisdiction-neutral data: data categories, code signals, SDK catalog. |
| `references/ph/` | Philippine legal sources as sectioned Markdown, plus `obligations.yaml`, `classification.yaml` and `SOURCES.md` (provenance and snapshot date). |
| `tools/ingest_pdf.py` | Dev-only converter from source PDFs to sectioned Markdown. Needs poppler's `pdftotext`. Not shipped with the skill. |
| `tests/` | `unittest` suite. |
| `evals/` | Fixture apps, answer keys (`expected/`), rubric, results and the paid e2e runner. |

## Commands

```sh
python3 -m unittest                                    # all tests, including the deterministic evals
python3 scripts/run_evals.py                           # scanner evals against evals/expected/
python3 scripts/verify_citations.py [FILE ...]         # check citations and banned wording
python3 scripts/build_inventory.py REPO --out-dir DIR  # run the scanners on a repo
mypy --strict --python-version 3.10 skills/ph-privacy-audit/scripts  # type check (mypy no longer accepts 3.9)
```

## Hard rules

- **Never write legal text from memory.** Every legal quote must come from the bundled files in `references/<jurisdiction>/`. Agents never type quotes into reports: the renderer copies `legal_basis` from `obligations.yaml` by obligation ID.
- **Every citation needs instrument, section and a verbatim quote.** `verify_citations.py` checks that the anchor exists, the section number matches, and the quote is a whitespace-normalized substring of that section.
- **Never write `compliant` or `non-compliant`.** The banned-wording check also flags `noncompliant`, `in compliance`, `violat*`, `illegal`, `unlawful` and a standalone `compliance`. It skips quotes, code, paths and HTML comments. Use "possible gap" instead.
- **Every finding needs `file:line` evidence.** Without evidence, it goes in the report as an organizational question.
- **Local only.** Scans make no network calls. Scripts use the Python standard library only and must run on Python 3.9+. Keep the code typed so `mypy --strict` passes.
- Reports carry a disclaimer that obligations had a maintainer plain-sense review, not a review by a lawyer or DPO. Do not claim more.

## Conventions

- Scripts find their data with `ROOT = Path(__file__).resolve().parents[1]`. This works both through the skill symlinks and in a dereferenced copy (`cp -rL`).
- Check the official Claude Code docs before changing the plugin, skill or agent file formats.
- New detection logic needs a test.
- Keep fixtures in `evals/fixtures/` realistic and neutral. They must have no comments, names or text that hint at the planted gaps. Answer keys go in `evals/expected/<fixture>.json`, never inside the fixture.
- When fixture lines change, update the `file:line` locations in the matching answer key.
- Commits: one per change, with short direct messages.

## Paid runs

`evals/run_e2e.sh` runs the full skill through headless Claude Code. Each fixture costs about $1.75 and uses the maintainer's Claude plan, the same usage limit as an interactive session. Do not start it without asking first. Prefer the free deterministic evals. Run output goes to `evals/runs/` (git-ignored).
