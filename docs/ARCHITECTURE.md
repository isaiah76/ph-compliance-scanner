# Architecture

The skill splits each audit into two kinds of work:

- **Deterministic scripts** do everything that can be checked mechanically: they find personal-data fields, SDKs and consent code; validate evidence; copy legal quotes; and render the report.
- **Subagents** do the work that needs judgment: they read the code, decide whether an obligation applies, and explain the gap.

The scripts check the agents' output at each hand-off. An agent can be wrong about whether a gap exists. It cannot put an invented quote, a missing file or a fake line number into the final report.

## Pipeline

```
REPO ──► 1. build_inventory.py ──► inventory.json, personal_data.json, sdks.json, consent.json
                 │
                 ▼
         2. ph-scanner ──────────► scanner_review.json      (false positives, missed flows, third parties)
                 │
                 ▼
         3. ph-privacy-checker ──► findings.candidate.json  (one verdict per approved obligation)
                 │
                 ▼
         4. ph-verifier ─────────► findings.json            (re-checked against the code)
                 │
                 ▼
         5. render_report.py ────► report.md, report.json   (validates, then renders)
                 │                       │ problems? back to 4 (max 2 retries)
                 ▼
         6. ph-notice-drafter ───► privacy-notice.md        (only on request)
```

`skills/ph-privacy-audit/SKILL.md` runs these steps in order using a temporary scratch directory (`OUT`) by default, then presents the rendered report (and optional privacy notice) directly in the chat. Files are written to `REPO/ph-compliance-report/` only when the user asks to save them.

### 1. Deterministic scan

`scripts/build_inventory.py` runs three scanners and merges their output.

| Script | Finds | Driven by |
|---|---|---|
| `find_personal_data.py` | Personal-data fields in models, forms, API handlers, logs and permissions. Also code signals: privacy notice, password hashing, rights endpoints, retention jobs, outbound URLs. | `references/common/data-categories.yaml`, `code-signals.yaml` |
| `detect_sdks.py` | Third-party SDKs from npm, PyPI and Maven manifests, script hosts and init calls. | `references/common/sdk-catalog.yaml` |
| `detect_consent_flow.py` | CMPs, cookie banners, trackers loaded before consent, pre-ticked boxes, reject and withdraw options, consent records. | The SDK catalog, plus patterns in the script |

The inventory joins each data category with its legal classification from `references/<j>/classification.yaml`, for example "health" as sensitive personal information. Every hit carries `file:line` and a snippet. Long digit runs and secrets are masked in snippets.

The scanners favor recall: they flag anything that might be personal data. Step 2 removes the false positives.

### 2–4. Subagents

The agent definitions live in `agents/`. Each one gets the same four paths: `REPO`, `OUT`, `SKILL_DIR` and `J` (the jurisdiction).

| Agent | Reads | Writes | Job |
|---|---|---|---|
| ph-scanner | Scanner output, code | `scanner_review.json` | Drops false positives. Adds data flows and third parties the scripts missed. |
| ph-privacy-checker | Inventory, review, `obligations.yaml`, code | `findings.candidate.json` | Gives each approved, code-detectable obligation one verdict: a finding, `no_gap_found` or `not_applicable`. Every finding needs evidence. |
| ph-verifier | Candidate findings, code | `findings.json` | Re-reads every cited line. Drops or downgrades unsupported claims. Fixes wording. Runs `verify_citations.py`. |
| ph-notice-drafter | `report.json`, obligations, the notice template | `privacy-notice.md` | Fills `assets/privacy-notice-template.md`. Anything not shown in code stays a `[[TO CONFIRM]]` placeholder. |

In Claude Code, plugin subagents run via `ph-compliance-scanner-skill:<name>`. Other subagent-capable harnesses (Codex, Cursor, Antigravity, OpenCode) delegate using `agents/<name>.md`, and single-agent harnesses read each `agents/<name>.md` and run the steps inline.

