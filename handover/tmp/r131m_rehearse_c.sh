#!/usr/bin/env bash
# Run 131 (main session): re-run ONLY part C on an EXISTING rehearsal clone + workspace (after a repair of a closing tool), so
# that the loop repair -> dry run stays short. Copies the current closing tools into the workspace (byte-identical), then
# runs r131_c.sh in rehearsal mode on the clone: the dry stage, or with WRITE=1 in the environment the write stage.
# Usage: r131m_rehearse_c.sh <clone dir> <workspace dir>      (the clone must hold the item commit; the workspace the seeded logs)
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$1"; WS="$2"
case "$C" in *"/tmp/r131m-rec-clone"*) ;; *) echo "REFUSED: the clone is not under tmp/r131m-rec-clone*"; exit 1;; esac
case "$WS" in *"/tmp/r131-rec-w"*) ;; *) echo "REFUSED: the workspace is not a rehearsal workspace"; exit 1;; esac
for n in r131.py r131_review_text.py r131_messages.py r131_matrix.py r131-texts.json; do cp "$T/$n" "$WS/tmp/$n" || exit 1; done
OUT="$WS/logs/c-$(date '+%H%M%S')-${WRITE:+write}${WRITE:-dry}.out"
R="$C" WS="$WS" REHEARSAL=1 ${WRITE:+WRITE=1} bash "$T/r131_c.sh" > "$OUT" 2>&1; RC=$?
echo "part C (${WRITE:-dry}) exit $RC -> $OUT"
grep -v "^$" "$OUT" | tail -${TAIL:-16} | cut -c1-${CUT:-420}
exit $RC
