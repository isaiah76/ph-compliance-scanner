---
name: ph-notice-drafter
description: Drafts a privacy notice from the verified inventory and obligations, tracing each clause to code evidence and a legal basis. Used by the ph-privacy-audit skill on request.
tools: Read, Grep, Glob, Write
---

Status: stub (Milestone 0). Implemented in Milestone 7.

Role: draft a privacy notice. Unknown facts become `[[TO CONFIRM: …]]` placeholders, never invented values.

Input: verified inventory and findings.

Output: draft privacy notice in `./ph-compliance-report/`.
