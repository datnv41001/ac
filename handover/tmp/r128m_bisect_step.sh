#!/usr/bin/env bash
# Run 128 (main session), AFTER the release: one step of the bisect of the NEW red journey tests/browser_product_guide.py
# (::test_guide_in_live_studio) between the last green measurement (tree ec7f755, run 113, 15/12/2026) and the records commit of
# run 128 (253e07b). Runs on the clone tmp/r128m-alone-clone at whatever commit git bisect has checked out (detached), with the lab
# environment sourced and AMC_TEST_PG=1 as arm 2 ran. Exit code for git bisect: 0 = passed (good), 1 = failed (bad), 125 = cannot test.
# The log of each step: logs/AD-59n-product-guide-bisect-<commit>.log. The real repository is not touched.
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
C="$W/tmp/r128m-alone-clone"; L="$W/logs"
cd "$C" || exit 125
H="$(git rev-parse --short HEAD)"
LOG="$L/AD-59n-product-guide-bisect-$H.log"
echo "tree $H | tests/browser_product_guide.py alone (bisect step), lab env, AMC_TEST_PG=1, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')" > "$LOG"
[ -f tests/browser_product_guide.py ] || { echo "no journey file at this commit" >> "$LOG"; exit 125; }
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=line tests/browser_product_guide.py >> "$LOG" 2>&1
  echo "pytest exit=$?" >> "$LOG" )
RC=$(tail -n 1 "$LOG" | sed 's/pytest exit=//')
[ -d knowledge-browser-evidence ] && rm -rf knowledge-browser-evidence
echo "$H $(date '+%H:%M:%S') pytest exit=$RC | $(grep -E '^[0-9]+ (passed|failed)' "$LOG" | tail -n 1)"
case "$RC" in 0) exit 0;; 1) exit 1;; *) exit 125;; esac
