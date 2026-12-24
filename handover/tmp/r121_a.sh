#!/usr/bin/env bash
# Run 121, part A (under the lock): take the lock with --item AD-59 (label AD-59g; run-begin output to its own file, never
# printed; exit 3 = another run holds the lock: stop), the masked lock copy via r116_lockcopy.py, the model «before» measure
# via r116_model.py and the automation check (real mode only), then the runtime fingerprint CHECK at the head of the run
# (expect APPROVED — this run records NO fingerprint: nothing under app/ or migrations/ changes; NO append, NO migrate).
# Then the item files of tmp/r121-item-files.txt are copied from the tests clone (SRC; the list may be EMPTY: then nothing
# is copied and the tree stays clean) and the targeted tests of tmp/r121-item-tests.txt run on SQLite (AMC_TEST_PG unset).
# The token is never printed. Every tool carries this run's label (AD-59g) or takes the label as an argument.
# Inputs: tmp/r121-item-files.txt (may be empty), tmp/r121-item-tests.txt (the four test files).
# Rehearsal on a clone (no lock, no model measure, no automation check; logs in the temporary workspace):
#   R=<clone> WS=<temp W> SRC=<folder holding the item files> REHEARSAL=1 bash r121_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r121-clone}"
L="$WS/logs"; LB=AD-59g
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "e10d011" ] || { echo "HEAD MOVED"; exit 1; }
IL="${IL:-$T/r121-item-files.txt}"; TL="${TL:-$T/r121-item-tests.txt}"  # the rehearsal overrides both to its workspace copies
FILES=()
if [ -s "$IL" ]; then mapfile -t FILES < "$IL"; fi
mapfile -t TESTS < "$TL"
[ "${#TESTS[@]}" -ge 1 ] || { echo "TEST LIST EMPTY"; exit 1; }
for f in "${FILES[@]}"; do [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }; done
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
# ---- the runtime fingerprint check of the head of the run: APPROVED expected, NO append, NO migrate
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
grep -q "APPROVABLE" "$L/$LB-fpcheck-head.out" && { echo "APPROVABLE AT THE HEAD — THE RUNTIME TREE MOVED — STOP"; exit 1; }
grep -q "REFUSED" "$L/$LB-fpcheck-head.out" && { echo "REFUSED AT THE HEAD — STOP"; exit 1; }
ls "$L"/"$LB"-fp-append*.out >/dev/null 2>&1 && { echo "AN APPEND LOG ALREADY EXISTS — this run records NO fingerprint"; exit 1; }
# ---- the item files of the item commit, copied from the tests clone (empty list: nothing is copied, the tree stays clean)
for f in "${FILES[@]}"; do
  mkdir -p "$(dirname "$R/$f")"
  cp "$SRC/$f" "$R/$f"
  cmp -s "$SRC/$f" "$R/$f" || { echo "COPY DIFFERS: $f"; exit 1; }
done
git status --short | cut -c1-120
[ "$(git status --porcelain | wc -l | tr -d ' ')" = "${#FILES[@]}" ] || { echo "CHANGE SET UNEXPECTED"; git status --short; exit 1; }
# ---- the targeted tests on SQLite (AMC_TEST_PG unset; the item files lie uncommitted in the tree, or the tree is clean)
UN="$(git status --porcelain | wc -l | tr -d ' ')"
PLUS=""; [ "$UN" -gt 0 ] && PLUS="+tests"
FIRST="tree $(git rev-parse --short HEAD)$PLUS uncommitted=$UN | AD-59 part two tests, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r121-sqlite-1-body.log" 2>&1; PX=$?
{ echo "$FIRST"; cat "$T/r121-sqlite-1-body.log"; echo "pytest exit=$PX"; } > "$L/$LB-sqlite-1.log"
echo "sqlite targeted exit $PX"
tail -4 "$L/$LB-sqlite-1.log" | cut -c1-300
date '+A end %H:%M:%S'
[ "$PX" -eq 0 ]
