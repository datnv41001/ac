#!/usr/bin/env bash
# Run 114 rehearsal (before any lock): refresh the tools in the temporary W, then run the closing script in a dry run on the
# rehearsal clone with the temporary W. Nothing here touches the real repository or the real lock.
# usage: r114_rehearse.sh <dry-run number>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r114-clone"; RW="$T/r114-w"
TM="$(cygpath -m "$T")"; CM="$(cygpath -m "$C")"; RWM="$(cygpath -m "$RW")"
N="${1:-1}"
for name in r114.py r114_prewrite.py r114_messages.py; do cp "$T/$name" "$RW/tmp/$name"; done
"$PY" -X utf8 -m py_compile "$T/r114.py" "$T/r114_prewrite.py" "$T/r114_messages.py" || { echo "COMPILE FAILED"; exit 1; }
"$PY" -X utf8 "$T/r114.py" "$CM" "$RWM" --dry > "$T/r114-rehearsal-dry-$N.txt" 2>&1
echo "dry $N exit $? | $(date '+%H:%M:%S')"
tail -5 "$T/r114-rehearsal-dry-$N.txt" | cut -c1-700
