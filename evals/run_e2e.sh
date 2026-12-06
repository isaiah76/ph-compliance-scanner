#!/usr/bin/env bash
# Run the full skill on eval fixtures with headless Claude Code (paid; see evals/RUBRIC.md).
# Usage: evals/run_e2e.sh [FIXTURE ...]   (default: all fixtures)
# Reports go to evals/runs/<fixture>/ (git-ignored), logs to evals/runs/logs/.
# Stops at the first usage-limit hit so finished reports are kept.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
OUT=$REPO/evals/runs
mkdir -p "$OUT/logs"
[ $# -gt 0 ] || set -- $(ls "$REPO/evals/fixtures")
for fx in "$@"; do
  tmp=$(mktemp -d); work=$tmp/$fx  # folder named after the fixture, so reports show its name
  mkdir "$work"
  cp -r "$REPO/evals/fixtures/$fx/." "$work/"
  (cd "$work" && git init -q && git add -A && git -c user.name=eval -c user.email=eval@example.invalid commit -qm init)
  start=$(date +%s)
  (cd "$work" && claude -p "Run a Philippine data privacy audit of this repository with the ph-privacy-audit skill and save the report files to ph-compliance-report/." \
    --plugin-dir "$REPO" --permission-mode acceptEdits \
    --allowedTools "Bash(python3 *)" "Read" "Grep" "Glob" "Write" "Edit" "Agent" "Skill" \
    --output-format stream-json --verbose > "$OUT/logs/$fx.jsonl" 2> "$OUT/logs/$fx.err")
  rc=$?
  rm -rf "$OUT/$fx"; mkdir -p "$OUT/$fx"
  cp -r "$work/ph-compliance-report/." "$OUT/$fx/" 2>/dev/null
  rm -rf "$tmp"
  echo "$fx exit=$rc secs=$(( $(date +%s) - start )) report=$([ -f "$OUT/$fx/report.json" ] && echo yes || echo no)"
  if tail -1 "$OUT/logs/$fx.jsonl" | grep -q "hit your"; then echo "usage limit reached at $fx; rerun the rest later"; break; fi
done
