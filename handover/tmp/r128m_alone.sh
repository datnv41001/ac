#!/usr/bin/env bash
# Run 128 (main session), AFTER the release: the classification of the NEW red journey of arm 2
# (tests/browser_product_guide.py::test_guide_in_live_studio — a contrast audit of the shared accessibility helper, like the three
# known ones): the file ALONE, three sequential runs, on a fresh shared clone of main at the records commit of run 128 (the code tree
# equals b17a914), with the lab environment sourced and AMC_TEST_PG=1 exactly as arm 2 ran. No lock is needed (a clone; the real
# repository is not written). Any evidence folder the journey writes into the clone's root is moved out to logs/.
# Logs: logs/AD-59n-product-guide-alone-<n>.log.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; C="$T/r128m-alone-clone"; HEAD0=253e07b
[ -e "$C" ] && { echo "CLONE EXISTS: $C"; exit 1; }
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
git -C "$C" reset -q --hard "$HEAD0" && [ -z "$(git -C "$C" status --porcelain)" ] && [ "$(git -C "$C" rev-parse --short HEAD)" = "$HEAD0" ] || { echo "CLONE NOT CLEAN AT $HEAD0"; exit 1; }
cd "$C" || exit 1
for n in 1 2 3; do
  LOG="$L/AD-59n-product-guide-alone-$n.log"
  echo "tree $(git rev-parse --short HEAD) | tests/browser_product_guide.py alone, run $n of 3, lab env sourced, AMC_TEST_PG=1, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d') (after the release of run 128: classification of the new red journey of arm 2)" > "$LOG"
  ( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.
    "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short -rfs tests/browser_product_guide.py >> "$LOG" 2>&1
    echo "pytest exit=$?" >> "$LOG" )
  echo "run $n end $(date '+%H:%M:%S'): $(grep -E '^[0-9]+ (passed|failed)' "$LOG" | tail -n 1) | $(tail -n 1 "$LOG")"
  if [ -d knowledge-browser-evidence ]; then
    EV="$L/AD-59n-product-guide-alone-$n-evidence"
    [ -e "$EV" ] && { echo "EVIDENCE TARGET EXISTS: $EV"; exit 1; }
    mv knowledge-browser-evidence "$EV" && echo "  evidence folder of run $n moved out of the clone -> $EV"
  fi
done
echo "clone uncommitted lines after the three runs: $(git status --porcelain | wc -l | tr -d ' ')"
echo "--- verdict lines of the three runs"
grep -H -E '^(FAILED|SKIPPED|ERROR) |^[0-9]+ (passed|failed)|^pytest exit=' "$L"/AD-59n-product-guide-alone-?.log | cut -c1-260
date '+alone runs end %H:%M:%S'
