#!/usr/bin/env bash
# Run 122 (main session): the lab arm against the SCRATCH COPY of the lab database (r122m_scratch.py), from the code clone.
# No lock is taken, the lab database itself is not touched; the env file is sourced in a subshell only and never printed.
# Each attempt gets its own log. Usage: r122m_scratch_arm.sh <clone> <workspace> <label>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$1"; WS="$2"; LABEL="$3"
mkdir -p "$WS/logs" "$WS/tmp"; L="$WS/logs"
mapfile -t TESTS < "$T/r122-item-tests.txt"
cd "$C" || exit 1
echo "scratch arm $LABEL start $(date '+%H:%M:%S') tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ')"
( set -a; . "$W/lab/auto.env"; set +a
  "$PY" -X utf8 "$T/r122m_scratch.py" arm "$C" "${TESTS[@]}" > "$WS/tmp/$LABEL-lab-body.log" 2>&1; echo "pytest exit=$?" >> "$WS/tmp/$LABEL-lab-body.log" )
{ echo "tree $(git rev-parse --short HEAD)+item uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part three, targeted tests on the SCRATCH copy of the lab database (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"; cat "$WS/tmp/$LABEL-lab-body.log"; } > "$L/$LABEL-lab-1.log"
LX=$(tail -n 1 "$L/$LABEL-lab-1.log" | tr -d '\r')
echo "scratch arm: $LX"; grep -E " passed| failed| error" "$L/$LABEL-lab-1.log" | tail -n 2 | cut -c1-200
grep -E "^FAILED|^ERROR" "$L/$LABEL-lab-1.log" | head -n 14 | cut -c1-230
echo "scratch arm $LABEL end $(date '+%H:%M:%S')"
