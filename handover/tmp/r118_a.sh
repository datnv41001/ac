#!/usr/bin/env bash
# Run 118, part A (under the lock): take the lock with --item AD-59, the masked lock copy, the model «before» measure and the
# automation check (real mode only), the runtime fingerprint CHECK (expect APPROVED: nothing under app/ or migrations/ changes
# in this run — NO append, NO migrate), the one test file copied from the code clone, and the targeted tests on SQLite.
# There is NO sheet commit in this run (field 11 already asks for these tests).
# The token is never printed. Every tool carries this run's label (AD-59d) or takes the label as an argument.
# Inputs: tmp/r118-item-files.txt (one repository path of the item per line), tmp/r118-item-tests.txt (the test files).
# Rehearsal on a clone (no lock, no model measure, no automation check; logs in the temporary workspace, item file from SRC):
#   R=<clone> WS=<temp W> SRC=<folder holding the item file> REHEARSAL=1 bash r118_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r118-clone}"
L="$WS/logs"; LB=AD-59d
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "3e48298" ] || { echo "HEAD MOVED"; exit 1; }
mapfile -t FILES < "$T/r118-item-files.txt"
mapfile -t TESTS < "$T/r118-item-tests.txt"
[ "${#FILES[@]}" -ge 1 ] && [ "${#TESTS[@]}" -ge 2 ] || { echo "INPUT LISTS TOO SHORT: ${#FILES[@]} files, ${#TESTS[@]} tests"; exit 1; }
for f in "${FILES[@]}"; do [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }; done
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken, no model measure, no automation check"
else
  [ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT"; exit 1; }
  [ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
  "$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-59 > "$L/$LB-run-begin.out" 2> "$L/$LB-run-begin.err"; RB=$?
  echo "run-begin exit $RB"
  [ "$RB" -eq 0 ] || { echo "run-begin failed; STALE lines: $(grep -c STALE "$L/$LB-run-begin.out")"; exit 1; }
  date '+lock taken %H:%M:%S'
  "$PY" -X utf8 "$T/r116_lockcopy.py" "$W/lab/RUN.lock" "$L/$LB-lock.txt" AD-59 || exit 1
  "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected, NO append, NO migrate
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED — STOP (no append, no migrate in this run)"; exit 1; }
# ---- the one test file of the item, copied from the clone
for f in "${FILES[@]}"; do
  mkdir -p "$(dirname "$R/$f")"
  cp "$SRC/$f" "$R/$f"
  cmp -s "$SRC/$f" "$R/$f" || { echo "COPY DIFFERS: $f"; exit 1; }
done
git status --short | cut -c1-120
[ "$(git status --porcelain | wc -l | tr -d ' ')" = "${#FILES[@]}" ] || { echo "CHANGE SET UNEXPECTED"; git status --short; exit 1; }
# ---- the targeted tests on SQLite
FIRST="tree $(git rev-parse --short HEAD)+tests uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part one, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r118-sqlite-1-body.log" 2>&1; PX=$?
{ echo "$FIRST"; cat "$T/r118-sqlite-1-body.log"; echo "pytest exit=$PX"; } > "$L/$LB-sqlite-1.log"
echo "sqlite targeted exit $PX"
tail -4 "$L/$LB-sqlite-1.log" | cut -c1-300
date '+A end %H:%M:%S'
[ "$PX" -eq 0 ]
