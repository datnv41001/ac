#!/usr/bin/env bash
# Run 130 (main session): the SECOND half of the lock phase in one script: tmp/r130_c.sh with WRITE=1 — the model «after» measure,
# the real write of the records, the dupe check, the shape check, the guard, the records commit, the backup (compared with HEAD),
# the release text and the release with the token of this run (never printed). It runs only after the main session compared the
# real preview with the rehearsal preview and read it.
# Usage: bash tmp/r130m_lock2.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
cd "$W/main" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "NO LOCK: part C (WRITE) needs the lock of this run"; exit 1; }
date '+LOCK2 start %H:%M:%S'
WRITE=1 bash "$T/r130_c.sh" > "$T/r130m-lock2-c.out" 2>&1; PC=$?
grep -v "token=" "$T/r130m-lock2-c.out" | tail -n 18 | cut -c1-220
if [ "$PC" -ne 0 ]; then
  echo "PART C (WRITE) STOPPED ($PC): HEAD $(git rev-parse --short HEAD) | changes: $(git status --porcelain | cut -c1-60 | tr '\n' ';') | lock: $([ -e "$W/lab/RUN.lock" ] && echo HELD || echo none)"
  echo "read tmp/r130m-lock2-c.out and the logs it names before doing anything; the lock is released only with the token of this run"
  exit 1
fi
echo "lock after the script: $([ -e "$W/lab/RUN.lock" ] && echo 'STILL PRESENT' || echo none) | HEAD $(git rev-parse --short HEAD) | backup $(tr -d '[:space:]' < "$W/backup/HEAD.txt" | cut -c1-7)"
date '+LOCK2 end %H:%M:%S'
