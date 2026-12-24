#!/usr/bin/env bash
# Run 133 (main session): a FUNCTIONAL test of the pre-lock checks of tmp/r133m_lock.sh (R133_CHECK_ONLY=1: it stops before
# run-begin) and of tmp/r133m_marker.sh in a SANDBOX under tmp — a fake W (main = a shared clone at a8eaa79, a fake lab/auto.env,
# empty logs/, fake tools). Nothing of the real repository, the real lab or the real lock is touched; the only thing read from
# outside the sandbox is `docker ps` (read-only) and the shared object store of the clone.
# Run 133 has no document clone, so the five cases of run 132 about the three documents are replaced by cases about the head,
# the tree, the branch, the floor and a document line in the marker.
# The real tools replace the fakes in a second run of this test (R133_REAL=1 copies the real tool files).
# Model: tmp/r132m_locktest.sh (run 132). Usage: bash tmp/r133m_locktest.sh <sandbox number 1..9>
set -uo pipefail
REAL=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
N="${1:-1}"; S="$REAL/tmp/r133m-locktest-$N"; SB="$(cygpath -m "$S")"
[ -e "$S" ] && { echo "SANDBOX EXISTS: $S"; exit 1; }
mkdir -p "$S/lab" "$S/logs" "$S/tmp"
: > "$S/lab/auto.env"
git clone -q --shared "$REAL/main" "$S/main" && git -C "$S/main" reset -q --hard a8eaa79
TOOLS="${R133_TEST_TOOLS:-r133_a.sh r133_c.sh}"
for f in $TOOLS; do mkdir -p "$(dirname "$S/tmp/$f")"; cp "$REAL/tmp/$f" "$S/tmp/$f" 2> /dev/null || echo "# fake $f" > "$S/tmp/$f"; done
if [ "${R133_REAL:-0}" = "1" ]; then
  for f in $TOOLS; do mkdir -p "$(dirname "$S/tmp/$f")"; [ -s "$REAL/tmp/$f" ] && cp "$REAL/tmp/$f" "$S/tmp/$f" || { echo "REAL TOOL MISSING: $f"; exit 1; }; done  # a tool may stand in a sub-directory (r133-clone/tests/…)
  echo "REAL tools copied into the sandbox"
