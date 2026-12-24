#!/usr/bin/env bash
# Run 133, part MUTATE (REAL mode ONLY; under the lock, AFTER the lab arm has ended and BEFORE the default suite — the order
# the sheet names): the mutation driver $W/tmp/q133_mutate.py (3 mutants + 2 controls, part three of AD-61: three mutants IN
# MEMORY by the pytest plugin $W/tmp/r133mut.py — the app answers an unhandled exception with its own text, with its traceback,
# with the SQL statement and its bound values; no scratch copy of the lab database is made), with --label=lock (its per-attempt
# logs under $W/tmp/r133-w0/logs are named r133-lock-… and a repeated label overwrites them), on the CLEAN tree of the item
# commit, the lab environment sourced in a subshell exactly as r125_mutate.sh does (never printed), AMC_TEST_PG=1, PYTHONPATH=.
# from the repo, cwd = the repo.
# The output goes to logs/AD-61d-mut-lab-N.log (NEVER overwritten: the next free number), first line «tree <item short
# hash> uncommitted=0 | mutations of part three of AD-61 (q133_mutate.py, in memory only), started HH:MM:SS on
# YYYY-MM-DD», last line «exit=N». The script stops unless the RESULT line says 3 of 3 mutants killed and 2 of 2 controls
# stayed green, the exit is 0, the tree line says the tree is unchanged, and git status is clean. The lab's test database gets
# the rows of the test only; the driver still counts the databases under amc_test_r133% at the end (the log must end with
# zero left). NO migrate in this run: the script refuses if a migrate log exists.
# Refuses under REHEARSAL=1 (the rehearsal stands on the placeholder mutation log of the workspace).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-61d
[ "${REHEARSAL:-0}" != "1" ] || { echo "REHEARSAL: no mutation driver — the placeholder mutation log of the workspace stands"; exit 1; }
cd "$R" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -f "$T/q133_mutate.py" ] || { echo "DRIVER MISSING: $T/q133_mutate.py"; exit 1; }
[ -f "$T/r133mut.py" ] || { echo "PLUGIN MISSING: $T/r133mut.py"; exit 1; }
ITEMCOMMIT="$(tr -d '[:space:]' < "$T/r133-item-commit.txt")"
[ "$(git rev-parse --short HEAD)" = "$ITEMCOMMIT" ] || { echo "HEAD IS NOT THE ITEM COMMIT: $(git rev-parse --short HEAD) vs $ITEMCOMMIT"; exit 1; }
[ ! -e "$L/$LB-lab-migrate.log" ] || { echo "A MIGRATE LOG EXISTS — this run must NOT migrate"; exit 1; }
LABLOG="$(ls "$L"/"$LB"-lab-*.log 2>/dev/null | tail -1)"
[ -n "$LABLOG" ] || { echo "NO LAB LOG — run the lab arm first (the driver refuses while another connection holds the lab database)"; exit 1; }
grep -q "pytest exit=0" "$LABLOG" || { echo "THE LAB ARM HAS NOT FINISHED GREEN"; exit 1; }
N=1; while [ -e "$L/$LB-mut-lab-$N.log" ]; do N=$((N + 1)); done
MFIRST="tree $(git rev-parse --short HEAD) uncommitted=0 | mutations of part three of AD-61 (q133_mutate.py, in memory only), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
date '+MUTATE start %H:%M:%S'
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -X utf8 "$T/q133_mutate.py" "$(cygpath -m "$R")" "$(cygpath -m "$W")" --label=lock ) > "$T/r133-mut-lab-body.log" 2>&1
MX=$?
{ echo "$MFIRST"; cat "$T/r133-mut-lab-body.log"; echo "exit=$MX"; } > "$L/$LB-mut-lab-$N.log"
echo "mutate lab exit $MX (log $L/$LB-mut-lab-$N.log)"
grep -E "^mutation |^control |^tree before|^RESULT|left" "$L/$LB-mut-lab-$N.log" | cut -c1-200
[ "$MX" -eq 0 ] || { echo "MUTATION DRIVER EXIT NON-ZERO ($MX)"; exit "$MX"; }
RES="$(grep "^RESULT:" "$L/$LB-mut-lab-$N.log" | tail -1)"
echo "$RES" | grep -qE "^RESULT: ([0-9]+) of \1 mutations killed; controls that stayed green: 2 of 2$" || { echo "RESULT LINE NOT ALL-KILLED-2-OF-2: $RES"; exit 1; }
[ "$RES" = "RESULT: 3 of 3 mutations killed; controls that stayed green: 2 of 2" ] || { echo "RESULT LINE IS NOT 3 OF 3: $RES"; exit 1; }
TR="$(grep "^tree before the mutations:" "$L/$LB-mut-lab-$N.log" | tail -1)"
echo "$TR" | grep -q "^tree before the mutations: \[\] | after: \[\]$" || { echo "THE TREE CHANGED DURING THE MUTATIONS: $TR"; exit 1; }
LEFT="$(grep -iE "left under amc_test_r133%?: [0-9]+$" "$L/$LB-mut-lab-$N.log" | tail -1)"
[ -n "$LEFT" ] || { echo "NO LEFT COUNT LINE IN THE DRIVER LOG (expected «... left under amc_test_r133%: 0»)"; exit 1; }
echo "$LEFT" | grep -qE ": 0$" || { echo "A SCRATCH COPY WAS LEFT BEHIND: $LEFT"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE MUTATIONS"; git status --short; exit 1; }
date '+MUTATE end %H:%M:%S'
