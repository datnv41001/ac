#!/usr/bin/env bash
# Cold-state benchmark of AD-35 for the five frozen briefs: three runs each with the model server's prompt cache switched off (45 calls).
# Same evidence folder as the three gate briefs; AMC_BENCHMARK_GATE stays unset so the three-brief gate.json is left as it is.
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
cd "$W/main" || exit 1
set -a; . "$W/lab/auto.env"; set +a
unset AMC_BENCHMARK_GATE
export AMC_TEST_PG=1 PYTHONPATH=. AMC_BENCHMARK_EVIDENCE="$W/evidence/AD-35/cold" AMC_BENCHMARK_CACHE=off
export AMC_BENCHMARK_CASES="v2-01,v2-03,v2-05,v2-07,v2-09" AMC_BENCHMARK_RUNS="1-3"
echo "--- AD-35 cold-state frozen briefs $(date +%FT%T) tree $(git rev-parse --short HEAD) uncommitted=$(git status --short | wc -l)"
"$PY" -m pytest -q -p no:cacheprovider tests/browser_strategy_benchmark.py
echo "pytest exit=$?"
echo "suite end $(date +%T)"
