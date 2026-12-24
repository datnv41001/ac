#!/usr/bin/env bash
# Run 120, part COPY (under the lock, after the sheet commit): copy the FOUR item files of the page from the code clone
# (SRC overridable; the rehearsal copies the placeholders of tmp/r120-placehold), check `git status --short` shows
# exactly those four files, then `auto_runtime_lock.py check` — expect APPROVED (static files and tests lie OUTSIDE the
# fingerprint scope; APPROVABLE means a fingerprint-scope file changed: STOP). NO append happens anywhere in this run.
# Then the four unit test files of part two on SQLite (AMC_TEST_PG unset) -> logs/AD-59f-sqlite-1.log, first line
# «tree <sheet short hash>+page uncommitted=4 | AD-59 part two page, targeted tests on SQLite, AMC_TEST_PG unset,
# started HH:MM:SS on YYYY-MM-DD», last line «pytest exit=0»; expect "20 passed, 21 skipped" (SQLITE_EXPECT overridable).
# In a rehearsal this step runs REAL (the check and the tests).
#   R=<clone> WS=<temp W> SRC=<folder with the item files> REHEARSAL=1 bash r120_copy.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r120-clone}"
L="$WS/logs"; LB=AD-59f
SQLITE_EXPECT="${SQLITE_EXPECT:-20 passed, 21 skipped}"
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
mapfile -t FILES < "$T/r120-item-files.txt" || exit 1
mapfile -t TESTS < "$T/r120-item-tests.txt" || exit 1
[ "${#FILES[@]}" -eq 4 ] && [ "${#TESTS[@]}" -eq 4 ] || { echo "INPUT LISTS WRONG"; exit 1; }
date '+COPY start %H:%M:%S'
# ---- the four item files of the page, copied from the code clone (or the placeholders of the rehearsal)
for f in "${FILES[@]}"; do
  [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }
  mkdir -p "$(dirname "$R/$f")"
  cp "$SRC/$f" "$R/$f"
  cmp -s "$SRC/$f" "$R/$f" || { echo "COPY DIFFERS: $f"; exit 1; }
done
git status --short | cut -c1-120
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "CHANGE SET UNEXPECTED"; diff <(echo "$CH") <(echo "$EXPECTED"); exit 1; }
# ---- the fingerprint check on the copied tree: APPROVED (the page files are outside the scope), NO append
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check.out" 2>&1 || { echo "runtime lock check exit $?"; tail -3 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
grep "RESULT" "$L/$LB-fp-check.out"
grep -q "RESULT: APPROVED" "$L/$LB-fp-check.out" || { echo "NOT APPROVED ON THE COPIED TREE — STOP"; exit 1; }
grep -q "APPROVABLE" "$L/$LB-fp-check.out" && { echo "APPROVABLE — A FINGERPRINT-SCOPE FILE CHANGED: STOP"; tail -5 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
grep -q "REFUSED" "$L/$LB-fp-check.out" && { echo "REFUSED — STOP"; exit 1; }
ls "$L"/"$LB"-fp-append*.out >/dev/null 2>&1 && { echo "AN APPEND LOG ALREADY EXISTS — this run records NO fingerprint"; exit 1; }
# ---- the targeted tests on SQLite (AMC_TEST_PG unset), on the tree sheet+page (4 files uncommitted)
FIRST="tree $(git rev-parse --short HEAD)+page uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part two page, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r120-sqlite-1-body.log" 2>&1; PX=$?
{ echo "$FIRST"; cat "$T/r120-sqlite-1-body.log"; echo "pytest exit=$PX"; } > "$L/$LB-sqlite-1.log"
echo "sqlite targeted exit $PX"
tail -3 "$L/$LB-sqlite-1.log" | cut -c1-300
[ "$PX" -eq 0 ] || { echo "SQLITE TARGETED TESTS RED"; exit 1; }
grep -q "$SQLITE_EXPECT" "$L/$LB-sqlite-1.log" || { echo "SQLITE NUMBERS UNEXPECTED (want: $SQLITE_EXPECT)"; exit 1; }
date '+COPY end %H:%M:%S'
