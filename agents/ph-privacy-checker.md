---
name: ph-privacy-checker
description: Evaluates each approved obligation for the active jurisdiction against inventory.json and produces candidate findings with evidence and legal basis. Used by the ph-privacy-audit skill.
tools: Read, Grep, Glob
---

Status: stub (Milestone 0). Implemented in Milestone 4.

Role: map the data inventory to obligations from the active jurisdiction's `obligations.yaml`. Never use legal text from memory.

Input: `inventory.json`, the jurisdiction's `obligations.yaml` and bundled references.

Output: candidate findings and organizational questions.
