#!/usr/bin/env bash
# Run 128 (label AD-59n), ARM 1 under the lock, started by the MAIN SESSION right after part A, in the background: the FULL PostgreSQL
# suite on the lab = the default suite with AMC_TEST_PG=1 and the lab environment sourced inside a subshell (the env file is never
# printed; no value of it reaches the log by this script). Flags of run 128: --tb=short -rfs --no-fold-skipped. -rs alone REPLACES
# pytest's default report chars fE, so the short summary names no FAILED test (the journeys log of run 113, run with -rs, holds
# none; verified on the real pytest 9.2.0); -rfs lists every failed and every skipped test; --no-fold-skipped prints one
# «SKIPPED <test id> - Skipped: <reason>» line per skipped test (the folded form points at the place the skip was RAISED — a
# fixture line for two of the six known skips).
# Log: logs/AD-59n-pg-full-1.log — first line «tree <hash> uncommitted=0 | full PostgreSQL suite (AMC_TEST_PG=1, lab env sourced),
# --tb=short -rfs --no-fold-skipped, started HH:MM:SS on YYYY-MM-DD», then pytest's output, last line «pytest exit=N».
# Exit file: logs/AD-59n-pg-full-1.exit («exit N») written the moment pytest ends (arm 2 starts on it). Times:
# logs/AD-59n-pg-full-1.times («start <epoch> | end <epoch> | wall <seconds>»). The PID of the pytest process is written to
# logs/AD-59n-pg-full-1.pid so that the main session can STOP arm 1 by the abort rule of the state note (arm 1 not ended 95 minutes
# after the lock was taken: touch logs/AD-59n-abort.txt first — it keeps arm 2 from starting — then kill that PID; the exit file is
# still written). Refuses to overwrite an existing log.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="$W/main"; L="$W/logs"; LB=AD-59n; HEAD0=b17a914
LOG="$L/$LB-pg-full-1.log"; EXITF="$L/$LB-pg-full-1.exit"; TIMES="$L/$LB-pg-full-1.times"; PIDF="$L/$LB-pg-full-1.pid"
[ -e "$LOG" ] && { echo "LOG ALREADY THERE: $LOG"; exit 1; }
[ -e "$EXITF" ] && { echo "EXIT FILE ALREADY THERE"; exit 1; }
[ -e "$PIDF" ] && { echo "PID FILE ALREADY THERE"; exit 1; }
cd "$R" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING — arm 1 runs under the lock only"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "$HEAD0" ] || { echo "HEAD MOVED: $(git rev-parse --short HEAD)"; exit 1; }
CODE="$(git rev-parse --short HEAD)"
echo "tree $CODE uncommitted=0 | full PostgreSQL suite (AMC_TEST_PG=1, lab env sourced), --tb=short -rfs --no-fold-skipped, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')" > "$LOG"
S0=$(date +%s)
date '+ARM1 start %H:%M:%S'
(
  set -a; . "$W/lab/auto.env"; set +a
  export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short -rfs --no-fold-skipped >> "$LOG" 2>&1 &
  PYPID=$!
  echo "$PYPID" > "$PIDF"
  wait "$PYPID"
  echo "exit $?" > "$EXITF"
)
S1=$(date +%s)
echo "pytest exit=$(tr -d ' ' < "$EXITF" | sed 's/^exit//')" >> "$LOG"
echo "start $S0 | end $S1 | wall $((S1 - S0))" > "$TIMES"
date '+ARM1 end %H:%M:%S'
tail -n 4 "$LOG" | cut -c1-200
echo "tree after arm 1: $(git status --porcelain | wc -l | tr -d ' ') uncommitted lines"
