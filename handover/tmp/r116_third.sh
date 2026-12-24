#!/usr/bin/env bash
# Run 116, under the lock: the third lab arm (after the two test expectations were corrected; tests are outside the runtime
# fingerprint, so no third record: checked here) and the targeted tests on SQLite on the final files. Keeps the logs of the
# second lab arm under other names.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; R="$W/main"; LB=AD-59b
cd "$R" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
for pair in "lab-1.log:lab-1-2-red.log" "lab-versions.log:lab-versions-2.log" "sqlite-1.log:sqlite-1-2.log"; do
  src="${pair%%:*}"; dst="${pair##*:}"
  [ -f "$L/$LB-$src" ] && [ ! -e "$L/$LB-$dst" ] && mv "$L/$LB-$src" "$L/$LB-$dst" && echo "kept $src as $dst"
done
date "+third pass start %H:%M:%S | lock started $(sed -n 's/^started=//p' "$L/$LB-lock.txt")"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check-committed.out" 2>&1; FC=$?
echo "runtime lock check after the test edits exit $FC: $(grep '^RESULT' "$L/$LB-fp-check-committed.out") | $(grep '^fingerprint' "$L/$LB-fp-check-committed.out" | cut -c1-45)"
grep -q "RESULT: APPROVED" "$L/$LB-fp-check-committed.out" || { echo "NOT APPROVED AFTER TEST EDITS"; exit 1; }
mapfile -t TESTS < "$T/r116-item-tests.txt"
FIRST="tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part one, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r116-lab-1-body.log" 2>&1
LX=$?
{ echo "$FIRST"; cat "$T/r116-lab-1-body.log"; echo "pytest exit=$LX"; } > "$L/$LB-lab-1.log"
echo "lab targeted (third) exit $LX: $(grep -E "passed|failed|error" "$L/$LB-lab-1.log" | tail -1 | cut -c1-120)"
( set -a; . "$W/lab/auto.env"; set +a; "$PY" -X utf8 "$T/r116_labversions.py" billing_plans billing_tax_rates billing_invoices billing_invoice_lines -- billing_tax_rate_add invoice_open_draft invoice_issue invoice_void ) > "$L/$LB-lab-versions.log" 2>&1 || echo "lab read-back exit $?"
FIRST="tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part one, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r116-sqlite-1-body.log" 2>&1; PX=$?
{ echo "$FIRST"; cat "$T/r116-sqlite-1-body.log"; echo "pytest exit=$PX"; } > "$L/$LB-sqlite-1.log"
echo "sqlite targeted (final files) exit $PX: $(grep -E "passed|failed|error" "$L/$LB-sqlite-1.log" | tail -1 | cut -c1-120)"
date "+third pass end %H:%M:%S"
exit $(( LX + PX ))