fi
[ "$(git -C "$S/main" rev-parse --short HEAD)" = "a8eaa79" ] || { echo "THE SANDBOX CLONE IS NOT AT a8eaa79"; exit 1; }
[ -e "$S/tmp/r133_zz.sh" ] || echo "# fake r133_zz.sh (in the marker only)" > "$S/tmp/r133_zz.sh"
MTOOLS="$TOOLS r133_zz.sh"  # the marker is written over one tool MORE than the lock script will be given
FAIL=0; CASE=0
check() {  # $1 = PASS | REFUSE, $2 = the phrase of the wanted line, the rest = the command (its output goes to <sandbox>/last.out)
  local want="$1" phrase="$2"; shift 2
  "$@" > "$S/last.out" 2>&1; local rc=$?
  local line; line="$(grep -m1 -F -- "$phrase" "$S/last.out" | cut -c1-170)"
  CASE=$((CASE + 1))
  if [ "$want" = PASS ] && [ "$rc" -eq 0 ] && [ -n "$line" ]; then echo "OK    case $CASE (passed, exit 0): $line"
  elif [ "$want" = REFUSE ] && [ "$rc" -ne 0 ] && [ -n "$line" ]; then echo "OK    case $CASE (refused, exit $rc): $line"
  else echo "NOT OK case $CASE (wanted $want «$phrase», exit $rc): ${line:-$(head -n 2 "$S/last.out" | cut -c1-170 | tr '\n' '|')}"; FAIL=$((FAIL + 1)); fi
}
L="$REAL/tmp/r133m_lock.sh"
echo "=== 1. marker (must be written with one line per tool)"
R133_W="$SB" R133_TOOLS="$MTOOLS" bash "$REAL/tmp/r133m_marker.sh" > "$S/step1.out" 2>&1; echo "exit $? | $(head -n 1 "$S/step1.out" | cut -c1-150) | marker lines: $(wc -l < "$S/tmp/r133m-tools-read.txt" | tr -d ' ') (tools: $(echo $MTOOLS | wc -w | tr -d ' '))"
[ "$(wc -l < "$S/tmp/r133m-tools-read.txt" | tr -d ' ')" = "$(echo $MTOOLS | wc -w | tr -d ' ')" ] || { echo "NOT OK marker line count"; FAIL=$((FAIL + 1)); }
echo "=== 2. marker again (must refuse)"
R133_W="$SB" R133_TOOLS="$MTOOLS" bash "$REAL/tmp/r133m_marker.sh" > "$S/step2.out" 2>&1; RC=$?; echo "exit $RC | $(head -n 1 "$S/step2.out" | cut -c1-120)"
[ "$RC" -ne 0 ] && grep -q "MARKER EXISTS" "$S/step2.out" && echo "OK    marker refuses to overwrite" || { echo "NOT OK marker did not refuse"; FAIL=$((FAIL + 1)); }
echo "=== 3. the check-only path with everything in place (must pass and stop before run-begin)"
check PASS "pre-lock checks ok" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
check PASS "CHECK ONLY: stopping before run-begin" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
[ -e "$S/logs/AD-61d-run-begin.out" ] && { echo "NOT OK a run-begin log was written in check-only mode"; FAIL=$((FAIL + 1)); }
mkdir -p "$S/keep" && cp "$S/tmp/r133_c.sh" "$S/keep/" && cp "$S/tmp/r133_zz.sh" "$S/keep/" && cp "$S/tmp/r133m-tools-read.txt" "$S/keep/"
echo "=== 4. a tool changed after the marker (must refuse)"; echo "# changed" >> "$S/tmp/r133_c.sh"
check REFUSE "A TOOL CHANGED AFTER THE MAIN SESSION READ IT: r133_c.sh" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
cp "$S/keep/r133_c.sh" "$S/tmp/r133_c.sh"
echo "=== 5. a tool on disk and in the list but not in the marker (must refuse)"; echo "# fake" > "$S/tmp/r133_yy.sh"
check REFUSE "NOT IN THE MARKER (never read in full): r133_yy.sh" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS r133_yy.sh" bash "$L"; rm -f "$S/tmp/r133_yy.sh"
echo "=== 6. a tool of the list missing on disk (must refuse)"
check REFUSE "TOOL OR INPUT MISSING: tmp/r133_qq.sh" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="r133_qq.sh $TOOLS" bash "$L"
echo "=== 7. a tool of the list empty on disk (must refuse)"; : > "$S/tmp/r133_c.sh"
check REFUSE "TOOL OR INPUT MISSING: tmp/r133_c.sh" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
cp "$S/keep/r133_c.sh" "$S/tmp/r133_c.sh"
echo "=== 8. a tool gone that the marker names and the list does not (must refuse)"; rm -f "$S/tmp/r133_zz.sh"
check REFUSE "THE MARKER NAMES A TOOL THAT IS GONE: r133_zz.sh" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
cp "$S/keep/r133_zz.sh" "$S/tmp/r133_zz.sh"
echo "=== 9. a document line in the marker (must refuse: run 133 has no document clone)"; echo "0000000000000000000000000000000000000000000000000000000000000000  docs/x.md" >> "$S/tmp/r133m-tools-read.txt"
check REFUSE "A DOCUMENT LINE STANDS IN THE MARKER OF THIS RUN (docs/x.md)" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
cp "$S/keep/r133m-tools-read.txt" "$S/tmp/r133m-tools-read.txt"
echo "=== 10. the marker missing (must refuse)"; mv "$S/tmp/r133m-tools-read.txt" "$S/keep/marker.bak"
check REFUSE "MARKER MISSING: tmp/r133m-tools-read.txt" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
mv "$S/keep/marker.bak" "$S/tmp/r133m-tools-read.txt"
echo "=== 11. a lock present (must refuse)"; echo "fake lock" > "$S/lab/RUN.lock"
check REFUSE "LOCK PRESENT" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"; rm -f "$S/lab/RUN.lock"
echo "=== 12. logs of the label already there (must refuse)"; : > "$S/logs/AD-61d-x.out"
check REFUSE "LOGS OF THIS LABEL ALREADY EXIST" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"; rm -f "$S/logs/AD-61d-x.out"
echo "=== 13. HEAD moved (must refuse)"; git -C "$S/main" reset -q --hard a8eaa79~1
check REFUSE "HEAD MOVED" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"; git -C "$S/main" reset -q --hard a8eaa79
echo "=== 14. the tree dirty (must refuse)"; echo "x" >> "$S/main/README.md"
check REFUSE "TREE DIRTY" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"; git -C "$S/main" checkout -q -- README.md
echo "=== 15. an untracked file (must refuse)"; echo "stray" > "$S/main/stray.txt"
check REFUSE "TREE DIRTY" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"; rm -f "$S/main/stray.txt"
echo "=== 16. detached HEAD (must refuse)"; git -C "$S/main" checkout -q --detach
check REFUSE "NOT ON MAIN" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"; git -C "$S/main" checkout -q main
echo "=== 17. the env file missing (must refuse)"; mv "$S/lab/auto.env" "$S/keep/auto.env"
check REFUSE "ENVFILE MISSING" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"; mv "$S/keep/auto.env" "$S/lab/auto.env"
echo "=== 18. the floor check with a copy of the lock script whose floor differs OUTSIDE docs/ (cef150e: the records commit of run 132, before the tests of part two — must refuse)"
sed 's/FLOOR=40b689d/FLOOR=cef150e/' "$L" > "$S/r133m_lock_floor.sh"; cmp -s "$L" "$S/r133m_lock_floor.sh" && { echo "NOT OK the sed changed nothing"; FAIL=$((FAIL + 1)); }
check REFUSE "THE CODE TREE IS NOT THE TREE OF THE FLOOR:" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$S/r133m_lock_floor.sh"
grep -a -c "tests/test_support_desk.py" "$S/last.out" | grep -q '^1$' && echo "OK    the refusing output names tests/test_support_desk.py" || { echo "NOT OK the file outside docs/ is not named"; FAIL=$((FAIL + 1)); }
echo "=== 19. the floor check with a copy whose floor differs in docs/ only (a8eaa79 itself: the records commit of run 132 on the floor tree — must pass)"
sed 's/FLOOR=40b689d/FLOOR=a8eaa79/' "$L" > "$S/r133m_lock_floordocs.sh"
check PASS "the code tree outside docs/ equals the tree of a8eaa79" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$S/r133m_lock_floordocs.sh"
echo "=== 20. R133_TOOLS not set (must refuse)"
check REFUSE "R133_TOOLS" env R133_W="$SB" R133_CHECK_ONLY=1 bash "$L"
echo "=== 21. check-only again with everything restored (must pass)"
check PASS "pre-lock checks ok" env R133_W="$SB" R133_CHECK_ONLY=1 R133_TOOLS="$TOOLS" bash "$L"
[ -e "$REAL/lab/RUN.lock" ] && { echo "!!! A REAL LOCK EXISTS"; FAIL=$((FAIL + 1)); } || echo "the real lab has no lock (untouched)"
echo "RESULT: $CASE checks, $FAIL not ok"
date '+lock-check test end %H:%M:%S'
[ "$FAIL" -eq 0 ]
