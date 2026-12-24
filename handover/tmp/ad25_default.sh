#!/usr/bin/env bash
# Default suite (SQLite) on the working tree of one run; log outside the repository. Usage: ad25_default.sh <log name>
set -u
name=$1
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
cd "$W/main" || exit 1
echo "--- default suite $(date '+%Y-%m-%dT%H:%M:%S') tree $(git rev-parse --short HEAD) uncommitted=$(git status --short | wc -l)" > "$W/logs/$name"
env -u AMC_TEST_PG PYTHONPATH=. "$PY" -m pytest -q -p no:cacheprovider >> "$W/logs/$name" 2>&1
echo "pytest exit=$?" >> "$W/logs/$name"
echo "suite end $(date +%H:%M:%S)" >> "$W/logs/$name"
