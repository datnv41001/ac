#!/usr/bin/env bash
# Run 115 rehearsal (before any lock): build the temporary W with a fictitious lock start, refresh the tools in it, then run the
# closing script in a dry run on the rehearsal clone with the temporary W. Nothing here touches the real repository or the real lock.
# usage: r115_rehearse.sh <dry-run number> [fictitious lock start HH:MM:SS]
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r115-clone"; RW="$T/r115-w"
WM="$(cygpath -m "$W")"; TM="$(cygpath -m "$T")"; CM="$(cygpath -m "$C")"; RWM="$(cygpath -m "$RW")"
N="${1:-1}"
if [ "$N" = "1" ] || [ ! -e "$RW/lab/RUN.lock" ]; then "$PY" -X utf8 "$T/r115_rehearse_setup.py" "$WM" "${2:-23:05:00}" || { echo "SETUP FAILED"; exit 1; }; fi
for name in r115.py r115_sheet.py r115_messages.py r115-verify.json r115-remarks.json; do [ -f "$T/$name" ] && cp "$T/$name" "$RW/tmp/$name"; done
"$PY" -X utf8 -m py_compile "$T/r115.py" "$T/r115_sheet.py" || { echo "COMPILE FAILED"; exit 1; }
"$PY" -X utf8 "$T/r115.py" "$CM" "$RWM" --dry > "$T/r115-rehearsal-dry-$N.txt" 2>&1
echo "dry $N exit $? | $(date '+%H:%M:%S')"
tail -6 "$T/r115-rehearsal-dry-$N.txt" | cut -c1-600
