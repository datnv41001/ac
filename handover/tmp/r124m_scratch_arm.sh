#!/usr/bin/env bash
# Run 124 (main session): the lab arm against a SCRATCH COPY of the lab database (r124m_scratch.py), from the code clone.
# No lock is taken, the lab database itself is not touched; the env file is sourced in a subshell only and never printed.
# Each attempt gets its own log. Usage: r124m_scratch_arm.sh <clone> <workspace> <label> <scratch name> <what> [pytest args...]
#   <what> = item  -> the five test files of tmp/r124-item-tests.txt
#   <what> = new   -> the three new test ids only
#   <what> = trigger -> the lab-only test of the trigger only
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$1"; WS="$2"; LABEL="$3"; NAME="$4"; WHAT="$5"
mkdir -p "$WS/logs" "$WS/tmp"; L="$WS/logs"
case "$WHAT" in
  item) mapfile -t TESTS < "$T/r124-item-tests.txt" ;;
  new) TESTS=(tests/test_billing_payments.py -k "note_of_a_refund_decision") ;;
  trigger) TESTS=(tests/test_billing_payments.py::test_the_note_of_a_refund_decision_is_kept_by_the_database) ;;
  *) echo "unknown <what>"; exit 1 ;;
esac
cd "$C" || exit 1
echo "scratch arm $LABEL start $(date '+%H:%M:%S') tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') copy=$NAME what=$WHAT"
( set -a; . "$W/lab/auto.env"; set +a
  "$PY" -X utf8 "$T/r124m_scratch.py" arm "$C" "$NAME" "${TESTS[@]}" > "$WS/tmp/$LABEL-lab-body.log" 2>&1; echo "pytest exit=$?" >> "$WS/tmp/$LABEL-lab-body.log" )
{ echo "tree $(git rev-parse --short HEAD)+item uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 refund decision note, targeted tests on the scratch copy $NAME of the lab database (env sourced, AMC_TEST_PG=1), $WHAT, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"; cat "$WS/tmp/$LABEL-lab-body.log"; } > "$L/$LABEL-lab-1.log"
LX=$(tail -n 1 "$L/$LABEL-lab-1.log" | tr -d '\r')
echo "scratch arm: $LX"; grep -E " passed| failed| error" "$L/$LABEL-lab-1.log" | tail -n 2 | cut -c1-200
grep -E "^FAILED|^ERROR|^SKIPPED" "$L/$LABEL-lab-1.log" | cut -c1-230 | sort | uniq -c | sort -rn | head -n 14
echo "scratch arm $LABEL end $(date '+%H:%M:%S')"
