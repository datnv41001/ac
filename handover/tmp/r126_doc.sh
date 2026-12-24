#!/usr/bin/env bash
# Run 126, part DOC (under the lock, after part A; run-begin is the main session's step): copy the THREE document files of
# the item from the main session's document clone, check the change set is exactly those three, run the document check on
# the working tree, write the item commit message from Git and the documents (nothing typed by hand), make the item commit,
# run the document check again on the committed tree (identical from line 2 on), check the runtime fingerprint on the
# committed tree (APPROVED at the fingerprint of the head: docs/ is outside its scope, NO append), write tmp/r126-item-commit.txt.
# No test runs in this run (a documentation run: no code changes).
# Rehearsal on a clone with a temporary W: R=<clone> WS=<temp W> SRC=<document clone> REHEARSAL=1 bash r126_doc.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r126-clone}"
L="$WS/logs"; LB=AD-59l; OUT="$T/r126-item-commit.txt"; MSG="$T/r126-commit-msg-item.txt"
[ "${REHEARSAL:-0}" = "1" ] && { OUT="$WS/tmp/r126-item-commit-rehearsal.txt"; MSG="$WS/tmp/r126-commit-msg-item.txt"; }
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; WPOS="$(cygpath -m "$W")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "44506d8" ] || { echo "HEAD IS NOT THE RECORDS COMMIT OF RUN 125 (44506d8)"; git log -1 --format='%h %s' | cut -c1-100; exit 1; }
mapfile -t FILES < "$T/r126-item-files.txt" || exit 1
[ "${#FILES[@]}" = "3" ] || { echo "THE ITEM LIST MUST NAME THREE DOCUMENTS"; exit 1; }
[ -s "$L/$LB-fpcheck-head.out" ] && grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "PART A DID NOT LEAVE AN APPROVED CHECK AT THE HEAD"; exit 1; }
[ ! -e "$L/$LB-doccheck-working.out" ] || { echo "PART DOC ALREADY RAN (a working-tree check log exists)"; exit 1; }
date '+DOC start %H:%M:%S'
# ---- the three documents come from the main session's document clone, byte for byte
for f in "${FILES[@]}"; do
  [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }
  mkdir -p "$(dirname "$R/$f")"
  cp "$SRC/$f" "$R/$f"
  cmp -s "$SRC/$f" "$R/$f" || { echo "COPY DIFFERS: $f"; exit 1; }
done
git status --short | cut -c1-110
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "CHANGE SET UNEXPECTED"; diff <(echo "$CH") <(echo "$EXPECTED"); exit 1; }
# ---- the document check on the working tree (it reads the labels and logs of the REAL W; its output goes to this workspace)
"$PY" -X utf8 "$T/r126m_doccheck.py" "$RM" "$WPOS" "$L/$LB-doccheck-working.out" > /dev/null 2>&1; DC=$?
echo "document check (working tree) exit $DC"; grep -E '^(NAMES|RESULT)' "$L/$LB-doccheck-working.out" | cut -c1-160
[ "$DC" -eq 0 ] || { echo "DOCUMENT CHECK RED ON THE WORKING TREE — STOP (nothing is committed; restore with: git checkout -- docs/IMPLEMENTATION_STATUS.md docs/PR9-TRACEABILITY.md; rm docs/BILLING-OPERATIONS.md)"; grep -E '^(MISSING|FAIL)' "$L/$LB-doccheck-working.out" | head -12 | cut -c1-200; exit 1; }
# ---- the item commit (message built by r126_item_message.py from Git, the documents and the check)
"$PY" -X utf8 "$T/r126_item_message.py" "$RM" "$WPOS" "$L/$LB-doccheck-working.out" "$MSG" || { echo "ITEM MESSAGE FAILED"; exit 1; }
[ -s "$MSG" ] || { echo "ITEM MESSAGE MISSING"; exit 1; }
git add -A -- "${FILES[@]}"
git diff --cached --stat | tail -4 | cut -c1-120
git commit -q -F "$MSG" || { echo "ITEM COMMIT FAILED"; exit 1; }
git log -2 --format='%h %ci %s' | cut -c1-150
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE ITEM COMMIT"; git status --short; exit 1; }
# ---- the document check again on the committed tree: identical from line 2 on
"$PY" -X utf8 "$T/r126m_doccheck.py" "$RM" "$WPOS" "$L/$LB-doccheck-committed.out" > /dev/null 2>&1; DC2=$?
echo "document check (committed tree) exit $DC2"
[ "$DC2" -eq 0 ] || { echo "DOCUMENT CHECK RED ON THE COMMITTED TREE"; grep -E '^(MISSING|FAIL)' "$L/$LB-doccheck-committed.out" | head -12 | cut -c1-200; exit 1; }
diff <(tail -n +2 "$L/$LB-doccheck-working.out") <(tail -n +2 "$L/$LB-doccheck-committed.out") > /dev/null || { echo "THE TWO DOCUMENT CHECKS DIFFER FROM LINE 2 ON"; exit 1; }
echo "the two document checks are identical from line 2 on"
# ---- the runtime fingerprint on the committed tree: APPROVED at the fingerprint of the head (docs/ is outside its scope)
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-committed.out" 2>&1 || echo "committed check exit $?"
grep "RESULT" "$L/$LB-fpcheck-committed.out" | cut -c1-120
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-committed.out" || { echo "COMMITTED TREE NOT APPROVED"; tail -3 "$L/$LB-fpcheck-committed.out" | cut -c1-200; exit 1; }
FPH="$(sed -n 's/^fingerprint                : //p' "$L/$LB-fpcheck-head.out" | head -1 | tr -d '\r')"
FPC="$(sed -n 's/^fingerprint                : //p' "$L/$LB-fpcheck-committed.out" | head -1 | tr -d '\r')"
[ -n "$FPH" ] && [ "$FPH" = "$FPC" ] || { echo "THE COMMITTED TREE CARRIES ANOTHER FINGERPRINT THAN THE HEAD (docs/ must not change it)"; exit 1; }
[ -e "$L/$LB-fp-append.out" ] && { echo "AN APPEND LOG EXISTS — this run must NOT append"; exit 1; }
git rev-parse --short HEAD > "$OUT"
echo "item commit $(cat "$OUT") recorded in $OUT"
date '+DOC end %H:%M:%S'
