#!/usr/bin/env bash
# Run 127, part A (under the lock; run-begin is taken by the MAIN SESSION before this script): the masked lock copy check,
# the model «before» measure and the automation check (real mode only), then the runtime fingerprint CHECK at the head of
# the run (expect APPROVED at 38ab5ce — the records tree of run 126, fingerprint 8102935b98cf, record no. 223: the five item
# files are not copied yet — NO append here; app/static and tests/ are outside the fingerprint scope, this run never appends).
# Then the red journey log of the page agent (tmp/r127-journey-red.log, run by the main session on a clone BEFORE the lock)
# is copied BYTE FOR BYTE to logs/AD-59m-journey-red.log (cmp) — in rehearsal mode too.
# The token is never printed. Every tool carries this run's label (AD-59m) or takes the label as an argument.
# Inputs: tmp/r127-item-files.txt (the five paths of the item).
# Rehearsal on a clone (no lock, no model measure, no automation check):
#   R=<clone> WS=<temp W> REHEARSAL=1 bash r127_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59m
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "38ab5ce" ] || { echo "HEAD MOVED"; exit 1; }
mapfile -t FILES < "$T/r127-item-files.txt" || exit 1
[ "${#FILES[@]}" = "5" ] || { echo "INPUT LIST TOO SHORT: ${#FILES[@]} files"; exit 1; }
for f in "${FILES[@]}"; do [ -f "${SRC:-$T/r127-clone}/$f" ] || { echo "NOT IN ${SRC:-$T/r127-clone}: $f"; exit 1; }; done
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken (run-begin is the main session's step), no model measure, no automation check"
else
  [ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING (run-begin must have been taken by the main session first)"; exit 1; }
  [ -s "$L/$LB-lock.txt" ] || { echo "MASKED LOCK COPY MISSING"; exit 1; }
  grep -q "^item=AD-59$" "$L/$LB-lock.txt" || { echo "MASKED LOCK COPY IS NOT ITEM AD-59"; exit 1; }
  [ ! -e "$L/$LB-model-before.txt" ] && "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected at 38ab5ce, NO append, NO migrate here
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
grep -q "8102935b98cf" "$L/$LB-fpcheck-head.out" || { echo "THE HEAD FINGERPRINT IS NOT THE RECORD OF RUN 125 (223, kept by 126) — STOP"; exit 1; }
ls "$L"/"$LB"-fp-append*.out > /dev/null 2>&1 && { echo "AN APPEND LOG ALREADY EXISTS — part A must not append"; exit 1; }
# ---- the red journey log of the fifth journey, copied byte for byte from the page agent's proof (cmp)
cp "$T/r127-journey-red.log" "$L/$LB-journey-red.log"
cmp "$T/r127-journey-red.log" "$L/$LB-journey-red.log" || { echo "THE RED LOG COPY DIFFERS — STOP"; exit 1; }
echo "red journey log copied byte for byte ($(wc -c < "$L/$LB-journey-red.log") bytes)"
grep -q "1 failed in 11.50s" "$L/$LB-journey-red.log" || { echo "THE RED LOG DOES NOT SAY 1 failed in 11.50s — STOP"; exit 1; }
date '+A end %H:%M:%S'
