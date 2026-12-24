#!/usr/bin/env bash
# Run 115 rehearsal of part B (before any lock): reset the rehearsal clone, run the final dry run with the temporary W, write the
# reading file after it, then run part B in rehearsal mode on the clone (no backup, no release). Nothing touches the real repository.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r115-clone"; RW="$T/r115-w"
TM="$(cygpath -m "$T")"; CM="$(cygpath -m "$C")"; RWM="$(cygpath -m "$RW")"
for name in r115.py r115_sheet.py r115_messages.py r115-verify.json r115-remarks.json; do cp "$T/$name" "$RW/tmp/$name"; done
git -C "$C" reset -q --hard 33e1031 && git -C "$C" clean -fdq
echo "clone: $(git -C "$C" rev-parse --short HEAD) dirty $(git -C "$C" status --porcelain | wc -l) | $(date '+%H:%M:%S')"
"$PY" -X utf8 "$T/r115.py" "$CM" "$RWM" --dry > "$RW/tmp/r115-dry-final.out" 2>&1; echo "exit $?" >> "$RW/tmp/r115-dry-final.out"
tail -2 "$RW/tmp/r115-dry-final.out" | cut -c1-200
"$PY" -X utf8 "$T/r106_readdelta.py" "$CM" "$RWM/tmp/r115_preview.txt" "$TM/r115-rehearsal-final-delta.txt" > /dev/null 2>&1
cp "$T/r115-rehearsal-final-delta.txt" "$RW/tmp/r115-read-w.txt"
R="$C" WS="$RW" REHEARSAL=1 bash "$T/r115_b.sh"
echo "B rehearsal exit $? | $(date '+%H:%M:%S')"
