#!/usr/bin/env bash
# Run 122 (main session): rehearsal BEFORE the lock of everything the lock phase does with the lab, on the code clone: the
# runtime fingerprint check and, when approvable, the append (the lock record of the clone), the targeted tests on SQLite, the
# lab up + migrate run FROM THE CLONE (the lab database itself moves to version 4 here, before the lock — the records say so),
# the lab arm of the test files. No lock is taken; the env file is passed by path or sourced in a subshell only and never
# printed. Each attempt gets its own log label. The scratch copy must be green first (r122m_scratch.py).
# Usage: r122m_lab_rehearse.sh <clone> <workspace> <label> [--no-migrate]
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$1"; WS="$2"; LABEL="$3"
mkdir -p "$WS/logs" "$WS/tmp"; L="$WS/logs"
cd "$C" || exit 1
mapfile -t TESTS < "$T/r122-item-tests.txt"
echo "rehearsal $LABEL start $(date '+%H:%M:%S') tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ')"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LABEL-fp-check-1.out" 2>&1; FC=$?
grep "^RESULT" "$L/$LABEL-fp-check-1.out"
[ "$FC" -eq 0 ] || { echo "fingerprint check exit $FC"; tail -n 3 "$L/$LABEL-fp-check-1.out" | cut -c1-200; exit 1; }
if grep -q "RESULT: APPROVABLE" "$L/$LABEL-fp-check-1.out"; then
  "$PY" -X utf8 scripts/auto_runtime_lock.py append --reason "$(tr -d '\r\n' < "$T/r122-fp-reason.txt")" > "$L/$LABEL-fp-append.out" 2>&1 || { echo "APPEND FAILED"; tail -n 3 "$L/$LABEL-fp-append.out" | cut -c1-200; exit 1; }
  grep -E "^RESULT|^recorded" "$L/$LABEL-fp-append.out" | cut -c1-160
elif ! grep -q "RESULT: APPROVED" "$L/$LABEL-fp-check-1.out"; then
  echo "FINGERPRINT REFUSED OR UNKNOWN — STOP"; tail -n 4 "$L/$LABEL-fp-check-1.out" | cut -c1-200; exit 1
fi
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LABEL-fp-check-2.out" 2>&1; grep "^RESULT" "$L/$LABEL-fp-check-2.out"
git status --short | cut -c1-110
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$WS/tmp/$LABEL-sqlite-body.log" 2>&1; SX=$?
{ echo "tree $(git rev-parse --short HEAD)+item uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part three, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"; cat "$WS/tmp/$LABEL-sqlite-body.log"; echo "pytest exit=$SX"; } > "$L/$LABEL-sqlite-1.log"
echo "sqlite targeted exit $SX"; grep -E " passed| failed| error" "$L/$LABEL-sqlite-1.log" | tail -n 2 | cut -c1-200
[ "$SX" -eq 0 ] || { grep -E "^FAILED|^ERROR|^E  " "$L/$LABEL-sqlite-1.log" | head -n 12 | cut -c1-220; exit "$SX"; }
if [ "${4:-}" != "--no-migrate" ]; then
  "$PY" scripts/auto_lab.py up --env-file "$W/lab/auto.env" > "$L/$LABEL-lab-up.out" 2>&1; echo "lab up exit $?"
  "$PY" scripts/auto_lab.py migrate --env-file "$W/lab/auto.env" > "$L/$LABEL-lab-migrate.out" 2>&1; MX=$?
  echo "lab migrate exit $MX"; grep -v "password\|DSN\|postgres://" "$L/$LABEL-lab-migrate.out" | tail -n 4 | cut -c1-200
  [ "$MX" -eq 0 ] || exit "$MX"
  git status --short | cut -c1-110
fi
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$WS/tmp/$LABEL-lab-body.log" 2>&1; echo "pytest exit=$?" >> "$WS/tmp/$LABEL-lab-body.log" )
{ echo "tree $(git rev-parse --short HEAD)+item uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part three, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"; cat "$WS/tmp/$LABEL-lab-body.log"; } > "$L/$LABEL-lab-1.log"
LX=$(tail -n 1 "$L/$LABEL-lab-1.log" | tr -d '\r')
echo "lab arm: $LX"; grep -E " passed| failed| error" "$L/$LABEL-lab-1.log" | tail -n 2 | cut -c1-200
grep -E "^FAILED|^ERROR" "$L/$LABEL-lab-1.log" | head -n 12 | cut -c1-220
echo "rehearsal $LABEL end $(date '+%H:%M:%S')"
