#!/usr/bin/env bash
# Run 117, the Chromium journey (under the lock, right after the item commit and BEFORE the default suite is started in the
# background: the journey is timing-sensitive). Runs tests/browser_billing.py (two journeys) on the clean tree with
# AMC_BILLING_SCREENSHOTS pointing to $W/evidence/AD-59/screens-117/ (the new journey writes browser-observations-invoices.json
# there, the journey of AD-08 keeps writing browser-observations.json). Writes logs/AD-59c-journey-1.log: first line «tree <code>
# uncommitted=0 | browser journey tests/browser_billing.py (two journeys), AMC_TEST_PG unset, started HH:MM:SS on YYYY-MM-DD».
# The red run on the old page was produced by the main session on a clone BEFORE the lock and copied by r117_a.sh.
# Rehearsal is not possible here (no browser run in the records rehearsal): the rehearsal only checks the log shapes.
# R=<repo> WS=<temp W> SCREENS=<folder> bash r117_journey.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"; T="$W/tmp"; SCREENS="${SCREENS:-$W/evidence/AD-59/screens-117}"
L="$WS/logs"; LB=AD-59c
cd "$R" || exit 1
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
mkdir -p "$SCREENS"
FIRST="tree $(git rev-parse --short HEAD) uncommitted=0 | browser journey tests/browser_billing.py (two journeys), AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
AMC_BILLING_SCREENSHOTS="$(cygpath -m "$SCREENS")" env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs tests/browser_billing.py > "$T/r117-journey-1-body.log" 2>&1
JX=$?
{ echo "$FIRST"; cat "$T/r117-journey-1-body.log"; echo "pytest exit=$JX"; } > "$L/$LB-journey-1.log"
echo "journey exit $JX"
tail -4 "$L/$LB-journey-1.log" | cut -c1-300
ls "$SCREENS" | head -8
echo "observation files: $(ls "$SCREENS" | grep -c observations)"
exit $JX