### 5. Render

`scripts/render_report.py` refuses to render (exit 1, with a list of problems) unless all of these hold:

- Every approved, code-detectable obligation has exactly one verdict.
- Every evidence item names a file that exists in the repo and a line inside that file.
- Severity and confidence use the allowed values.
- No organizational obligation appears as a finding.

When the checks pass, the renderer:

- Copies each finding's legal basis (instrument, section, quote) from `obligations.yaml` by obligation ID. **Agents never type legal quotes.**
- Adds a question for each organizational obligation (DPO, registration, breach procedure, PIA), since code cannot show these.
- Re-verifies every citation and checks all agent-written text for banned wording.
- Adds the disclaimer.

## Guards

| Risk | Guard |
|---|---|
| Invented or paraphrased legal text | Quotes live only in `obligations.yaml` and `classification.yaml`. `verify_citations.py` checks that each quote is a whitespace-normalized substring of the cited section. This runs in the unit tests, the verifier step and the renderer. |
| Wrong section | The anchor must exist, and the section's leading number must equal the anchor's section number. Each instrument maps to one file. |
| Invented evidence | The renderer checks every `file:line` against the repo. |
| Legal conclusions | Banned-wording regex (for example `compliant`, `violat*`, `unlawful`) over all authored text. Quotes, code, paths and HTML comments are skipped. |
| Unreviewed rules | Only entries with `status: approved` are used. Each records its review in `review:`. |
| Data leaving the machine | Scripts use the standard library only and make no network calls. Agents are told the same. `metadata.network_calls` is 0. |

## Reference data

```
references/
  common/                       jurisdiction-neutral
    data-categories.yaml        category id, name tokens, line patterns, permissions
    code-signals.yaml           signal groups (transparency, security, rights, retention, ...)
    sdk-catalog.yaml            SDKs: packages, hosts, init patterns, data, region, sources
  ph/
    statutes/, regulations/, advisories/   legal sources as Markdown with <a id> anchors per section
    SOURCES.md                  instrument ids, official URLs, SHA-256 of originals, snapshot date
    INGESTION_LOG.md, PROOFREADING.md      what conversion dropped or moved, and known text defects
    obligations.yaml            rules: legal basis, applies_when, code signals, severity guide, fix
    classification.yaml         category -> personal / sensitive / ambiguous, with legal basis
```

The legal Markdown is produced by `tools/ingest_pdf.py`, a dev-only tool that uses poppler `pdftotext`. It never rewrites legal text. A built-in self-check asserts that the output's word stream equals the PDF's word stream, minus the page furniture it drops and logs.

`scripts/miniyaml.py` parses the YAML subset these files use, so no PyYAML dependency is needed.

## Packaging

- `.claude-plugin/plugin.json` (with explicit `agents` paths into `skills/ph-privacy-audit/agents/`) and `marketplace.json` package the repo for Claude Code.
- `.antigravity-plugin/plugin.json` packages the repo for Antigravity, and `.cursor-plugin/plugin.json` packages it for Cursor.
- `skills/ph-privacy-audit/` is self-contained (`SKILL.md`, `assets/`, `scripts/`, `references/`, `agents/`) with zero symlinks anywhere in the repository, so installers (`npx skills add`, `cp -r`, Windows clones) work out of the box.
- Scripts locate skill data with `Path(__file__).resolve().parents[1]`, which works in both repo checkouts and copied skill directories.

## Evals

- `evals/fixtures/` holds 9 small apps with planted gaps and one clean control. `evals/expected/` holds their answer keys, outside the fixtures so agents never see them.
- `skills/ph-privacy-audit/scripts/run_evals.py` scores the deterministic layer, and runs inside the unit tests. With `--reports` it grades full skill runs for recall, false positives, citations, evidence and wording.
- `evals/run_e2e.sh` runs the paid full pipeline.
- See `evals/RUBRIC.md` and `evals/RESULTS.md`.
