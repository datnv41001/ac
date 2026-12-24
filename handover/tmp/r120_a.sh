#!/usr/bin/env bash
# Run 120, part A (under the lock): take the lock with --item AD-59 (label AD-59f), the masked lock copy, the model
# «before» measure and the automation check (real mode only), then the runtime fingerprint CHECK at the head of the run
# (expect APPROVED at 24b7299: the page files are not copied yet — this run records NO fingerprint; static files and
# tests lie outside the fingerprint scope, so EVERY check of this run must answer APPROVED and NO append may exist).
# The token is never printed; run-begin stderr goes to its own file and is never printed (exit 3 = another run holds
# the lock; anything but 0 = stop). Then the journey's RED log (produced by the main session on the code clone BEFORE
# the lock: the third journey against the old page) is copied byte for byte into logs/.
# Inputs: tmp/r120-item-files.txt, tmp/r120-item-tests.txt, tmp/r120-journey-red.log (REDLOG overridable in a rehearsal).
# Rehearsal on a clone (no lock, no model measure, no automation check; only the fingerprint check):
#   R=<clone> WS=<temp W> REHEARSAL=1 REDLOG=<red log> bash r120_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59f
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "24b7299" ] || { echo "HEAD MOVED"; exit 1; }
mapfile -t FILES < "$T/r120-item-files.txt" || exit 1
mapfile -t TESTS < "$T/r120-item-tests.txt" || exit 1
[ "${#FILES[@]}" -eq 4 ] && [ "${#TESTS[@]}" -eq 4 ] || { echo "INPUT LISTS WRONG: ${#FILES[@]} files, ${#TESTS[@]} tests"; exit 1; }
for f in "${FILES[@]}"; do [ -f "${SRC:-$T/r120-clone}/$f" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "NOT IN ${SRC:-$T/r120-clone}: $f"; exit 1; }; done
REDLOG="${REDLOG:-$T/r120-journey-red.log}"
[ -f "$REDLOG" ] || { echo "JOURNEY RED LOG MISSING: $REDLOG (the main session produces it on the clone before the lock)"; exit 1; }
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken, no model measure, no automation check"
else
  [ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT"; exit 1; }
  [ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
  "$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-59 > "$L/$LB-run-begin.out" 2> "$L/$LB-run-begin.err"; RB=$?
  echo "run-begin exit $RB"
  if [ "$RB" -ne 0 ]; then
    if [ "$RB" -eq 3 ]; then echo "ANOTHER RUN HOLDS THE LOCK (exit 3) — STOP"; else echo "run-begin failed ($RB); STALE lines: $(grep -c STALE "$L/$LB-run-begin.out")"; fi
    exit 1
  fi
  date '+lock taken %H:%M:%S'
  "$PY" -X utf8 "$T/r116_lockcopy.py" "$W/lab/RUN.lock" "$L/$LB-lock.txt" AD-59 || exit 1
  "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected at 24b7299, NO append, NO migrate here
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
grep -q "APPROVABLE" "$L/$LB-fpcheck-head.out" && { echo "APPROVABLE AT THE HEAD — THE RUNTIME TREE MOVED — STOP"; exit 1; }
grep -q "REFUSED" "$L/$LB-fpcheck-head.out" && { echo "REFUSED AT THE HEAD — STOP"; exit 1; }
ls "$L"/"$LB"-fp-append*.out >/dev/null 2>&1 && { echo "AN APPEND LOG ALREADY EXISTS — this run records NO fingerprint"; exit 1; }
# ---- the journey's RED log of the third journey against the OLD page: byte copy into the logs of this run
cp "$REDLOG" "$L/$LB-journey-red.log"
cmp -s "$REDLOG" "$L/$LB-journey-red.log" || { echo "RED LOG COPY DIFFERS"; exit 1; }
echo "journey red log copied: $(grep -cE 'failed' "$L/$LB-journey-red.log") failed lines, $(wc -l < "$L/$LB-journey-red.log") lines"
date '+A end %H:%M:%S'
