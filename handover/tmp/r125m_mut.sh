#!/usr/bin/env bash
# Run 125 (main session), BEFORE the lock: the mutation driver of part three (tmp/q125_mutate.py, in memory through
# probe_mutate.py) on a code clone, with the lab environment sourced in a subshell exactly as r121_mutate.sh does (never
# printed), AMC_TEST_PG=1, PYTHONPATH=. from the clone. The output goes to tmp/r125-w0/logs/AD-59k-mut-<label>.log
# (NEVER overwritten: a free number is appended when the name exists). Nothing is committed, the real repository is not
# touched. The per-attempt logs and traces go to tmp/r125-w0/logs/<label>-mut-<n>[-trace].txt.
# Usage: r125m_mut.sh <clone> <label> [driver arguments...]
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$1"; LABEL="$2"; shift 2
L="$T/r125-w0/logs"; mkdir -p "$L"
cd "$C" || exit 1
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -f "$T/q125_mutate.py" ] && [ -f "$T/probe_mutate.py" ] || { echo "DRIVER OR PROBE MISSING"; exit 1; }
OUT="$L/AD-59k-mut-$LABEL.log"; N=1; while [ -e "$OUT" ]; do N=$((N + 1)); OUT="$L/AD-59k-mut-$LABEL-$N.log"; done
FIRST="tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | mutations of part three on the lab (probe_mutate.py, in memory; clone rehearsal), driver arguments: $* | started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
date '+MUTATE(rehearsal) start %H:%M:%S'
( set -a; . "$W/lab/auto.env" 2>/dev/null; rc=$?; set +a; [ $rc -eq 0 ] || exit 9; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -X utf8 "$T/q125_mutate.py" "$(cygpath -m "$C")" "$(cygpath -m "$W")" "$@" ) > "$T/r125-mut-body.log" 2>&1
MX=$?
{ echo "$FIRST"; cat "$T/r125-mut-body.log"; echo "exit=$MX"; } > "$OUT"
echo "driver exit $MX (log $OUT)"
grep -E "^mutation |^control |^RESULT|^BROKEN|^tree before|^CHECK" "$OUT"
date '+MUTATE(rehearsal) end %H:%M:%S'
exit $MX
