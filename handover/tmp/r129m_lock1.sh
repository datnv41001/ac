#!/usr/bin/env bash
# Run 129 (main session): the FIRST half of the lock phase in one script, so that the lock is held as short as possible:
#   tmp/r129m_lock.sh (pre-lock checks, run-begin, masked lock copy) -> tmp/r129_a.sh -> tmp/r129_doc.sh (the item commit of the
#   three documents) -> tmp/r129_c.sh (the dry run; it stops after the preview).
# Between this script and tmp/r129m_lock2.sh the main session compares the real preview with the rehearsal preview and reads it.
# A non-zero exit of a step stops the script and prints the state and what to do next (restore, then tmp/r129m_release.sh).
# Every line printed here comes from a file that holds no token (the run-begin output is never read here).
# Usage: R129_TOOLS="<tools read in full>" bash tmp/r129m_lock1.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
[ -n "${R129_TOOLS:-}" ] || { echo "R129_TOOLS is not set"; exit 2; }
cd "$W/main" || exit 1
date '+LOCK1 start %H:%M:%S'
bash "$T/r129m_lock.sh" > "$T/r129m-lock1-lock.out" 2>&1; K=$?
cut -c1-300 "$T/r129m-lock1-lock.out"
if [ "$K" -ne 0 ]; then
  if grep -q '^lock taken' "$T/r129m-lock1-lock.out"; then echo "LOCK STEP STOPPED ($K) AFTER run-begin: THE LOCK IS HELD — release it at once: bash tmp/r129m_release.sh"
  else echo "LOCK STEP STOPPED ($K) before run-begin: no lock was taken (exit 3 above = another run holds the lock)"; fi
  exit 1
fi
date '+LOCK1 part A %H:%M:%S'
bash "$T/r129_a.sh" > "$T/r129m-lock1-a.out" 2>&1; PA=$?
tail -n 6 "$T/r129m-lock1-a.out" | cut -c1-200
[ "$PA" -eq 0 ] || { echo "PART A STOPPED ($PA): nothing was written — HEAD $(git rev-parse --short HEAD); release: bash tmp/r129m_release.sh"; exit 1; }
date '+LOCK1 part DOC %H:%M:%S'
bash "$T/r129_doc.sh" > "$T/r129m-lock1-doc.out" 2>&1; PD=$?
tail -n 16 "$T/r129m-lock1-doc.out" | cut -c1-200
if [ "$PD" -ne 0 ]; then
  echo "PART DOC STOPPED ($PD): HEAD $(git rev-parse --short HEAD) | changes: $(git status --short | cut -c1-60 | tr '\n' ';')"
  if [ -z "$(git status --porcelain)" ]; then echo "the tree is clean; release: bash tmp/r129m_release.sh"
  else echo "restore the three documents of this run first (git checkout -- docs/BILLING-OPERATIONS.md docs/IMPLEMENTATION_STATUS.md docs/PR9-TRACEABILITY.md) if HEAD is 253e07b, then release"; fi
  exit 1
fi
date '+LOCK1 part C dry %H:%M:%S'
bash "$T/r129_c.sh" > "$T/r129m-lock1-cdry.out" 2>&1; PC=$?
tail -n 8 "$T/r129m-lock1-cdry.out" | cut -c1-300
[ "$PC" -eq 0 ] || { echo "PART C (DRY) STOPPED ($PC): HEAD $(git rev-parse --short HEAD) is the item commit; the records are NOT written; the tree is $(git status --porcelain | cut -c1-60 | tr '\n' ';')"; exit 1; }
date '+LOCK1 end %H:%M:%S'
