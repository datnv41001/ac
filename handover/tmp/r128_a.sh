#!/usr/bin/env bash
# Run 128, part A (under the lock; run-begin is taken by the MAIN SESSION before this script): the masked lock copy check,
# the model «before» measure and the automation check (real mode only), the runtime fingerprint CHECK at the head of the
# run (expect APPROVED at b17a914 — the records tree of run 127, fingerprint 8102935b98cf, record no. 223: NO append here,
# this run never appends), then the LAB VERSIONS (real mode only, metadata only): the first line of
# logs/AD-59n-lab-versions.log is «billing versions: [(1,), (2,), (3,), (4,), (5,)]».
# The token is never printed. Every tool carries this run's label (AD-59n).
# Rehearsal on a clone (no lock, no model measure, no automation check, no lab versions — the setup writes the placeholder):
#   R=<clone> WS=<temp W> REHEARSAL=1 bash r128_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59n
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "b17a914" ] || { echo "HEAD MOVED: $(git rev-parse --short HEAD)"; exit 1; }
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken (run-begin is the main session's step), no model measure, no automation check, no lab versions"
else
  [ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING (run-begin must have been taken by the main session first)"; exit 1; }
  [ -s "$L/$LB-lock.txt" ] || { echo "MASKED LOCK COPY MISSING"; exit 1; }
  grep -q "^item=AD-59$" "$L/$LB-lock.txt" || { echo "MASKED LOCK COPY IS NOT ITEM AD-59"; exit 1; }
  [ ! -e "$L/$LB-model-before.txt" ] && "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
  if [ ! -e "$L/$LB-lab-versions.log" ]; then
    ( set -a; . "$W/lab/auto.env"; set +a; "$PY" -X utf8 "$T/r116_labversions.py" -- ) > "$L/$LB-lab-versions.log" 2>&1 || echo "lab versions exit $?"
    grep -q "^billing versions: \[(1,), (2,), (3,), (4,), (5,)\]$" "$L/$LB-lab-versions.log" || { echo "LAB VERSIONS FIRST LINE UNEXPECTED:"; grep -m1 "billing versions" "$L/$LB-lab-versions.log"; exit 1; }
    echo "lab versions first line ok (metadata only)"
  else
    echo "lab versions already there: $L/$LB-lab-versions.log"
  fi
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected at b17a914, NO append, NO migrate here
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
grep -q "8102935b98cf" "$L/$LB-fpcheck-head.out" || { echo "THE HEAD FINGERPRINT IS NOT THE RECORD OF RUN 125 (223, kept by 126 and 127) — STOP"; exit 1; }
ls "$L"/"$LB"-fp-append*.out > /dev/null 2>&1 && { echo "AN APPEND LOG ALREADY EXISTS — part A must not append"; exit 1; }
date '+A end %H:%M:%S'
