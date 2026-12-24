#!/usr/bin/env bash
# Run 131 (main session), BEFORE the lock: the mutation driver of part one (tmp/q131_mutate.py) on the main session's own
# clone, with the lab environment sourced in a subshell exactly as the lock phase does (never printed), AMC_TEST_PG=1,
# PYTHONPATH=. from the clone. The driver copies the lab database into scratch copies amc_test_r131_* of the same server and
# drops them; the lab database itself is never written. The driver's output goes to tmp/r131m-mutate-<label>.log (never
# overwritten: a free number is appended). Nothing is committed; the real repository is not touched.
# Usage: r131m_mutate.sh <clone> <label>      (pass a NEW label for every run: the driver's per-attempt logs under
# tmp/r131-w0/logs are named by the label and a repeated label overwrites them)
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$1"; LABEL="$2"
[ -d "$C" ] && [ -n "$LABEL" ] || { echo "usage: r131m_mutate.sh <clone> <label>"; exit 1; }
[ -e "$W/lab/RUN.lock" ] && { echo "A LOCK IS PRESENT: this rehearsal runs before the lock only"; exit 1; }
cd "$C" || exit 1
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -f "$T/q131_mutate.py" ] || { echo "DRIVER MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "CLONE TREE DIRTY"; git status --short | head -n 5; exit 1; }
OUT="$T/r131m-mutate-$LABEL.log"; N=1; while [ -e "$OUT" ]; do N=$((N + 1)); OUT="$T/r131m-mutate-$LABEL-$N.log"; done
FIRST="tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | mutations of part one of AD-61 on scratch copies of the lab database (q131_mutate.py; main session pre-lock rehearsal), label $LABEL | started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
date '+MUTATE(pre-lock rehearsal) start %H:%M:%S'
( set -a; . "$W/lab/auto.env" 2>/dev/null; rc=$?; set +a; [ $rc -eq 0 ] || exit 9; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -X utf8 "$T/q131_mutate.py" "$(cygpath -m "$C")" "$(cygpath -m "$W")" "--label=$LABEL" ) > "$T/r131m-mut-body.log" 2>&1
MX=$?
{ echo "$FIRST"; cat "$T/r131m-mut-body.log"; echo "exit=$MX"; } > "$OUT"
echo "driver exit $MX (log $OUT)"
grep -E "^mutation |^control |^RESULT|^BROKEN|^scratch cop|^tree before" "$OUT" | cut -c1-200
echo "clone uncommitted lines after the driver: $(git status --porcelain | wc -l | tr -d ' ')"
date '+MUTATE(pre-lock rehearsal) end %H:%M:%S'
exit $MX
