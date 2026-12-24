#!/usr/bin/env bash
# Run 114 rehearsal of part B (before any lock): reset the rehearsal clone to its item commit, run a dry run with the temporary W,
# write the reading file after it, then run part B in rehearsal mode on the clone (no backup, no release).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r114-clone"; RW="$T/r114-w"
TM="$(cygpath -m "$T")"; CM="$(cygpath -m "$C")"; RWM="$(cygpath -m "$RW")"
ITEM_COMMIT="${1:-c4200c1}"
for name in r114.py r114_prewrite.py r114_messages.py; do cp "$T/$name" "$RW/tmp/$name"; done
git -C "$C" reset -q --hard "$ITEM_COMMIT" && git -C "$C" clean -fdq
echo "clone: $(git -C "$C" rev-parse --short HEAD) dirty $(git -C "$C" status --porcelain | wc -l) | $(date '+%H:%M:%S')"
"$PY" -X utf8 "$T/r114.py" "$CM" "$RWM" --dry > "$RW/tmp/r114-dry-final.out" 2>&1; echo "exit $?" >> "$RW/tmp/r114-dry-final.out"
tail -2 "$RW/tmp/r114-dry-final.out"
"$PY" -X utf8 "$T/r106_readdelta.py" "$CM" "$RWM/tmp/r114_preview.txt" "$TM/r114-rehearsal2-delta.txt" | cut -c1-120
cp "$T/r114-rehearsal2-delta.txt" "$RW/tmp/r114-read-w.txt"
R="$C" WS="$RW" REHEARSAL=1 bash "$T/r114_b.sh"
echo "B rehearsal exit $? | $(date '+%H:%M:%S')"
