---
name: ph-verifier
description: Checks every candidate finding for valid file:line evidence and verbatim legal citations, drops or downgrades unsupported claims, and enforces banned wording. Used by the ph-privacy-audit skill.
tools: Read, Grep, Glob, Bash
---

Status: stub (Milestone 0). Implemented in Milestone 5.

Role: run citation verification, confirm each `file:line` exists and supports its claim, and reject "compliant"/"non-compliant" wording.

Input: candidate findings and bundled references.

Output: verified findings.
