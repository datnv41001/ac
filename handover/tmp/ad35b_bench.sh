#!/usr/bin/env bash
# Cold-state gate of AD-35: three holdout briefs x three runs with the model server's prompt cache switched off (27 calls).
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
cd "$W/main" || exit 1
set -a; . "$W/lab/auto.env"; set +a
export AMC_TEST_PG=1 PYTHONPATH=. AMC_BENCHMARK_EVIDENCE="$W/evidence/AD-35/cold" AMC_BENCHMARK_CACHE=off
export AMC_BENCHMARK_CASES="seller-01,materials-01,agency-01" AMC_BENCHMARK_RUNS="1-3" AMC_BENCHMARK_GATE="seller-01,materials-01,agency-01"
echo "--- AD-35 cold-state gate $(date +%FT%T) tree $(git rev-parse --short HEAD) uncommitted=$(git status --short | wc -l)"
"$PY" -m pytest -q -p no:cacheprovider tests/browser_strategy_benchmark.py
echo "pytest exit=$?"
echo "suite end $(date +%T)"
