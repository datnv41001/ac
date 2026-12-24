#!/usr/bin/env bash
# Run 130 (main session): the FIRST half of the lock phase in one script, so that the lock is held as short as possible:
#   tmp/r130m_lock.sh (pre-lock checks, run-begin, masked lock copy) -> tmp/r130_a.sh (the checks of the head of the run: the
#   runtime-lock check, the automation check, the model measure) -> tmp/r130_c.sh (the dry run; it stops after the preview).
# Between this script and tmp/r130m_lock2.sh the main session compares the real preview with the rehearsal preview and reads it.
# A non-zero exit of a step stops the script and prints the state and what to do next (restore, then tmp/r130m_release.sh).
# Every line printed here comes from a file that holds no token (the run-begin output is never read here).
# Model: tmp/r129m_lock1.sh (run 129) without its item-commit part: run 130 writes records only.
# Usage: R130_TOOLS="<tools read in full>" bash tmp/r130m_lock1.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
[ -n "${R130_TOOLS:-}" ] || { echo "R130_TOOLS is not set"; exit 2; }
cd "$W/main" || exit 1
date '+LOCK1 start %H:%M:%S'
bash "$T/r130m_lock.sh" > "$T/r130m-lock1-lock.out" 2>&1; K=$?
cut -c1-300 "$T/r130m-lock1-lock.out"
if [ "$K" -ne 0 ]; then
  if grep -q '^lock taken' "$T/r130m-lock1-lock.out"; then echo "LOCK STEP STOPPED ($K) AFTER run-begin: THE LOCK IS HELD — release it at once: bash tmp/r130m_release.sh"
  else echo "LOCK STEP STOPPED ($K) before run-begin: no lock was taken (exit 3 above = another run holds the lock)"; fi
  exit 1
fi
date '+LOCK1 part A %H:%M:%S'
bash "$T/r130_a.sh" > "$T/r130m-lock1-a.out" 2>&1; PA=$?
tail -n 6 "$T/r130m-lock1-a.out" | cut -c1-200
[ "$PA" -eq 0 ] || { echo "PART A STOPPED ($PA): nothing was written — HEAD $(git rev-parse --short HEAD); release: bash tmp/r130m_release.sh"; exit 1; }
date '+LOCK1 part C dry %H:%M:%S'
bash "$T/r130_c.sh" > "$T/r130m-lock1-cdry.out" 2>&1; PC=$?
tail -n 8 "$T/r130m-lock1-cdry.out" | cut -c1-300
[ "$PC" -eq 0 ] || { echo "PART C (DRY) STOPPED ($PC): HEAD $(git rev-parse --short HEAD) is still the commit of the lock; the records are NOT written; the tree is $(git status --porcelain | cut -c1-60 | tr '\n' ';')"; exit 1; }
date '+LOCK1 end %H:%M:%S'
