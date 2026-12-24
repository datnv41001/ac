#!/usr/bin/env bash
# Run 118, part LAB (under the lock, after part A passed): the runtime fingerprint check AGAIN (expect RESULT: APPROVED — stop
# if not; NO append, NO migrate in this run: nothing under app/ or migrations/ changes), then the targeted tests on the lab
# branch, then the mutation driver r118_mutate.py with the lab environment sourced in a subshell and PYTHONPATH=. from the repo.
# The driver applies its ten mutations IN MEMORY by probe_mutate.py (nothing under app/ is written), writes its own per-mutant
# logs and traces into <W>/logs, and must end «RESULT: 10 of 10 mutations killed; controls that stayed green: 3 of 3» with the
# tree unchanged; the shell prepends the first line of logs/AD-59d-mutate.log and requires exit 0.
# The env file is sourced in a subshell only; no DSN and no token is printed.
# Inputs: tmp/r118-item-tests.txt (the test files).
# Rehearsal on a clone (only the REAL fingerprint check on the clone's tree; no lab arm, no mutation driver — the placeholder
# logs of the rehearsal workspace stand): R=<clone> WS=<temp W> REHEARSAL=1 bash r118_lab.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59d
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
mapfile -t TESTS < "$T/r118-item-tests.txt"
mapfile -t FILES < "$T/r118-item-files.txt"
date '+LAB start %H:%M:%S'
# ---- the fingerprint check of part LAB: APPROVED expected; NO append, NO migrate
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check.out" 2>&1; FC=$?
[ "$FC" -eq 0 ] || { echo "runtime lock check exit $FC"; tail -3 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
grep "RESULT" "$L/$LB-fp-check.out"
grep -q "RESULT: APPROVED" "$L/$LB-fp-check.out" || { echo "NOT APPROVED — STOP (no append, no migrate in this run)"; exit 1; }
[ "${REHEARSAL:-0}" = "1" ] && { echo "REHEARSAL END (no lab arm, no mutation driver; placeholders stand in $L)"; date '+LAB end %H:%M:%S'; exit 0; }
# ---- the targeted tests on the lab branch
FIRST="tree $(git rev-parse --short HEAD)+tests uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part one, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r118-lab-1-body.log" 2>&1
LX=$?
{ echo "$FIRST"; cat "$T/r118-lab-1-body.log"; echo "pytest exit=$LX"; } > "$L/$LB-lab-1.log"
echo "lab targeted exit $LX"
tail -4 "$L/$LB-lab-1.log" | cut -c1-300
[ "$LX" -eq 0 ] || { date '+LAB end %H:%M:%S'; exit "$LX"; }
# ---- the mutations of the three except branches, in memory, on the lab
MFIRST="tree $(git rev-parse --short HEAD)+tests uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | mutations of the except branches of app/billing_invoicing.py in memory (probe_mutate.py), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -X utf8 "$T/r118_mutate.py" "$RM" "$WM" --control ) > "$T/r118-mutate-body.log" 2>&1
MX=$?
{ echo "$MFIRST"; cat "$T/r118-mutate-body.log"; echo "mutate exit=$MX"; } > "$L/$LB-mutate.log"
echo "mutate exit $MX"
grep -E "^mutation |^control |^RESULT" "$L/$LB-mutate.log" | cut -c1-200
date '+LAB end %H:%M:%S'
[ "$MX" -eq 0 ] || { echo "MUTATIONS NOT ALL KILLED OR A CONTROL FELL"; exit "$MX"; }
# the item's test file is uncommitted here by design (the item commit follows part LAB): the tree must hold exactly the item files
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "TREE CHANGED BY THE MUTATIONS"; git status --short; exit 1; }
