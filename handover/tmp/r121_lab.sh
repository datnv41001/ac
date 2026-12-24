#!/usr/bin/env bash
# Run 121, part LAB (real mode ONLY; under the lock, after the item commit — or on the clean tree of e10d011 when the item
# list is empty): the four test files of tmp/r121-item-tests.txt on the lab branch, the env file sourced in a subshell exactly
# as r119_fp.sh does (never printed), AMC_TEST_PG=1, PYTHONPATH=. -> logs/AD-59g-lab-1.log, first line «tree <item short hash
# or the short hash of e10d011> uncommitted=0 | AD-59 part two tests, targeted tests on the lab branch (env sourced,
# AMC_TEST_PG=1), started HH:MM:SS on YYYY-MM-DD», last line «pytest exit=N»; the lab arm must run what SQLite skips (the
# closing checks passed == passed + skipped of the SQLite arm). LAB_EXPECT (optional) greps the summary. NO migrate runs
# before it and none runs here: the lab stays at billing version 3, no fingerprint-scope file changed in this run.
# Rehearsal is not possible here (no lab in the records rehearsal): the script refuses under REHEARSAL=1.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59g
[ "${REHEARSAL:-0}" != "1" ] || { echo "REHEARSAL: no lab arm — the placeholder lab log of the workspace stands"; exit 1; }
cd "$R" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
mapfile -t TESTS < "${TL:-$T/r121-item-tests.txt}" || exit 1
[ "${#TESTS[@]}" -ge 1 ] || { echo "INPUT LIST EMPTY"; exit 1; }
[ ! -e "$L/$LB-lab-migrate.log" ] || { echo "A MIGRATE LOG EXISTS — this run must NOT migrate"; exit 1; }
FIRST="tree $(git rev-parse --short HEAD) uncommitted=0 | AD-59 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
date '+LAB start %H:%M:%S'
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r121-lab-1-body.log" 2>&1
LX=$?
{ echo "$FIRST"; cat "$T/r121-lab-1-body.log"; echo "pytest exit=$LX"; } > "$L/$LB-lab-1.log"
echo "lab targeted exit $LX"
tail -4 "$L/$LB-lab-1.log" | cut -c1-300
if [ "$LX" -ne 0 ]; then date '+LAB end %H:%M:%S'; exit "$LX"; fi
if [ -n "${LAB_EXPECT:-}" ] && ! grep -q "$LAB_EXPECT" "$L/$LB-lab-1.log"; then echo "LAB NUMBERS UNEXPECTED (want: $LAB_EXPECT)"; exit 1; fi
date '+LAB end %H:%M:%S'
