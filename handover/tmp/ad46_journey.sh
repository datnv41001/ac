#!/usr/bin/env bash
# AD-46 stability journey: runs <first>..<last> of WF-03 on the lab with the pinned model; evidence and log outside the repository.
set -u
first=$1; last=$2; name=$3
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
cd "$W/main" || exit 1
set -a; . "$W/lab/auto.env"; set +a
export AMC_TEST_PG=1 PYTHONPATH=. AMC_STRATEGY_STABILITY_EVIDENCE="$(cygpath -m "$W/evidence/AD-46")" AMC_STRATEGY_STABILITY_RUNS="$first-$last"
echo "--- AD-46 stability journey $(date '+%Y-%m-%dT%H:%M:%S') runs $first-$last tree $(git rev-parse --short HEAD) uncommitted=$(git status --short | wc -l)" > "$W/logs/$name"
"$PY" -X utf8 -m pytest -q -p no:cacheprovider tests/browser_strategy_stability.py >> "$W/logs/$name" 2>&1
echo "pytest exit=$?" >> "$W/logs/$name"
echo "suite end $(date +%H:%M:%S)" >> "$W/logs/$name"
tail -6 "$W/logs/$name" | cut -c1-300
