#!/usr/bin/env bash
# Run 116, under the lock: the second pass after the lab arm found the two faults of the first draft. Keeps the logs of the first
# pass under other names (suffix -1 / -0), then: fingerprint check, append (second record), migrate (second time), lab arm,
# read-back — through r116_lab.sh — then the targeted tests on SQLite again on the final files.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; R="$W/main"; LB=AD-59b
cd "$R" || exit 1
for pair in "fp-check.out:fp-check-1.out" "fp-append.out:fp-append-1.out" "fp-check-committed.out:fp-check-committed-1.out" "lab-migrate.log:lab-migrate-1.log" "lab-versions.log:lab-versions-1.log" "lab-1.log:lab-0-red.log" "sqlite-1.log:sqlite-0.log"; do
  src="${pair%%:*}"; dst="${pair##*:}"
  [ -f "$L/$LB-$src" ] && [ ! -e "$L/$LB-$dst" ] && mv "$L/$LB-$src" "$L/$LB-$dst" && echo "kept $src as $dst"
done
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
date "+second pass start %H:%M:%S | lock started $(sed -n 's/^started=//p' "$L/$LB-lock.txt")"
bash "$T/r116_lab.sh" 2>&1 | grep -v "^recorded digests" | cut -c1-300
LABX=${PIPESTATUS[0]}
echo "LAB second pass exit $LABX"
mapfile -t TESTS < "$T/r116-item-tests.txt"
FIRST="tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part one, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r116-sqlite-1-body.log" 2>&1; PX=$?
{ echo "$FIRST"; cat "$T/r116-sqlite-1-body.log"; echo "pytest exit=$PX"; } > "$L/$LB-sqlite-1.log"
echo "sqlite targeted (final files) exit $PX: $(tail -2 "$L/$LB-sqlite-1.log" | head -1)"
date "+second pass end %H:%M:%S"
exit $(( LABX + PX ))
