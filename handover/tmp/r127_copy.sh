#!/usr/bin/env bash
# Run 127, part DOC (under the lock, after part A and the sheet commit; run-begin is the main session's step): copy the FIVE item files of
# the run from the main session's working clone (tmp/r127-clone) byte for byte, check the change set is exactly those five, run the document
# check on the working tree, the runtime fingerprint check on the copied tree (APPROVED at the fingerprint of the head: app/static and
# tests/ are outside its scope — NO append), ruff, make the item commit (message built by r127_item_message.py from Git, the red log and
# the document check), run the document check again on the committed tree (identical from line 2 on), the runtime check on the committed
# tree, and write tmp/r127-item-commit.txt. No Python file changes in this run: the targeted Python tests of part three are not re-run
# (the model is the page run of part three, run 123); the journeys and the default suite run right after this step.
# Rehearsal on a clone with a temporary W: R=<clone> WS=<temp W> SRC=<working clone> REHEARSAL=1 bash r127_copy.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r127-clone}"
L="$WS/logs"; LB=AD-59m; PREV=38ab5ce
OUT="$T/r127-item-commit.txt"; MSG="$T/r127-commit-msg-item.txt"
[ "${REHEARSAL:-0}" = "1" ] && { OUT="$WS/tmp/r127-item-commit.txt"; MSG="$WS/tmp/r127-commit-msg-item.txt"; }
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; WPOS="$(cygpath -m "$W")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -s "$WS/tmp/r127-sheet-commit.txt" ] || { echo "SHEET COMMIT FILE MISSING: $WS/tmp/r127-sheet-commit.txt"; exit 1; }
SHEET="$(tr -d '[:space:]' < "$WS/tmp/r127-sheet-commit.txt")"
[ "$(git rev-parse --short HEAD)" = "$SHEET" ] || { echo "HEAD IS NOT THE SHEET COMMIT OF RUN 127: $(git rev-parse --short HEAD) vs $SHEET"; exit 1; }
[ "$(git rev-parse --short HEAD~1)" = "$PREV" ] || { echo "THE PARENT OF THE SHEET COMMIT IS NOT THE RECORDS OF RUN 126 ($PREV)"; exit 1; }
case "$(git log -1 --format=%s)" in "AD-59 run 127 sheet:"*) ;; *) echo "HEAD IS NOT THE SHEET COMMIT OF RUN 127 (subject)"; exit 1;; esac
mapfile -t FILES < "$T/r127-item-files.txt" || exit 1
[ "${#FILES[@]}" = "5" ] || { echo "THE ITEM LIST MUST NAME FIVE FILES"; exit 1; }
[ -s "$L/$LB-fpcheck-head.out" ] && grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "PART A DID NOT LEAVE AN APPROVED CHECK AT THE HEAD"; exit 1; }
[ ! -e "$L/$LB-doccheck-working.out" ] || { echo "PART DOC ALREADY RAN (a working-tree check log exists)"; exit 1; }
date '+DOC start %H:%M:%S'
for f in "${FILES[@]}"; do
  [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }
  cp "$SRC/$f" "$R/$f"
  cmp -s "$SRC/$f" "$R/$f" || { echo "COPY DIFFERS: $f"; exit 1; }
