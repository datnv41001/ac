#!/usr/bin/env bash
# AD-35 benchmark journey: runs <first>..<last> of the chosen briefs on the lab with the pinned model; evidence and log outside the repository.
# Usage: ad35_bench.sh <cases, comma separated> <first-last> <log name> [<gate cases, comma separated>]
set -u
cases=$1; runs=$2; name=$3; gate=${4:-}
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
cd "$W/main" || exit 1
set -a; . "$W/lab/auto.env"; set +a
export AMC_TEST_PG=1 PYTHONPATH=. AMC_BENCHMARK_EVIDENCE="$(cygpath -m "$W/evidence/AD-35")" AMC_BENCHMARK_CASES="$cases" AMC_BENCHMARK_RUNS="$runs"
if [ -n "$gate" ]; then export AMC_BENCHMARK_GATE="$gate"; else unset AMC_BENCHMARK_GATE; fi
echo "--- AD-35 benchmark journey $(date '+%Y-%m-%dT%H:%M:%S') cases $cases runs $runs tree $(git rev-parse --short HEAD) uncommitted=$(git status --short | wc -l)" > "$W/logs/$name"
"$PY" -X utf8 -m pytest -q -p no:cacheprovider tests/browser_strategy_benchmark.py >> "$W/logs/$name" 2>&1
echo "pytest exit=$?" >> "$W/logs/$name"
echo "suite end $(date +%H:%M:%S)" >> "$W/logs/$name"
tail -8 "$W/logs/$name" | cut -c1-400
