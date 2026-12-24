#!/usr/bin/env bash
# Run 125, part MUTATE (REAL mode ONLY; under the lock, after the item commit, on the clean tree of the item commit): the
# mutation driver of the tests agent ($W/tmp/q125_mutate.py, 36 specs + 3 controls, part three of AD-59, in memory through
# probe_mutate.py) with the lab environment sourced in a subshell exactly as r121_mutate.sh does (never printed),
# AMC_TEST_PG=1, PYTHONPATH=. from the repo. The output goes to logs/AD-59k-mut-lab-N.log (NEVER overwritten: the next free
# number; the pre-lock rehearsals used the labels AD-59k-reh1 / AD-59k-reh25 / AD-59k-reh2, so nothing is overwritten),
# first line «tree <item short hash> uncommitted=0 | mutations of part three on the lab (probe_mutate.py, in memory),
# started HH:MM:SS on YYYY-MM-DD», last line «exit=N». The script stops unless the driver's RESULT line says every mutant
# killed and 3 of 3 controls stayed green, the exit is 0 and the tree line says the tree is unchanged before and after
# (and git status is clean). NO migrate in this run: the script refuses if a migrate log exists.
# Refuses under REHEARSAL=1 (the rehearsal stands on the placeholder log of the workspace).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59k
[ "${REHEARSAL:-0}" != "1" ] || { echo "REHEARSAL: no lab arm and no mutation driver — the placeholder mutation log of the workspace stands"; exit 1; }
cd "$R" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -f "$T/q125_mutate.py" ] || { echo "DRIVER MISSING: $T/q125_mutate.py (the tests agent's driver)"; exit 1; }
[ ! -e "$L/$LB-lab-migrate.log" ] || { echo "A MIGRATE LOG EXISTS — this run must NOT migrate"; exit 1; }
N=1; while [ -e "$L/$LB-mut-lab-$N.log" ]; do N=$((N + 1)); done
MFIRST="tree $(git rev-parse --short HEAD) uncommitted=0 | mutations of part three on the lab (probe_mutate.py, in memory), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
date '+MUTATE start %H:%M:%S'
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -X utf8 "$T/q125_mutate.py" "$(cygpath -m "$R")" "$(cygpath -m "$WS")" --control ) > "$T/r125-mut-lab-body.log" 2>&1
MX=$?
{ echo "$MFIRST"; cat "$T/r125-mut-lab-body.log"; echo "exit=$MX"; } > "$L/$LB-mut-lab-$N.log"
echo "mutate lab exit $MX (log $L/$LB-mut-lab-$N.log)"
grep -E "^mutation |^control |^tree before|^RESULT" "$L/$LB-mut-lab-$N.log" | cut -c1-200
[ "$MX" -eq 0 ] || { echo "MUTATION DRIVER EXIT NON-ZERO ($MX)"; exit "$MX"; }
RES="$(grep "^RESULT:" "$L/$LB-mut-lab-$N.log" | tail -1)"
echo "$RES" | grep -qE "^RESULT: ([0-9]+) of \1 mutations killed; controls that stayed green: 3 of 3$" || { echo "RESULT LINE NOT ALL-KILLED-3-OF-3: $RES"; exit 1; }
TR="$(grep "^tree before the mutations:" "$L/$LB-mut-lab-$N.log" | tail -1)"
echo "$TR" | grep -q "^tree before the mutations: \[\] | after: \[\]$" || { echo "THE TREE CHANGED DURING THE MUTATIONS: $TR"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE MUTATIONS"; git status --short; exit 1; }
date '+MUTATE end %H:%M:%S'