done
git status --short | cut -c1-80
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "CHANGE SET UNEXPECTED"; diff <(echo "$CH") <(echo "$EXPECTED"); exit 1; }
# ---- the document check on the working tree
"$PY" -X utf8 "$T/r127m_doccheck.py" "$RM" "$WPOS" "$L/$LB-doccheck-working.out" > /dev/null 2>&1; DC=$?
echo "document check (working tree) exit $DC"; grep -E '^(NAMES|RESULT)' "$L/$LB-doccheck-working.out" | cut -c1-160
[ "$DC" -eq 0 ] || { echo "DOCUMENT CHECK RED ON THE WORKING TREE — STOP (nothing is committed; restore with: git checkout -- <the five files>)"; grep -E '^(MISSING|FAIL)' "$L/$LB-doccheck-working.out" | head -12 | cut -c1-220; exit 1; }
# ---- the runtime fingerprint on the copied tree: APPROVED at the fingerprint of the head (app/static and tests/ are outside its scope)
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check.out" 2>&1 || echo "copied-tree check exit $?"
grep "RESULT" "$L/$LB-fp-check.out" | cut -c1-120
grep -q "RESULT: APPROVED" "$L/$LB-fp-check.out" || { echo "COPIED TREE NOT APPROVED"; tail -3 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
FPH="$(sed -n 's/^fingerprint                : //p' "$L/$LB-fpcheck-head.out" | head -1 | tr -d '\r')"
FPC="$(sed -n 's/^fingerprint                : //p' "$L/$LB-fp-check.out" | head -1 | tr -d '\r')"
[ -n "$FPH" ] && [ "$FPH" = "$FPC" ] || { echo "THE COPIED TREE CARRIES ANOTHER FINGERPRINT THAN THE HEAD"; exit 1; }
# ---- ruff on the whole repository
"$PY" -X utf8 -m ruff check app tests migrations scripts > "$L/$LB-ruff.log" 2>&1; RF=$?
tail -2 "$L/$LB-ruff.log" | cut -c1-160
[ "$RF" -eq 0 ] && grep -q "All checks passed!" "$L/$LB-ruff.log" || { echo "RUFF NOT CLEAN"; exit 1; }
# ---- the item commit
"$PY" -X utf8 "$T/r127_item_message.py" "$RM" "$WPOS" "$L/$LB-doccheck-working.out" "$T/r127-journey-red.log" "$MSG" || { echo "ITEM MESSAGE FAILED"; exit 1; }
[ -s "$MSG" ] || { echo "ITEM MESSAGE MISSING"; exit 1; }
git add -A -- "${FILES[@]}"
git diff --cached --stat | tail -6 | cut -c1-100
git commit -q -F "$MSG" || { echo "ITEM COMMIT FAILED"; exit 1; }
git log -3 --format='%h %ci %s' | cut -c1-150
case "$(git log -1 --format=%s)" in "AD-59 page of the decision note:"*) ;; *) echo "THE ITEM COMMIT HAS ANOTHER SUBJECT"; exit 1;; esac
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE ITEM COMMIT"; git status --short; exit 1; }
[ "$(git show --name-only --format= HEAD | sort | tr '\n' ' ')" = "$(printf '%s\n' "${FILES[@]}" | sort | tr '\n' ' ')" ] || { echo "THE ITEM COMMIT DOES NOT HOLD EXACTLY THE FIVE FILES"; exit 1; }
# ---- the document check again on the committed tree: identical from line 2 on
"$PY" -X utf8 "$T/r127m_doccheck.py" "$RM" "$WPOS" "$L/$LB-doccheck-committed.out" > /dev/null 2>&1; DC2=$?
echo "document check (committed tree) exit $DC2"
[ "$DC2" -eq 0 ] || { echo "DOCUMENT CHECK RED ON THE COMMITTED TREE"; grep -E '^(MISSING|FAIL)' "$L/$LB-doccheck-committed.out" | head -12 | cut -c1-220; exit 1; }
diff <(tail -n +2 "$L/$LB-doccheck-working.out") <(tail -n +2 "$L/$LB-doccheck-committed.out") > /dev/null || { echo "THE TWO DOCUMENT CHECKS DIFFER FROM LINE 2 ON"; exit 1; }
echo "the two document checks are identical from line 2 on"
# ---- the runtime fingerprint on the committed tree
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check-committed.out" 2>&1 || echo "committed check exit $?"
grep "RESULT" "$L/$LB-fp-check-committed.out" | cut -c1-120
grep -q "RESULT: APPROVED" "$L/$LB-fp-check-committed.out" || { echo "COMMITTED TREE NOT APPROVED"; tail -3 "$L/$LB-fp-check-committed.out" | cut -c1-200; exit 1; }
FPK="$(sed -n 's/^fingerprint                : //p' "$L/$LB-fp-check-committed.out" | head -1 | tr -d '\r')"
[ -n "$FPK" ] && [ "$FPK" = "$FPH" ] || { echo "THE COMMITTED TREE CARRIES ANOTHER FINGERPRINT THAN THE HEAD"; exit 1; }
ls "$L"/"$LB"-fp-append*.out > /dev/null 2>&1 && { echo "AN APPEND LOG EXISTS — this run must NOT append"; exit 1; }
git rev-parse --short HEAD > "$OUT"
echo "item commit $(cat "$OUT") recorded in $OUT"
date '+DOC end %H:%M:%S'
