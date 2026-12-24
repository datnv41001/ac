#!/usr/bin/env bash
# Run 124 (main session): record the runtime fingerprint of the code clone's tree in the CLONE's lock record only (check
# APPROVABLE -> append with the run's reason -> check APPROVED), so that a rehearsal of the default suite on the clone is
# meaningful: the adapter gate refuses a tree whose fingerprint is not recorded (29 tests of five files, as in the suite
# rehearsal of run 119 and of this run's first attempt). No lock is taken, nothing is migrated, the real repository and its
# lock record are not touched. Each attempt gets its own label.
# Usage: r124m_fp_clone.sh <clone> <workspace> <label>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$1"; WS="$2"; LABEL="$3"
mkdir -p "$WS/logs"; L="$WS/logs"
cd "$C" || exit 1
echo "$LABEL: tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') at $(date '+%H:%M:%S')"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LABEL-fp-check-1.out" 2>&1; FC=$?
grep "^RESULT" "$L/$LABEL-fp-check-1.out"
[ "$FC" -eq 0 ] || { echo "fingerprint check exit $FC"; tail -n 3 "$L/$LABEL-fp-check-1.out" | cut -c1-200; exit 1; }
if grep -q "RESULT: APPROVABLE" "$L/$LABEL-fp-check-1.out"; then
  "$PY" -X utf8 scripts/auto_runtime_lock.py append --reason "$(tr -d '\r\n' < "$T/r124-fp-reason.txt")" > "$L/$LABEL-fp-append.out" 2>&1 || { echo "APPEND FAILED"; tail -n 3 "$L/$LABEL-fp-append.out" | cut -c1-200; exit 1; }
  grep -E "^RESULT|^recorded" "$L/$LABEL-fp-append.out" | cut -c1-160
elif ! grep -q "RESULT: APPROVED" "$L/$LABEL-fp-check-1.out"; then
  echo "FINGERPRINT REFUSED OR UNKNOWN — STOP"; tail -n 4 "$L/$LABEL-fp-check-1.out" | cut -c1-200; exit 1
fi
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LABEL-fp-check-2.out" 2>&1; grep "^RESULT" "$L/$LABEL-fp-check-2.out"
grep -q "RESULT: APPROVED" "$L/$LABEL-fp-check-2.out" || { echo "THE RECORDED FINGERPRINT OF THE CLONE IS NOT APPROVED — STOP"; exit 1; }
git status --short | cut -c1-110
echo "$LABEL: fingerprint of the clone recorded and approved at $(date '+%H:%M:%S')"
