#!/usr/bin/env bash
# Run 133 (main session), DURING the lock phase: a FOREGROUND wait on a long step that runs in the background (the lab arm,
# the mutations on scratch copies, the default suite). The step writes an exit file when it ends (argument 2; its content is
# the exit code of the step). Every 30 s one line: the time, the minutes since the lock, the test characters counted so far
# in the log (argument 3; with -q pytest prints one character per test: '.' pass, 'F' fail, 's' skip, 'x' xfail, 'E' error),
# the mutation lines counted so far (lines starting with «mutation »), and the last line of the log.
# Stops by itself after 8 min 30 s with exit 2 (call it again with the NEXT call number, argument 1: the calls stay distinct).
# Exit 0: the exit file is there (its content and the last 12 log lines are printed).
# Exit 1: the lock file is GONE (checked every 30 s; the run must stop here: nothing more is written, report it).
# Nothing is written except stdout. Usage: r133m_wait.sh <call number> <exit file> <log file>
set -uo pipefail
W="${R133_W:-/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01}"  # R133_W: a sandbox for the test
N="${1:-}"; EXITF="${2:-}"; LOG="${3:-}"
{ [ -n "$N" ] && [ -n "$EXITF" ] && [ -n "$LOG" ]; } || { echo "usage: r133m_wait.sh <call number> <exit file> <log file>"; exit 1; }
LOCKMIN() {  # minutes since the lock was taken (from the masked lock copy), «?» when it cannot be read
  local s; s="$(sed -n 's/^started=//p' "$W/logs/AD-61d-lock.txt" 2>/dev/null | head -n 1)"
  [ -n "$s" ] && echo "$(( ( $(date +%s) - $(date -d "$s" +%s) ) / 60 ))" || echo "?"
}
PROGRESS() {  # test chars: only on progress lines of pytest -q (a run of result characters, optionally followed by «[ 12%]»)
  local chars muts
  chars="$(grep -a -E '^[.FsxE]+( +\[ *[0-9]+%\])?$' "$LOG" 2>/dev/null | tr -cd '.FsxE' | wc -c | tr -d ' ')"; muts="$(grep -a -c '^mutation ' "$LOG" 2>/dev/null || true)"
  echo "test chars ${chars:-0} | mutation lines ${muts:-0} | last: $(tail -n 1 "$LOG" 2>/dev/null | cut -c1-150)"
}
T0=$(date +%s); I=0
while :; do
  [ -e "$W/lab/RUN.lock" ] || { echo "LOCK FILE GONE at $(date '+%H:%M:%S') (wait call $N) — the run must stop here; nothing more is written"; exit 1; }
  if [ -e "$EXITF" ]; then
    echo "step ended before $(date '+%H:%M:%S') (wait call $N): exit file content «$(tr -d '\r\n' < "$EXITF" | cut -c1-40)»"
    [ -f "$LOG" ] && { echo "--- last 12 lines of $(basename "$LOG")"; tail -n 12 "$LOG" | cut -c1-220; }
    exit 0
  fi
  if [ $(( $(date +%s) - T0 )) -ge 510 ]; then
    echo "still running at $(date '+%H:%M:%S') (wait call $N, 8 min 30 s over; lock held $(LOCKMIN) min): $(PROGRESS)"
    exit 2
  fi
  [ $((I % 2)) -eq 0 ] && echo "$(date '+%H:%M:%S') wait call $N (lock held $(LOCKMIN) min): $(PROGRESS)"
  I=$((I + 1)); sleep 15
done
