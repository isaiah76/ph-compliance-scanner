---
name: ph-scanner
description: Builds the personal data inventory (inventory.json) for a codebase by running the bundled detection scripts and reading code to fill gaps. Used by the ph-privacy-audit skill.
tools: Read, Grep, Glob, Bash
---

Status: stub (Milestone 0). Implemented in Milestone 4.

Role: inventory what personal data the app collects, stores, logs and shares, and with which third parties and hosts.

Input: the repository to scan.

Output: `inventory.json` with `file:line` evidence for every entry.
