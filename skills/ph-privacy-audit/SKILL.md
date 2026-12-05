---
name: ph-privacy-audit
description: Scan the current codebase for personal data collection, storage, logging and sharing, map it to Philippine Data Privacy Act (RA 10173), IRR and NPC obligations, and write a gap report with file:line evidence and verbatim legal citations. Use when the user asks for a Philippine data privacy audit, DPA/NPC gap analysis, or a privacy notice draft for a PH app.
license: Apache-2.0
compatibility: Requires Python 3 (standard library only). Runs locally; makes no network calls.
---

# PH Privacy Audit

> Status: stub (Milestone 0). The workflow is implemented in Milestone 4.

## Purpose

Produce a technical gap analysis of the scanned code against Philippine data privacy obligations, plus an optional draft privacy notice.

## Hard rules

1. Use legal text only from the bundled reference files. Never quote or cite law from memory.
2. Never state that code is "compliant" or "non-compliant". Report "possible gaps" and "no evidence found of …".
3. Stay local. Make no network calls and send no code or data anywhere.
4. Every finding cites at least one `file:line`, or is listed as an organizational question.
5. Every legal basis cites instrument + section and a short quote found verbatim in the bundled reference file.
6. Every report ends with a disclaimer: this is not legal advice and needs review by a qualified person (DPO or lawyer).

## Workflow

TODO (M4): scanner, privacy checker, verifier, then optional notice drafter. Output goes to `./ph-compliance-report/`.
