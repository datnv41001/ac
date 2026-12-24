#!/usr/bin/env bash
# Run 131, part A (under the lock; run-begin is taken by the MAIN SESSION before this script): the masked lock copy check,
# the model «before» measure and the automation check (real mode only, the exact call of r125_a.sh), then the runtime
# fingerprint CHECK at the head of the run (expect APPROVED at 8102935b98cf, record no. 223 — the item files are not
# copied yet; NO append anywhere in this run: the three files are tests only), then the three review scripts of the
# facts agent: r131_review_facts.py -> evidence/AD-61/review16-facts.json, r131_ra32_facts.py -> ra32-4-facts.json,
# r131_verify.py -> review16-verify.log (exit 1 on a mismatch; this script appends the final «exit=0» line).
# The token is never printed. Rehearsal on a clone (no lock, no model measure, no automation check, no facts scripts —
# the placeholder facts of the rehearsal workspace stand; the fingerprint check runs REAL on the clone):
#   R=<clone> WS=<temp W> REHEARSAL=1 bash r131_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-61b; E="$WS/evidence/AD-61"
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "88b5a33" ] || { echo "HEAD MOVED (the item commit is not made yet in part A)"; exit 1; }
mkdir -p "$E"
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken (run-begin is the main session's step), no model measure, no automation check, no facts scripts (the placeholder facts stand)"
else
  [ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING (run-begin must have been taken by the main session first)"; exit 1; }
  [ -s "$L/$LB-lock.txt" ] || { echo "MASKED LOCK COPY MISSING"; exit 1; }
  [ ! -e "$L/$LB-model-before.txt" ] && "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
  # ---- the three review scripts of the facts agent, under the lock, into evidence/AD-61/
  [ -f "$T/r131_review_facts.py" ] || { echo "REVIEW FACTS SCRIPT MISSING (the facts agent's r131_review_facts.py)"; exit 1; }
  [ -f "$T/r131_ra32_facts.py" ] || { echo "RA32 FACTS SCRIPT MISSING (the facts agent's r131_ra32_facts.py)"; exit 1; }
  [ -f "$T/r131_verify.py" ] || { echo "VERIFY SCRIPT MISSING (the facts agent's r131_verify.py)"; exit 1; }
  "$PY" -X utf8 "$T/r131_review_facts.py" "$RM" "$WM" "$WM/evidence/AD-61/review16-facts.json" > "$L/$LB-review-facts.out" 2>&1 || { echo "REVIEW FACTS FAILED"; tail -6 "$L/$LB-review-facts.out" | cut -c1-300; exit 1; }
  "$PY" -X utf8 "$T/r131_ra32_facts.py" "$RM" "$WM" "$WM/evidence/AD-61/ra32-4-facts.json" > "$L/$LB-ra32-facts.out" 2>&1 || { echo "RA32 FACTS FAILED"; tail -6 "$L/$LB-ra32-facts.out" | cut -c1-300; exit 1; }
  "$PY" -X utf8 "$T/r131_verify.py" "$RM" "$WM" "$WM/evidence/AD-61/review16-facts.json" "$WM/evidence/AD-61/ra32-4-facts.json" > "$E/review16-verify.log" 2>&1
  VX=$?
  echo "exit=$VX" >> "$E/review16-verify.log"
  [ "$VX" -eq 0 ] || { echo "VERIFY FAILED ($VX) — the review numbers do not re-check"; tail -6 "$E/review16-verify.log" | cut -c1-300; exit 1; }
  tail -3 "$E/review16-verify.log" | cut -c1-200
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected at 8102935b98cf no. 223, NO append, NO migrate here
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
grep -q "8102935b98cf" "$L/$LB-fpcheck-head.out" || { echo "THE HEAD FINGERPRINT IS NOT THE RECORD OF RUN 125 (223) — STOP"; exit 1; }
[ -e "$L/$LB-fp-append.out" ] && { echo "AN APPEND LOG ALREADY EXISTS — this run must not append (tests only)"; exit 1; }
[ -e "$L/$LB-lab-migrate.log" ] && { echo "A MIGRATE LOG EXISTS — this run must not migrate"; exit 1; }
date '+A end %H:%M:%S'
