#!/usr/bin/env bash
# Run 116: the default suite on the clean tree of the item commit (SQLite, AMC_TEST_PG unset). Started in the background under the
# lock; the records are written after its last line or, in the mode «suite still running», name it as still running.
# Writes logs/AD-59b-default-1.log: first line «tree <code> uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started
# HH:MM:SS on YYYY-MM-DD», then pytest's output, then «pytest exit=N».
# Rehearsal on a copy of the clone before the lock (a different log name through LB): R=<copy> L=<log folder> LB=AD-59b-rehearsal bash r116_default.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; LB="${LB:-AD-59b}"; L="${L:-$W/logs}"
cd "$R" || exit 1
CODE="$(git rev-parse --short HEAD)"; UN="$(git status --porcelain | wc -l | tr -d ' ')"
{
  echo "tree $CODE uncommitted=$UN | default suite (SQLite), AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
  env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider ${EXTRA:-}
  echo "pytest exit=$?"
} > "$L/$LB-default-1.log" 2>&1
echo "$(date '+%H:%M:%S') done" > "$L/$LB-default-1.done"
