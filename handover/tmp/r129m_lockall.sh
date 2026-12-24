#!/usr/bin/env bash
# Run 129 (main session): the WHOLE lock phase in one process, so that the lock is held as short as possible:
#   marker -> tmp/r129m_lock1.sh (pre-lock checks, run-begin, masked lock copy, part A, the item commit, the dry run) -> comparison
#   of the real preview with the own rehearsal preview (tmp/r129m-own-preview-green-2.txt, read in full before the lock) -> lock2
#   ONLY when the comparison prints SAME AFTER NORMALISATION (otherwise the script stops WITH THE LOCK HELD and says so) -> the
#   final checks. The log tmp/r129m-lockphase.log holds no token (the run-begin output is never read here).
# Usage: bash tmp/r129m_lockall.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; LOG="$T/r129m-lockphase.log"
[ -e "$LOG" ] && { echo "LOG EXISTS: $LOG (the lock phase ran before?)"; exit 2; }
[ -e "$W/lab/RUN.lock" ] && { echo "A LOCK IS PRESENT: nothing is done"; exit 1; }
exec > >(tee "$LOG") 2>&1
date '+LOCK PHASE start %H:%M:%S'
export R129_TOOLS="$(tr '\n' ' ' < "$T/r129m-tools-list.txt")"
bash "$T/r129m_marker.sh" || { echo "MARKER FAILED — nothing was taken"; exit 1; }
bash "$T/r129m_lock1.sh"; K1=$?
if [ "$K1" -ne 0 ]; then echo "LOCK1 STOPPED ($K1): read the lines above; when a lock line is printed the lock IS held — tmp/r129m_release.sh is the way out"; exit 1; fi
"$PY" -X utf8 "$T/r129m_prepcmp.py" "$T/r129m-own-preview-green-2.txt" "$T/r129_preview.txt" > "$T/r129m-prepcmp.out" 2>&1; PC=$?
head -n 4 "$T/r129m-prepcmp.out" | cut -c1-220
if [ "$PC" -ne 0 ] || ! grep -q "SAME AFTER NORMALISATION" "$T/r129m-prepcmp.out"; then
  echo "THE REAL PREVIEW DIFFERS FROM THE REHEARSAL PREVIEW — THE LOCK IS HELD: read tmp/r129m-prepcmp.out and the differing lines of tmp/r129_preview.txt, then decide: bash tmp/r129m_lock2.sh, or restore and bash tmp/r129m_release.sh AFTER_ITEM_COMMIT=1"
  exit 1
fi
bash "$T/r129m_lock2.sh"; K2=$?
if [ "$K2" -ne 0 ]; then echo "LOCK2 STOPPED ($K2): read tmp/r129m-lock2-c.out and the logs it names; the lock may still be held"; exit 1; fi
echo "lock: $([ -e "$W/lab/RUN.lock" ] && echo 'STILL PRESENT' || echo none) | HEAD $(git -C "$W/main" rev-parse --short HEAD) | backup $(tr -d '[:space:]' < "$W/backup/HEAD.txt" | cut -c1-7) | dirty lines $(git -C "$W/main" status --porcelain | wc -l | tr -d ' ')"
git -C "$W/main" log -3 --format='%h %ci %s' | cut -c1-150
date '+LOCK PHASE end %H:%M:%S'
