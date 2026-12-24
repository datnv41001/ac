#!/usr/bin/env bash
# Run 117, part LAB (under the lock, after part A passed): the runtime fingerprint (check -> APPROVABLE, append with the reason
# -> APPROVED, check again), then the migrate of the lab (no migration to apply: it must end «Migrations and releases are
# current.»), then the same targeted tests on the lab branch. NO read-back of versions is needed (no new tables). The env file is
# sourced in a subshell only; no DSN and no token is printed. The fingerprint covers app/ (app/billing.py changed); app/static
# and the tests are outside it.
# Inputs: tmp/r117-item-tests.txt (the test files), tmp/r117-fp-reason.txt (ASCII reason, one line).
# Rehearsal on a clone (the check and the append run for real on the clone's tree — no migrate, no lab arm):
#   R=<clone> WS=<temp W> REHEARSAL=1 bash r117_lab.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59c
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
mapfile -t TESTS < "$T/r117-item-tests.txt"
REASON="$(tr -d '\r\n' < "$T/r117-fp-reason.txt")"
[ "${#REASON}" -gt 20 ] && [ "$(printf '%s' "$REASON" | LC_ALL=C grep -c '[^ -~]')" = "0" ] || { echo "REASON MISSING OR NOT ASCII"; exit 1; }
date '+LAB start %H:%M:%S'
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check.out" 2>&1; FC=$?
[ "$FC" -eq 0 ] || { echo "runtime lock check exit $FC"; tail -3 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
grep -E "^fingerprint|^already recorded|^RESULT" "$L/$LB-fp-check.out" | cut -c1-120
grep -q "RESULT: APPROVABLE" "$L/$LB-fp-check.out" || { echo "NOT APPROVABLE — STOP BEFORE APPEND AND MIGRATE"; exit 1; }
"$PY" -X utf8 scripts/auto_runtime_lock.py append --reason "$REASON" > "$L/$LB-fp-append.out" 2>&1; FA=$?
[ "$FA" -eq 0 ] || { echo "APPEND FAILED ($FA)"; grep -v "token=" "$L/$LB-fp-append.out" | tail -8 | cut -c1-200; exit 1; }
grep -E "^recorded|^RESULT|^Record" "$L/$LB-fp-append.out" | cut -c1-160
grep -q "RESULT: APPROVED" "$L/$LB-fp-append.out" || { echo "APPEND DID NOT END APPROVED"; exit 1; }
git status --short | grep -q "migrations/registry-runtime.lock.json" || { echo "LOCK RECORD FILE NOT CHANGED"; git status --short; exit 1; }
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check-committed.out" 2>&1 || echo "runtime lock check after the append exit $?"
grep "^RESULT" "$L/$LB-fp-check-committed.out"
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no migrate, no lab arm)"; git status --short | cut -c1-100; date '+LAB end %H:%M:%S'; exit 0; fi
"$PY" scripts/auto_lab.py migrate --env-file "$W/lab/auto.env" > "$L/$LB-lab-migrate.log" 2>&1; MG=$?
echo "migrate exit $MG | last line: $(tail -1 "$L/$LB-lab-migrate.log" | cut -c1-120)"
if [ "$MG" -ne 0 ]; then echo "MIGRATE FAILED"; grep -v -i "dsn\|password\|token\|://" "$L/$LB-lab-migrate.log" | tail -15 | cut -c1-200; exit 1; fi
grep -q "Migrations and releases are current." "$L/$LB-lab-migrate.log" || { echo "MIGRATE DID NOT END CURRENT"; tail -3 "$L/$LB-lab-migrate.log" | grep -v -i "dsn\|password\|token" | cut -c1-200; exit 1; }
date '+migrate done %H:%M:%S'
FIRST="tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part one page, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r117-lab-1-body.log" 2>&1
LX=$?
{ echo "$FIRST"; cat "$T/r117-lab-1-body.log"; echo "pytest exit=$LX"; } > "$L/$LB-lab-1.log"
echo "lab targeted exit $LX"
tail -4 "$L/$LB-lab-1.log" | cut -c1-300
date '+LAB end %H:%M:%S'
exit $LX
