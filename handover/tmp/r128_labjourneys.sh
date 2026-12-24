#!/usr/bin/env bash
# Run 128 (label AD-59n), ARM 2 under the lock, started by the MAIN SESSION right after arm 1 was started, in the background: it WAITS
# until arm 1 has written its exit file (poll of five seconds; gives up after two hours; refuses to start when logs/AD-59n-abort.txt
# exists), then runs every pytest-able browser journey file (all tests/browser_*.py minus the eight that need a live server:
# tmp/r128-journey-excluded.txt) in ONE sequential process with the lab environment sourced inside a subshell and AMC_TEST_PG=1 —
# the recipe of run 113 (tmp/r113_labjourneys.sh), with the flags of run 128: --tb=short -rfs --no-fold-skipped (-rs alone names no
# FAILED test; --no-fold-skipped gives one «SKIPPED <test id> - Skipped: <reason>» line per skipped test). The env file is never
# printed. No model URL is set, so a journey that needs the local model cannot call it.
# Log: logs/AD-59n-journeys-lab-1.log — first line «tree <hash> uncommitted=0 | browser journeys, lab branch (env sourced,
# AMC_TEST_PG=1), started HH:MM:SS on YYYY-MM-DD, after the PostgreSQL suite exit file: exit N», then «files:<N>», pytest's output,
# «pytest exit=N», «journeys end HH:MM:SS». The journeys write knowledge-browser-evidence/ into the repository root (not ignored):
# the folder is MOVED to logs/AD-59n-knowledge-browser-evidence-lab/ at the end and the tree must be clean again. Refuses to
# overwrite an existing log.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; R="$W/main"; LB=AD-59n
LOG="$L/$LB-journeys-lab-1.log"; EXCLUDED="$T/r128-journey-excluded.txt"; MOVED="$L/$LB-knowledge-browser-evidence-lab"
[ -e "$LOG" ] && { echo "LOG ALREADY THERE: $LOG"; exit 1; }
[ -s "$EXCLUDED" ] || { echo "EXCLUDED LIST MISSING"; exit 1; }
cd "$R" || exit 3
[ -e "$L/$LB-abort.txt" ] && { echo "ABORT FILE PRESENT before the wait: $(cat "$L/$LB-abort.txt")" > "$LOG"; exit 4; }
N=0
until [ -f "$L/$LB-pg-full-1.exit" ]; do sleep 5; N=$((N + 1)); [ "$N" -lt 1440 ] || { echo "gave up waiting for the PostgreSQL suite after 2 hours" > "$LOG"; exit 5; }; done
sleep 3
[ -e "$L/$LB-abort.txt" ] && { echo "ABORT FILE PRESENT when the PostgreSQL suite ended: $(cat "$L/$LB-abort.txt")" > "$LOG"; exit 4; }
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING when arm 2 starts" > "$LOG"; exit 4; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY" > "$LOG"; git status --short >> "$LOG"; exit 4; }
{
  echo "tree $(git rev-parse --short HEAD) uncommitted=0 | browser journeys, lab branch (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d'), after the PostgreSQL suite exit file: $(cat "$L/$LB-pg-full-1.exit")"
  FILES=""
  for f in tests/browser_*.py; do b="${f#tests/}"; grep -q -x "$b" "$EXCLUDED" || FILES="$FILES $f"; done
  echo "files:$(echo "$FILES" | wc -w)"
  set -a; . "$W/lab/auto.env"; set +a
  export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short -rfs --no-fold-skipped $FILES 2>&1
  CODE=$?
  echo "pytest exit=$CODE"
  echo "journeys end $(date '+%H:%M:%S')"
  # NO «exit» inside this brace group: it runs in the script's OWN shell (run 128: an «exit 0» standing here ended the script
  # before the evidence folder was moved; the main session moved the folder by hand under the lock, with the command below)
} > "$LOG" 2>&1
if [ -d "$R/knowledge-browser-evidence" ]; then
  [ -e "$MOVED" ] && { echo "MOVE TARGET EXISTS: $MOVED"; exit 6; }
  mv "$R/knowledge-browser-evidence" "$MOVED" && echo "knowledge-browser-evidence moved out of the repo root -> $MOVED ($(ls "$MOVED" | tr '\n' ' '))"
fi
echo "tree after arm 2: $(git status --porcelain | wc -l | tr -d ' ') uncommitted lines"
tail -n 5 "$LOG" | cut -c1-200
