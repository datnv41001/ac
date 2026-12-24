#!/usr/bin/env bash
# Run 116, part A (under the lock): take the lock, the checks of the head of the run, the sheet amendment of AD-59 (committed
# before any code), the item files copied from the clone, then the targeted tests on SQLite. The token is never printed.
# Every tool carries this run's label (AD-59b) or takes its label as an argument (run 115 used two tools of run 114 by mistake).
# Inputs: tmp/r116-item-files.txt (one repository path of the item per line), tmp/r116-item-tests.txt (the test files).
# Rehearsal on a clone (no lock, no lab, logs in the temporary workspace, item files from SRC):
#   R=<clone> WS=<temp W> SRC=<folder holding the item files> REHEARSAL=1 bash r116_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r116-clone}"
L="$WS/logs"; LB=AD-59b
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "462654e" ] || { echo "HEAD MOVED"; exit 1; }
mapfile -t FILES < "$T/r116-item-files.txt"
mapfile -t TESTS < "$T/r116-item-tests.txt"
[ "${#FILES[@]}" -ge 5 ] && [ "${#TESTS[@]}" -ge 2 ] || { echo "INPUT LISTS TOO SHORT: ${#FILES[@]} files, ${#TESTS[@]} tests"; exit 1; }
for f in "${FILES[@]}"; do [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }; done
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken"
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
  "$PY" -X utf8 scripts/auto_runtime_lock.py check > "$T/r116-fpcheck.out" 2>&1 || echo "runtime lock check exit $?"
  grep "RESULT" "$T/r116-fpcheck.out" || tail -2 "$T/r116-fpcheck.out"
  docker ps --format '{{.Names}} {{.Status}}' | grep -i "amc-auto" | cut -c1-80
fi
# ---- the sheet amendment, committed before any code
"$PY" -X utf8 "$T/r116_sheet.py" "$RM" "$WM" > "$L/$LB-sheet-write.out" 2> "$T/r116-sheet-err.txt" || { echo "SHEET WRITE FAILED"; tail -5 "$T/r116-sheet-err.txt" | cut -c1-400; exit 1; }
tail -1 "$L/$LB-sheet-write.out"
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md > "$T/r116-docshape-sheet.out" || { echo "DOC SHAPE AFTER THE SHEET"; cut -c1-300 "$T/r116-docshape-sheet.out"; exit 1; }
[ "$(git status --short | tr -d ' ')" = "Mdocs/AMC-AUTO-DEV-LEDGER.md" ] || { git status --short; echo "SHEET CHANGE SET UNEXPECTED"; exit 1; }
[ "$(git diff --numstat)" = $'2\t2\tdocs/AMC-AUTO-DEV-LEDGER.md' ] || { git diff --numstat; echo "SHEET NUMSTAT UNEXPECTED"; exit 1; }
git add docs/AMC-AUTO-DEV-LEDGER.md
git commit -q -F "$T/r116-commit-msg-sheet.txt" || { echo "SHEET COMMIT FAILED"; exit 1; }
git log -1 --format='sheet commit %h %s' | cut -c1-160
# ---- the code of part one, copied from the clone
for f in "${FILES[@]}"; do
  mkdir -p "$(dirname "$R/$f")"
  cp "$SRC/$f" "$R/$f"
  cmp -s "$SRC/$f" "$R/$f" || { echo "COPY DIFFERS: $f"; exit 1; }
done
git status --short | cut -c1-120
# ---- the targeted tests on SQLite
FIRST="tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part one, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r116-sqlite-1-body.log" 2>&1; PX=$?
{ echo "$FIRST"; cat "$T/r116-sqlite-1-body.log"; echo "pytest exit=$PX"; } > "$L/$LB-sqlite-1.log"
echo "sqlite targeted exit $PX"
tail -4 "$L/$LB-sqlite-1.log" | cut -c1-300
date '+A end %H:%M:%S'
[ "$PX" -eq 0 ]
