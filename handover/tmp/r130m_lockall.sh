#!/usr/bin/env bash
# Run 130 (main session): the WHOLE lock phase in one process, so that the lock is held as short as possible:
#   marker -> tmp/r130m_lock1.sh (pre-lock checks, run-begin, masked lock copy, part A, the dry run) -> comparison of the real
#   preview with the own rehearsal preview (tmp/r130m-own-preview-green.txt, read in full before the lock) -> lock2 ONLY when
#   the comparison prints SAME AFTER NORMALISATION (otherwise the script stops WITH THE LOCK HELD and says so) -> the final
#   checks. The log tmp/r130m-lockphase.log holds no token (the run-begin output is never read here).
# Model: tmp/r129m_lockall.sh (run 129) without the item commit.
# Usage: bash tmp/r130m_lockall.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; LOG="$T/r130m-lockphase.log"
[ -e "$LOG" ] && { echo "LOG EXISTS: $LOG (the lock phase ran before?)"; exit 2; }
[ -e "$W/lab/RUN.lock" ] && { echo "A LOCK IS PRESENT: nothing is done"; exit 1; }
exec > >(tee "$LOG") 2>&1
date '+LOCK PHASE start %H:%M:%S'
export R130_TOOLS="$(tr '\n' ' ' < "$T/r130m-tools-list.txt")"
bash "$T/r130m_marker.sh" || { echo "MARKER FAILED — nothing was taken"; exit 1; }
bash "$T/r130m_lock1.sh"; K1=$?
if [ "$K1" -ne 0 ]; then echo "LOCK1 STOPPED ($K1): read the lines above; when a lock line is printed the lock IS held — tmp/r130m_release.sh is the way out"; exit 1; fi
"$PY" -X utf8 "$T/r130m_prepcmp.py" "$T/r130m-own-preview-green.txt" "$T/r130_preview.txt" > "$T/r130m-prepcmp.out" 2>&1; PC=$?
head -n 4 "$T/r130m-prepcmp.out" | cut -c1-220
if [ "$PC" -ne 0 ] || ! grep -q "SAME AFTER NORMALISATION" "$T/r130m-prepcmp.out"; then
  echo "THE REAL PREVIEW DIFFERS FROM THE REHEARSAL PREVIEW — THE LOCK IS HELD: read tmp/r130m-prepcmp.out and the differing lines of tmp/r130_preview.txt, then decide: bash tmp/r130m_lock2.sh, or (nothing was written or committed before lock2) bash tmp/r130m_release.sh"
  exit 1
fi
bash "$T/r130m_lock2.sh"; K2=$?
if [ "$K2" -ne 0 ]; then echo "LOCK2 STOPPED ($K2): read tmp/r130m-lock2-c.out and the logs it names; the lock may still be held"; exit 1; fi
echo "lock: $([ -e "$W/lab/RUN.lock" ] && echo 'STILL PRESENT' || echo none) | HEAD $(git -C "$W/main" rev-parse --short HEAD) | backup $(tr -d '[:space:]' < "$W/backup/HEAD.txt" | cut -c1-7) | dirty lines $(git -C "$W/main" status --porcelain | wc -l | tr -d ' ')"
git -C "$W/main" log -3 --format='%h %ci %s' | cut -c1-150
date '+LOCK PHASE end %H:%M:%S'
