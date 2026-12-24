#!/usr/bin/env bash
# Run 122 (main session): rehearsal of the DEFAULT SUITE on the code clone with the item files uncommitted (SQLite,
# AMC_TEST_PG unset, no lock): an early warning before the lock, where the lock phase runs it on the clean tree of the item
# commit. The first line of the log names the tree it ran on; the numbers are read from the log, never typed.
# Usage: r122m_default_rehearse.sh <clone> <workspace> <label>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
C="$1"; WS="$2"; LABEL="$3"
mkdir -p "$WS/logs"; L="$WS/logs"
cd "$C" || exit 1
[ -e "$L/$LABEL-default-1.log" ] && { echo "DEFAULT LOG ALREADY THERE: $L/$LABEL-default-1.log"; exit 1; }
echo "rehearsal $LABEL: default suite start $(date '+%H:%M:%S') tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ')"
{ echo "tree $(git rev-parse --short HEAD)+item uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | default suite (SQLite), AMC_TEST_PG unset, rehearsal on the clone before the lock, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
  env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider
  echo "pytest exit=$?"; } > "$L/$LABEL-default-1.log" 2>&1
echo "$(date '+%H:%M:%S') done" > "$L/$LABEL-default-1.done"
echo "rehearsal $LABEL: default suite end $(date '+%H:%M:%S')"
tail -2 "$L/$LABEL-default-1.log" | cut -c1-200
