#!/usr/bin/env bash
# Run 123, part COPY (under the lock, after the sheet commit): copy the FOUR item files of the page of part three from the
# code clone (SRC overridable; the rehearsal copies the placeholders of <temp W>/tmp/r123-placehold), compare sha256 of
# every copied file with the source, check `git status --short` shows exactly those four files, then
# `auto_runtime_lock.py check` — expect APPROVED (static files and tests lie OUTSIDE the fingerprint scope; APPROVABLE
# means a fingerprint-scope file changed: STOP). NO append happens anywhere in run 123.
#   R=<clone> WS=<temp W> SRC=<folder with the item files> REHEARSAL=1 bash r123_copy.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r123-clone}"
L="$WS/logs"; LB=AD-59i
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
mapfile -t FILES < "$T/r123-item-files.txt" || exit 1
[ "${#FILES[@]}" -eq 4 ] || { echo "INPUT LIST WRONG"; exit 1; }
date '+COPY start %H:%M:%S'
# ---- the four item files of the page, copied from the code clone (or the placeholders of the rehearsal), sha256 compared
for f in "${FILES[@]}"; do
  [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }
  mkdir -p "$(dirname "$R/$f")"
  cp "$SRC/$f" "$R/$f"
  H1="$(sha256sum "$SRC/$f" | cut -d' ' -f1)"; H2="$(sha256sum "$R/$f" | cut -d' ' -f1)"
  [ "$H1" = "$H2" ] || { echo "SHA256 DIFFERS: $f"; exit 1; }
done
echo "sha256 of all 4 copied files equal to the clone's"
git status --short | cut -c1-120
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "CHANGE SET UNEXPECTED"; diff <(echo "$CH") <(echo "$EXPECTED"); exit 1; }
# ---- the fingerprint check on the copied tree: APPROVED (the page files are outside the scope), NO append
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check.out" 2>&1 || { echo "runtime lock check exit $?"; tail -3 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
grep "RESULT" "$L/$LB-fp-check.out"
grep -q "RESULT: APPROVED" "$L/$LB-fp-check.out" || { echo "NOT APPROVED ON THE COPIED TREE — STOP"; exit 1; }
grep -q "APPROVABLE" "$L/$LB-fp-check.out" && { echo "APPROVABLE — A FINGERPRINT-SCOPE FILE CHANGED: STOP"; tail -5 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
grep -q "REFUSED" "$L/$LB-fp-check.out" && { echo "REFUSED — STOP"; exit 1; }
ls "$L"/"$LB"-fp-append*.out >/dev/null 2>&1 && { echo "AN APPEND LOG ALREADY EXISTS — run 123 records NO fingerprint"; exit 1; }
FP12="$("$PY" -X utf8 "$T/r123_fp12.py" migrations/registry-runtime.lock.json)"
echo "không fingerprint mới — fingerprint runtime giữ \`$FP12\`"
date '+COPY end %H:%M:%S'
