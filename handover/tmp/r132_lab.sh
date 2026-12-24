#!/usr/bin/env bash
# Run 132, part LAB (REAL mode ONLY; under the lock, after the item commit, on the CLEAN tree of the item commit): the
# lab arm of the two new tests (tmp/r132-item-tests.txt) with the lab environment sourced in a subshell exactly as r125 does
# (never printed), AMC_TEST_PG=1, PYTHONPATH=. from the repo. The output goes to logs/AD-61c-lab-N.log (NEVER overwritten:
# the next free number), first line «tree <item short hash> uncommitted=0 | AD-61 part two tests, targeted tests on the lab
# branch (env sourced, AMC_TEST_PG=1), started HH:MM:SS on YYYY-MM-DD», last line «pytest exit=N». Refuses when the tree is
# dirty, when HEAD is not the item commit of this run, or when a migrate log exists. NO up, NO migrate, NO version read:
# nothing of the database changes in this run. Refuses under REHEARSAL=1 (the placeholder lab log of the workspace stands).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-61c
[ "${REHEARSAL:-0}" != "1" ] || { echo "REHEARSAL: no lab arm — the placeholder lab log of the workspace stands"; exit 1; }
cd "$R" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
ITEMCOMMIT="$(tr -d '[:space:]' < "$T/r132-item-commit.txt")"
[ "$(git rev-parse --short HEAD)" = "$ITEMCOMMIT" ] || { echo "HEAD IS NOT THE ITEM COMMIT: $(git rev-parse --short HEAD) vs $ITEMCOMMIT"; exit 1; }
[ ! -e "$L/$LB-lab-migrate.log" ] || { echo "A MIGRATE LOG EXISTS — this run must NOT migrate"; exit 1; }
mapfile -t TESTS < "$T/r132-item-tests.txt" || exit 1
[ "${#TESTS[@]}" -eq 2 ] || { echo "THE TEST LIST MUST HOLD THE TWO NEW TESTS (${#TESTS[@]})"; exit 1; }
N=1; while [ -e "$L/$LB-lab-$N.log" ]; do N=$((N + 1)); done
T1="$(date '+%H:%M:%S')"; D1="$(date '+%Y-%m-%d')"
date '+LAB start %H:%M:%S'
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r132-lab-1-body.log" 2>&1
LX=$?
FIRST="tree $(git rev-parse --short HEAD) uncommitted=0 | AD-61 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $T1 on $D1"
{ echo "$FIRST"; cat "$T/r132-lab-1-body.log"; echo "pytest exit=$LX"; } > "$L/$LB-lab-$N.log"
echo "lab arm exit $LX (log $L/$LB-lab-$N.log)"
tail -4 "$L/$LB-lab-$N.log" | cut -c1-300
[ "$LX" -eq 0 ] || { echo "LAB ARM RED — STOP (no migrate in this run: a red lab arm is a red tree, not a migration problem)"; exit "$LX"; }
[ -e "$L/$LB-lab-migrate.log" ] && { echo "A MIGRATE LOG EXISTS AFTER THE LAB ARM — this run must NOT migrate"; exit 1; }
date '+LAB end %H:%M:%S'
