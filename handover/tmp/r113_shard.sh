#!/usr/bin/env bash
# Run 113, journey arm: run one shard of the browser journeys (AMC_TEST_PG unset, no lab env: the journeys that need the
# PostgreSQL lab or the local model skip themselves). usage: r113_shard.sh <shard number> <attempt>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; R="$W/main"
N="$1"; ATTEMPT="$2"
LOG="$L/AD-60t-journeys-shard-$N-$ATTEMPT.log"
cd "$R" || exit 3
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 4; }
{
  echo "tree $(git rev-parse --short HEAD) uncommitted=0 | browser journeys shard $N of 4 (files: $(wc -l < "$T/r113-shard-$N.txt")), AMC_TEST_PG unset, no lab env, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
  env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider $(tr '\n' ' ' < "$T/r113-shard-$N.txt") 2>&1
  CODE=$?
  echo "pytest exit=$CODE"
  echo "shard end $(date '+%H:%M:%S')"
  exit 0
} > "$LOG" 2>&1
tail -c 400 "$LOG" | tr -d '\r'
