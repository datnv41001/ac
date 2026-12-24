#!/usr/bin/env bash
# Re-run the M1 journey with the model once (AD-25 spare calls): evidence in its own folder, log outside the repository.
set -u
name=$1
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
cd "$W/main" || exit 1
set -a; . "$W/lab/auto.env"; set +a
export AMC_TEST_PG=1 PYTHONPATH=. AMC_STRATEGY_QA_EVIDENCE="$(cygpath -m "$W/evidence/AD-02/$name")"
echo "--- M1 journey re-run $(date '+%Y-%m-%dT%H:%M:%S') tree $(git rev-parse --short HEAD) uncommitted=$(git status --short | wc -l) evidence $name" > "$W/logs/AD-25-m1-journey.log"
"$PY" -X utf8 -m pytest -q -p no:cacheprovider tests/browser_strategy_qa_share.py >> "$W/logs/AD-25-m1-journey.log" 2>&1
echo "pytest exit=$?" >> "$W/logs/AD-25-m1-journey.log"
echo "suite end $(date +%H:%M:%S)" >> "$W/logs/AD-25-m1-journey.log"
tail -6 "$W/logs/AD-25-m1-journey.log" | cut -c1-300
