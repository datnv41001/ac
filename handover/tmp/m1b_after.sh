#!/usr/bin/env bash
# After-readings of the eighth scheduled run: read the provenance chain again after the full test suite,
# and count the generation blocks in the pinned model container's log. Writes outside the repository only.
set -u
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
cd "$W/main" || exit 1
set -a; . "$W/lab/auto.env"; set +a
"$PY" -X utf8 scripts/provenance_chain.py --evidence "$(cygpath -m "$W/evidence/AD-02/run6d-2026-12-11T1344")" --out "$(cygpath -m "$W/evidence/M1/chain-after-pg-2.json")" > "$W/logs/M1b-chain-after-pg.log" 2>&1
echo "chain exit=$?" > "$W/logs/M1b-chain-after-pg.exit"
docker logs amc-auto-model 2>&1 | grep -c "prompt eval time" > "$W/logs/M1b-model-generations-after.txt"
echo "after-readings done"
