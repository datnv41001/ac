#!/usr/bin/env bash
# Run 133: the default suite (SQLite, AMC_TEST_PG unset) on a CLEAN tree. Under the lock the MAIN SESSION starts it in the
# background right after the item commit (R = the real repo, L = $W/logs, LB = AD-61d) and waits with a foreground loop;
# the script itself writes logs/AD-61d-default-N.log (the next free number, never overwritten) and a done marker at the
# end. In the preparation it serves as the rehearsal on the clone (R = the clone, L = a log folder under tmp): the run adds
# tests, so the floor is expected to MOVE by the number of new tests (derived by tools, never typed). The verdict line is
# «N passed, M skipped, K subtests passed in Xs».
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; L="${L:-$W/logs}"; LB="${LB:-AD-61d}"
cd "$R" || exit 1
[ -z "$(git status --porcelain)" ] || { echo "TREE NOT CLEAN FOR THE DEFAULT SUITE"; git status --short; exit 1; }
N=1; while [ -e "$L/$LB-default-$N.log" ]; do N=$((N + 1)); done
[ -e "$L/$LB-default-$N.done" ] && { echo "DEFAULT DONE MARKER ALREADY THERE"; exit 1; }
CODE="$(git rev-parse --short HEAD)"
date '+DEFAULT start %H:%M:%S'
{
  echo "tree $CODE uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
  env -u AMC_TEST_PG -u AMC_MIGRATION_DSN "$PY" -X utf8 -m pytest -q -p no:cacheprovider ${EXTRA:-}
  echo "pytest exit=$?"
} > "$L/$LB-default-$N.log" 2>&1
echo "$(date '+%H:%M:%S') done" > "$L/$LB-default-$N.done"
tail -2 "$L/$LB-default-$N.log" | cut -c1-200
date '+DEFAULT end %H:%M:%S'
