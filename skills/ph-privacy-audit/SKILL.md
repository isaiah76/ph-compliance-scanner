---
name: ph-privacy-audit
description: Scan the current codebase for personal data collection, storage, logging and sharing, map it to Philippine Data Privacy Act (RA 10173), IRR and NPC obligations, and write a gap report with file:line evidence and verbatim legal citations. Use when the user asks for a Philippine data privacy audit, DPA/NPC gap analysis, or a privacy notice draft for a PH app.
license: Apache-2.0
compatibility: Requires Python 3.9+ (standard library only). Runs locally; makes no network calls.
metadata:
  author: isaiah76
  version: "0.2.0"
allowed-tools: Read Grep Glob Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*)
---

# PH Privacy Audit

Produce a technical gap analysis of the scanned code against data privacy obligations for one jurisdiction (default `ph`), plus an optional draft privacy notice.

## Hard rules

1. Use legal text only from the bundled files under `references/`. Never quote or cite law from memory. Legal basis quotes in the report are copied by the renderer from `obligations.yaml`; never type a quote yourself.
2. Never write "compliant", "non-compliant", "violates" or "in compliance". Write "possible gap", "no evidence found of …".
3. Stay local. Make no network calls. Do not send code or data anywhere. Do not install anything.
4. Every finding cites at least one `file:line` from the scanned repo. Obligations that code cannot show go to "Questions for your organization" (the renderer adds them).
5. Only obligations with `status: approved` are evaluated.
6. Every report ends with the disclaimer that it is not legal advice (the renderer adds it).

## Paths

- `SKILL_DIR` = the directory containing this `SKILL.md` file (in Claude Code, `${CLAUDE_SKILL_DIR}` expands to this path).
- `SCRIPTS` = `SKILL_DIR/scripts`, `REFS` = `SKILL_DIR/references`, `AGENTS` = `SKILL_DIR/agents`.
- `REPO` = the path the user gave, else the current working directory. Use absolute paths.
- `J` = the jurisdiction the user asked for, else `ph`. It must have `REFS/J/obligations.yaml`.
- `OUT` = a temporary scratch directory outside `REPO` (e.g. `/tmp/ph-privacy-audit-<repo-name>`) by default so the repository stays clean. Only use `REPO/ph-compliance-report` (or a path the user names) if the user asks to save or export the report files.

## Workflow

Run each script command exactly as shown, on its own: no `;`, `&&`, pipes or `echo`. That keeps it within the pre-approved `python3` rule.

Tell the user in one line that the audit is starting.

### 1. Deterministic scan

```bash
python3 SCRIPTS/build_inventory.py REPO --out-dir OUT --jurisdiction J
```

This writes `inventory.json`, `personal_data.json`, `sdks.json` and `consent.json` to `OUT`. If it fails, stop and show the error.

### 2. Scanner review

Run the **ph-scanner** subagent. Its task prompt must give the absolute values of `REPO`, `OUT`, `SKILL_DIR` and `J`. It reads the script output and the code, then writes `OUT/scanner_review.json`.

### 3. Privacy check

Run the **ph-privacy-checker** subagent with the same paths. It evaluates every approved, non-organizational obligation in `REFS/J/obligations.yaml` and writes `OUT/findings.candidate.json`.

### 4. Verification

Run the **ph-verifier** subagent with the same paths. It re-checks every finding against the code and writes `OUT/findings.json`.

### 5. Render

```bash
python3 SCRIPTS/render_report.py REPO --out-dir OUT --jurisdiction J
```

It also re-verifies every legal citation and checks agent-written text for banned wording. If it exits with status 1, it lists the problems. Send them to the ph-verifier subagent to fix `OUT/findings.json`, then render again. Stop after 2 failed attempts and show the problems to the user.

### 6. Privacy notice (only if the user asked for one)

Run the **ph-notice-drafter** subagent with the same paths. It writes `OUT/privacy-notice.md`.

### 7. Present the report directly in chat

- Read `OUT/report.md` (and `OUT/privacy-notice.md` if generated) and **present the rendered report directly in your reply**, keeping every `file:line` citation, verbatim legal quote, and disclaimer exactly as rendered (never rewrite or paraphrase legal quotes, and never introduce banned wording).
- Highlight the **Questions for your organization** (and any `[[TO CONFIRM]]` placeholders if a privacy notice was drafted) and invite the user to reply directly in chat to answer them, refine the privacy notice, fix specific gaps in code, or export `report.md` / `report.json` / `privacy-notice.md` to disk.
- If the user explicitly asked to save files, also list the paths written in `OUT`.

## Running the subagents

- **Claude Code (plugin install):** the subagent types are `ph-compliance-scanner-skill:ph-scanner`, `ph-compliance-scanner-skill:ph-privacy-checker`, `ph-compliance-scanner-skill:ph-verifier` and `ph-compliance-scanner-skill:ph-notice-drafter`. Run them one after another; each step needs the previous file.
- **Other harnesses with subagents** (e.g. Codex, Cursor, Antigravity, OpenCode): delegate each step sequentially to a subagent with the instructions in `AGENTS/<name>.md` and the four paths (`REPO`, `OUT`, `SKILL_DIR`, `J`).
- **Single-agent harnesses (or manual skill install):** do each step yourself in order by reading `AGENTS/<name>.md` and following its instructions, using the same paths.

## Working files in `OUT` (scratch directory, or `REPO/ph-compliance-report` if saving was requested)

| File | Written by |
|---|---|
| `inventory.json`, `personal_data.json`, `sdks.json`, `consent.json` | `build_inventory.py` |
| `scanner_review.json` | ph-scanner |
| `findings.candidate.json` | ph-privacy-checker |
| `findings.json` | ph-verifier |
| `report.md`, `report.json` | `render_report.py` |
| `privacy-notice.md` | ph-notice-drafter (on request) |
