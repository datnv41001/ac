#!/usr/bin/env bash
# Run 125, part A (under the lock; run-begin is taken by the MAIN SESSION before this script): the masked lock copy check,
# the model «before» measure and the automation check (real mode only), then the runtime fingerprint CHECK at the head of
# the run (expect APPROVED at 3ac49c4 — the records tree of run 124, fingerprint 2d202fae656d, record no. 222: the item
# files are not copied yet — NO append here; the append happens in part FP after the sheet commit).
# The token is never printed. Every tool carries this run's label (AD-59k) or takes the label as an argument.
# Inputs: tmp/r125-item-files.txt (one repository path of the item per line), tmp/r125-item-tests.txt (the test files).
# Rehearsal on a clone (no lock, no model measure, no automation check):
#   R=<clone> WS=<temp W> REHEARSAL=1 bash r125_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59k
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "3ac49c4" ] || { echo "HEAD MOVED"; exit 1; }
mapfile -t FILES < "$T/r125-item-files.txt" || exit 1
mapfile -t TESTS < "$T/r125-item-tests.txt" || exit 1
[ "${#FILES[@]}" -ge 2 ] && [ "${#TESTS[@]}" -ge 5 ] || { echo "INPUT LISTS TOO SHORT: ${#FILES[@]} files, ${#TESTS[@]} tests"; exit 1; }
for f in "${FILES[@]}"; do [ -f "${SRC:-$T/r125-clone}/$f" ] || { echo "NOT IN ${SRC:-$T/r125-clone}: $f"; exit 1; }; done
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken (run-begin is the main session's step), no model measure, no automation check"
else
  [ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING (run-begin must have been taken by the main session first)"; exit 1; }
  [ -s "$L/$LB-lock.txt" ] || { echo "MASKED LOCK COPY MISSING"; exit 1; }
  [ ! -e "$L/$LB-model-before.txt" ] && "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected at 3ac49c4, NO append, NO migrate here
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
grep -q "2d202fae656d" "$L/$LB-fpcheck-head.out" || { echo "THE HEAD FINGERPRINT IS NOT THE RECORD OF RUN 124 (222) — STOP"; exit 1; }
[ -e "$L/$LB-fp-append.out" ] && { echo "AN APPEND LOG ALREADY EXISTS — part A must not append"; exit 1; }
date '+A end %H:%M:%S'
