#!/usr/bin/env bash
# Run 127, the Chromium journeys (real mode ONLY; under the lock, right after the item commit and BEFORE the default suite is
# started in the background: the journeys are timing-sensitive). Runs tests/browser_billing.py (five journeys) on the clean tree of
# the item commit with AMC_BILLING_SCREENSHOTS pointing to $W/evidence/AD-59/screens-127/ (the fifth journey writes
# browser-observations-refund-note.json there and screenshots named note-*; the older journeys keep their own observation files).
# Writes logs/AD-59m-journey-N.log: first line «tree <item short hash> uncommitted=0 | browser journey
# tests/browser_billing.py (five journeys), AMC_TEST_PG unset, started HH:MM:SS on YYYY-MM-DD», last line «pytest exit=N»; expect
# "5 passed". Each attempt gets its own log number (-1, -2, ...): a log is never overwritten. The red run on the old page was
# produced by the main session on a clone BEFORE the lock (tmp/r127m-journey-red-final.out) and is copied by part A.
# Rehearsal is not possible here (no browser run in the records rehearsal): the script refuses under REHEARSAL=1.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"; T="$W/tmp"; SCREENS="${SCREENS:-$W/evidence/AD-59/screens-127}"
L="$WS/logs"; LB=AD-59m
[ "${REHEARSAL:-0}" != "1" ] || { echo "REHEARSAL: no browser run — the placeholder journey log of the workspace stands"; exit 1; }
cd "$R" || exit 1
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
mkdir -p "$SCREENS"
N=1; while [ -e "$L/$LB-journey-$N.log" ]; do N=$((N + 1)); done
FIRST="tree $(git rev-parse --short HEAD) uncommitted=0 | browser journey tests/browser_billing.py (five journeys), AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
date "+JOURNEY start %H:%M:%S (attempt $N)"
AMC_BILLING_SCREENSHOTS="$(cygpath -m "$SCREENS")" env -u AMC_TEST_PG "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short -rs tests/browser_billing.py > "$T/r127-journey-$N-body.log" 2>&1
JX=$?
{ echo "$FIRST"; cat "$T/r127-journey-$N-body.log"; echo "pytest exit=$JX"; } > "$L/$LB-journey-$N.log"
echo "journey exit $JX (attempt $N)"
tail -4 "$L/$LB-journey-$N.log" | cut -c1-300
echo "observation files: $(ls "$SCREENS" | grep -c observations)"
if [ "$JX" -eq 0 ]; then
  grep -q "5 passed" "$L/$LB-journey-$N.log" || { echo "JOURNEY GREEN BUT NOT 5 PASSED"; exit 1; }
  [ -f "$SCREENS/browser-observations-refund-note.json" ] || { echo "OBSERVATION FILE browser-observations-refund-note.json MISSING"; exit 1; }
  ls "$SCREENS"/note-*.png >/dev/null 2>&1 || { echo "NO note-*.png SCREENSHOTS"; exit 1; }
  echo "note screenshots: $(ls "$SCREENS"/note-*.png | wc -l | tr -d ' ')"
else
  echo "JOURNEY RED — read $L/$LB-journey-$N.log; the next attempt gets the number $((N + 1))"
fi
exit $JX
