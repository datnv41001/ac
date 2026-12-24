#!/usr/bin/env bash
# Run 132, part A (under the lock; run-begin is taken by the MAIN SESSION before this script): the masked lock copy check,
# the model «before» measure and the automation check (real mode only, the exact call of r125_a.sh), then the runtime
# fingerprint CHECK at the head of the run (expect APPROVED at 8102935b98cf, record no. 223 — the item file is not copied
# yet; NO append anywhere in this run: only a test file changes). NO review at the head of this run: review 8 no. 16 and the
# fourth ra 32 were written at the head of run 131; the next ones open at runs 139 and 163 (asserted by the closing).
# The token is never printed. Rehearsal on a clone (no lock, no model measure, no automation check; the fingerprint check
# runs REAL on the clone):
#   R=<clone> WS=<temp W> REHEARSAL=1 bash r132_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-61c; E="$WS/evidence/AD-61"
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "cef150e" ] || { echo "HEAD MOVED (the item commit is not made yet in part A)"; exit 1; }
mkdir -p "$E"
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken (run-begin is the main session's step), no model measure, no automation check (the placeholder logs of the rehearsal workspace stand)"
else
  [ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING (run-begin must have been taken by the main session first)"; exit 1; }
  [ -s "$L/$LB-lock.txt" ] || { echo "MASKED LOCK COPY MISSING"; exit 1; }
  [ ! -e "$L/$LB-model-before.txt" ] && "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected at 8102935b98cf no. 223, NO append, NO migrate here
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
grep -q "8102935b98cf" "$L/$LB-fpcheck-head.out" || { echo "THE HEAD FINGERPRINT IS NOT THE RECORD OF RUN 125 (223) — STOP"; exit 1; }
[ -e "$L/$LB-fp-append.out" ] && { echo "AN APPEND LOG ALREADY EXISTS — this run must not append (tests only)"; exit 1; }
[ -e "$L/$LB-lab-migrate.log" ] && { echo "A MIGRATE LOG EXISTS — this run must not migrate"; exit 1; }
date '+A end %H:%M:%S'
