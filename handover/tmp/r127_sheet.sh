#!/usr/bin/env bash
# Run 127, part SHEET (under the lock, after part A and BEFORE the page is committed): the amendment of fields 8 and 11 of
# the sheet of AD-59 from tmp/r127-page/texts.json, then ONE commit of docs/AMC-AUTO-DEV-LEDGER.md before any code. The
# write log goes to logs/AD-59m-sheet-write.out and the short hash of the sheet commit to <WS>/tmp/r127-sheet-commit.txt.
# Rehearsal on a clone: R=<clone> WS=<temp W> REHEARSAL=1 bash r127_sheet.sh   (the tool and texts.json of the temporary workspace)
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59m
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal runs its own copy of the tool
[ -s "$WS/tmp/r127-page/texts.json" ] || { echo "SHEET TEXTS MISSING: $WS/tmp/r127-page/texts.json"; exit 1; }
date '+SHEET start %H:%M:%S'
mkdir -p "$WS/tmp/r127-page"
cmp -s "$T/r127-page/texts.json" "$WS/tmp/r127-page/texts.json" || cp "$T/r127-page/texts.json" "$WS/tmp/r127-page/texts.json"
"$PY" -X utf8 "$MT/r127_sheet.py" "$RM" "$WM" > "$L/$LB-sheet-write.out" 2> "$MT/r127-sheet-err.txt"; SX=$?
tail -6 "$L/$LB-sheet-write.out"
[ "$SX" -eq 0 ] || { echo "SHEET FAILED ($SX)"; tail -6 "$MT/r127-sheet-err.txt"; exit 1; }
grep -q "^written$" "$L/$LB-sheet-write.out" || { echo "SHEET DID NOT WRITE"; head -20 "$L/$LB-sheet-write.out"; exit 1; }
[ -s "$WS/tmp/r127-sheet-commit.txt" ] || { echo "SHEET COMMIT HASH MISSING"; exit 1; }
SHEET="$(tr -d '[:space:]' < "$WS/tmp/r127-sheet-commit.txt")"
git log -1 --format='%h %s'
[ "$(git rev-parse --short HEAD)" = "$SHEET" ] || { echo "SHEET COMMIT HASH MISMATCH"; exit 1; }
case "$(git log -1 --format=%s)" in "AD-59 run 127 sheet:"*) ;; *) echo "SHEET COMMIT SUBJECT WRONG"; exit 1;; esac
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE SHEET COMMIT"; git status --short; exit 1; }
date '+SHEET end %H:%M:%S'
