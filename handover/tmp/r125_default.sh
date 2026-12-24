#!/usr/bin/env bash
# Run 125: the default suite (SQLite, AMC_TEST_PG unset) on a CLEAN tree. Under the lock the MAIN SESSION starts it in the
# background right after the item commit (R = the real repo, L = $W/logs, LB = AD-59k). In the preparation it serves as the
# rehearsal on the clone (R = tmp/r125-clone, L = tmp/r125-w0/logs, LB = AD-59k-reh): the run adds tests, so the floor is
# expected to MOVE by the number of new tests (derived by tools, never typed). Writes <L>/<LB>-default-1.log (first line
# «tree <code> uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started HH:MM:SS on YYYY-MM-DD», then pytest's
# output, then «pytest exit=N») and <L>/<LB>-default-1.done at the end. Refuses to overwrite an existing log.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; L="${L:-$W/logs}"; LB="${LB:-AD-59j}"
cd "$R" || exit 1
[ -e "$L/$LB-default-1.log" ] && { echo "DEFAULT LOG ALREADY THERE: $L/$LB-default-1.log"; exit 1; }
[ -e "$L/$LB-default-1.done" ] && { echo "DEFAULT DONE MARKER ALREADY THERE"; exit 1; }
CODE="$(git rev-parse --short HEAD)"; UN="$(git status --porcelain | wc -l | tr -d ' ')"
[ "$UN" = "0" ] || { echo "TREE NOT CLEAN FOR THE DEFAULT SUITE"; git status --short; exit 1; }
date '+DEFAULT start %H:%M:%S'
{
  echo "tree $CODE uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
  env -u AMC_TEST_PG -u AMC_MIGRATION_DSN "$PY" -X utf8 -m pytest -q -p no:cacheprovider ${EXTRA:-}
  echo "pytest exit=$?"
} > "$L/$LB-default-1.log" 2>&1
echo "$(date '+%H:%M:%S') done" > "$L/$LB-default-1.done"
tail -2 "$L/$LB-default-1.log" | cut -c1-200
date '+DEFAULT end %H:%M:%S'
