#!/usr/bin/env bash
# Run 113, journey arm on the lab branch: wait until the full PostgreSQL suite has written its exit file, then run the
# 37 pytest-able browser journey files in ONE sequential process with the lab env sourced and AMC_TEST_PG=1 (the recipe
# of the run-73 closing). The env file is sourced inside a subshell and never printed. No model URL is set, so a journey
# that needs the local model cannot call it.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; R="$W/main"
LOG="$L/AD-60t-journeys-lab-1.log"
cd "$R" || exit 3
N=0
until [ -f "$L/AD-60t-pg-full-1.exit" ]; do sleep 5; N=$((N+1)); [ "$N" -lt 1440 ] || { echo "gave up waiting for the PostgreSQL suite after 2 hours" > "$LOG"; exit 5; }; done
sleep 3
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY" > "$LOG"; git status --short >> "$LOG"; exit 4; }
{
  echo "tree $(git rev-parse --short HEAD) uncommitted=0 | browser journeys, lab branch (env sourced, AMC_TEST_PG=1), 37 files in one sequential process, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d'), after the PostgreSQL suite exit file: $(cat "$L/AD-60t-pg-full-1.exit")"
  FILES=""
  for f in tests/browser_*.py; do b="${f#tests/}"; grep -q -x "$b" "$T/r113-journey-excluded.txt" || FILES="$FILES $f"; done
  echo "files:$(echo "$FILES" | wc -w)"
  set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs $FILES 2>&1
  CODE=$?
  echo "pytest exit=$CODE"
  echo "journeys end $(date '+%H:%M:%S')"
  exit 0
} > "$LOG" 2>&1
tail -c 600 "$LOG" | tr -d '\r'
