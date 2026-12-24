#!/usr/bin/env bash
# Run 123, part SHEET (under the lock, after part A checked the head): the amendment of fields 8 and 11 of the sheet of
# AD-59 from the page agent's texts (tmp/r123-page/field8-page.txt, field11-page.txt), then ONE commit of
# docs/AMC-AUTO-DEV-LEDGER.md before the page. The write log goes to logs/AD-59i-sheet-write.out and the short hash of the
# sheet commit to tmp/r123-sheet-commit.txt (rehearsal: <temp W>/tmp/r123-sheet-commit.txt).
# Rehearsal on a clone: R=<clone> WS=<temp W> REHEARSAL=1 bash r123_sheet.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59i
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal runs its own copy of the tool
date '+SHEET start %H:%M:%S'
"$PY" -X utf8 "$MT/r123_sheet.py" "$RM" "$WM" > "$L/$LB-sheet-write.out" 2> "$T/r123-sheet-err.txt"; SX=$?
tail -6 "$L/$LB-sheet-write.out" | cut -c1-260
[ "$SX" -eq 0 ] || { echo "SHEET FAILED ($SX)"; tail -6 "$T/r123-sheet-err.txt" | cut -c1-400; exit 1; }
grep -q "^written$" "$L/$LB-sheet-write.out" || { echo "SHEET DID NOT WRITE"; cut -c1-200 "$L/$LB-sheet-write.out"; exit 1; }
[ -s "$WS/tmp/r123-sheet-commit.txt" ] || { echo "SHEET COMMIT HASH MISSING"; exit 1; }
SHEET="$(tr -d '[:space:]' < "$WS/tmp/r123-sheet-commit.txt")"
git log -1 --format='%h %s' | cut -c1-160
[ "$(git rev-parse --short HEAD)" = "$SHEET" ] || { echo "SHEET COMMIT HASH MISMATCH"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE SHEET COMMIT"; git status --short; exit 1; }
date '+SHEET end %H:%M:%S'
