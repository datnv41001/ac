#!/usr/bin/env bash
# Run 120: the default suite on the clean tree of the item commit (SQLite, AMC_TEST_PG unset). The MAIN SESSION starts
# this script in the background under the lock right after the item commit, the journey and the lab arm; the records
# are written after its last line or, in the mode «suite still running», name it as still running (do not end the
# session while the lock is held: wait with a foreground loop). The floor is expected to KEEP its numbers
# (1270/776/494/43 — the page and the journey add no default-suite test) and the head of «Sàn test» stays; the reason
# is read from the logs, never typed. Writes logs/AD-59f-default-1.log (first line «tree <item short hash>
# uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started HH:MM:SS on YYYY-MM-DD», then pytest's output,
# then «pytest exit=N») and logs/AD-59f-default-1.done at the end. Refuses to overwrite an existing log.
# Rehearsal: the placeholder of the rehearsal workspace stands (r120_rehearse_setup.py writes it).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; LB="${LB:-AD-59f}"; L="${L:-$W/logs}"
cd "$R" || exit 1
[ -e "$L/$LB-default-1.log" ] && { echo "DEFAULT LOG ALREADY THERE: $L/$LB-default-1.log"; exit 1; }
[ -e "$L/$LB-default-1.done" ] && { echo "DEFAULT DONE MARKER ALREADY THERE"; exit 1; }
CODE="$(git rev-parse --short HEAD)"; UN="$(git status --porcelain | wc -l | tr -d ' ')"
[ "$UN" = "0" ] || { echo "TREE NOT CLEAN FOR THE DEFAULT SUITE"; git status --short; exit 1; }
date '+DEFAULT start %H:%M:%S'
{
  echo "tree $CODE uncommitted=$UN | default suite (SQLite), AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
  env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider ${EXTRA:-}
  echo "pytest exit=$?"
} > "$L/$LB-default-1.log" 2>&1
echo "$(date '+%H:%M:%S') done" > "$L/$LB-default-1.done"
tail -2 "$L/$LB-default-1.log" | cut -c1-200
date '+DEFAULT end %H:%M:%S'
