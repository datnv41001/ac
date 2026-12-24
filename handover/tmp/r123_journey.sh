#!/usr/bin/env bash
# Run 123, the journeys (real mode ONLY; under the lock, right after the copy and BEFORE the item commit): ruff on the
# whole project, then tests/browser_billing.py (FOUR journeys; the fourth is the page of part three) on the copied tree
# with AMC_TEST_PG never set. Writes logs/AD-59i-journey-N.log: first line «tree <sheet short hash>+page uncommitted=4 |
# browser journey tests/browser_billing.py (four journeys), AMC_TEST_PG unset, started HH:MM:SS on YYYY-MM-DD», last line
# «pytest exit=N»; expect "4 passed" (SQLITE_EXPECT overridable). Each attempt gets its own log number (-1, -2, ...).
# The red run on the old page was produced by the page agent on the clone BEFORE the lock (its log is copied to
# logs/AD-59i-journey-red.log before the lock, byte for byte). AMC_BILLING_SCREENSHOTS = $WS/evidence/AD-59/screens-123.
# Rehearsal is not possible here (no browser run in the records rehearsal): the script refuses under REHEARSAL=1.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"; T="$W/tmp"
L="${L:-$W/logs}"; LB="${LB:-AD-59i}"
SQLITE_EXPECT="${SQLITE_EXPECT:-4 passed}"
[ "${REHEARSAL:-0}" != "1" ] || { echo "REHEARSAL: no browser run — the placeholder journey log of the workspace stands"; exit 1; }
cd "$R" || exit 1
# the tree holds exactly the four copied item files (this script runs right after the copy, BEFORE the item commit)
mapfile -t FILES < "$T/r123-item-files.txt" || exit 1
[ "${#FILES[@]}" -eq 4 ] || { echo "INPUT LIST WRONG"; exit 1; }
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "CHANGE SET UNEXPECTED (want exactly the four item files)"; diff <(echo "$CH") <(echo "$EXPECTED"); exit 1; }
date '+RUFF start %H:%M:%S'
"$PY" -m ruff check app tests migrations scripts > "$L/$LB-ruff.log" 2>&1; RF=$?
tail -5 "$L/$LB-ruff.log" | cut -c1-200
[ "$RF" -eq 0 ] && grep -q "All checks passed!" "$L/$LB-ruff.log" || { echo "RUFF FAILED ($RF)"; exit 1; }
N=1; while [ -e "$L/$LB-journey-$N.log" ]; do N=$((N + 1)); done
FIRST="tree $(git rev-parse --short HEAD)+page uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | browser journey tests/browser_billing.py (four journeys), AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
date "+JOURNEY start %H:%M:%S (attempt $N)"
# the journeys write their screenshots and observation files under the lock (precedent of run 120): the numbers of the closing
# are measured on this run, not on the page agent's run on the clone. Every journey writes its own prefix into the same folder.
SCREENS="$WS/evidence/AD-59/screens-123"; mkdir -p "$SCREENS"
echo "screenshots folder $SCREENS held $(ls -A "$SCREENS" | wc -l | tr -d ' ') file(s) before this attempt"
AMC_BILLING_SCREENSHOTS="$(cygpath -m "$SCREENS")" env -u AMC_TEST_PG "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short tests/browser_billing.py > "$T/r123-journey-$N-body.log" 2>&1
JX=$?
{ echo "$FIRST"; cat "$T/r123-journey-$N-body.log"; echo "pytest exit=$JX"; } > "$L/$LB-journey-$N.log"
echo "journey exit $JX (attempt $N)"
tail -4 "$L/$LB-journey-$N.log" | cut -c1-300
[ "$JX" -eq 0 ] || { echo "JOURNEY RED — read $L/$LB-journey-$N.log; the next attempt gets the number $((N + 1))"; exit $JX; }
grep -q "$SQLITE_EXPECT" "$L/$LB-journey-$N.log" || { echo "JOURNEY GREEN BUT NOT '$SQLITE_EXPECT'"; exit 1; }
echo "journey log $L/$LB-journey-$N.log"
