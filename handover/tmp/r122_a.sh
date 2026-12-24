#!/usr/bin/env bash
# Run 122, part A (under the lock): take the lock with --item AD-59, the masked lock copy, the model «before» measure and
# the automation check (real mode only), then the runtime fingerprint CHECK at the head of the run (expect APPROVED at
# 52416d8: the item files are not copied yet — NO append here; the append happens in part FP after the sheet commit).
# The token is never printed. Every tool carries this run's label (AD-59h) or takes the label as an argument.
# Inputs: tmp/r122-item-files.txt (one repository path of the item per line), tmp/r122-item-tests.txt (the test files).
# Rehearsal on a clone (no lock, no model measure, no automation check):
#   R=<clone> WS=<temp W> REHEARSAL=1 bash r122_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59h
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "52416d8" ] || { echo "HEAD MOVED"; exit 1; }
mapfile -t FILES < "$T/r122-item-files.txt" || exit 1
mapfile -t TESTS < "$T/r122-item-tests.txt" || exit 1
[ "${#FILES[@]}" -ge 10 ] && [ "${#TESTS[@]}" -ge 4 ] || { echo "INPUT LISTS TOO SHORT: ${#FILES[@]} files, ${#TESTS[@]} tests"; exit 1; }
for f in "${FILES[@]}"; do [ -f "${SRC:-$T/r122-clone}/$f" ] || { echo "NOT IN ${SRC:-$T/r122-clone}: $f"; exit 1; }; done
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
# ---- the runtime fingerprint check of the head of the run: APPROVED expected at 52416d8, NO append, NO migrate here
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
[ -e "$L/$LB-fp-append.out" ] && { echo "AN APPEND LOG ALREADY EXISTS — part A must not append"; exit 1; }
date '+A end %H:%M:%S'
