#!/usr/bin/env bash
# Run 129 (main session), BEFORE the lock: an exclusion probe for the NEW red journey of run 128's arm 2
# (tests/browser_product_guide.py::test_guide_in_live_studio — a contrast audit of the shared accessibility helper on a <summary>).
# The journey was green in run 113 (15/12, tree ec7f755) and is red on the current tree. Since ec7f755 only three files under
# app/static changed (billing-desk.css, billing-desk.js, index.html — all by AD-59). The probe runs the journey file ALONE twice
# on ONE fresh shared clone of main at 253e07b with the lab environment sourced and AMC_TEST_PG=1 exactly as arm 2 ran:
#   A = control, the tree as it is (red expected: red 3/3 in run 128's post-release classification);
#   B = the same tree with the three static files put back to their versions of ec7f755 (server code and tests unchanged).
# If B is red too, the static changes of AD-59 are not the cause of the red journey (the cause lies elsewhere: server code,
# the lab's data, or the environment). No lock is needed (a clone under tmp; the real repository is not written).
# Logs: tmp/r129m-probe-A.log, tmp/r129m-probe-B.log.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r129m-probe-clone"; HEAD0=253e07b; OLD=ec7f755
[ -e "$C" ] && { echo "CLONE EXISTS: $C"; exit 1; }
[ -e "$W/lab/RUN.lock" ] && { echo "A LOCK EXISTS: do not run the probe while another run holds the lock"; exit 1; }
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
git -C "$C" reset -q --hard "$HEAD0" && [ -z "$(git -C "$C" status --porcelain)" ] && [ "$(git -C "$C" rev-parse --short HEAD)" = "$HEAD0" ] || { echo "CLONE NOT CLEAN AT $HEAD0"; exit 1; }
cd "$C" || exit 1
run() {  # $1 = A or B, $2 = a description of the tree
  local LOG="$T/r129m-probe-$1.log"
  [ -e "$LOG" ] && { echo "LOG EXISTS: $LOG"; exit 1; }
  echo "tree $(git rev-parse --short HEAD), uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | $2 | tests/browser_product_guide.py alone, lab env sourced, AMC_TEST_PG=1, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')" > "$LOG"
  ( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.
    "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short -rfs --no-fold-skipped tests/browser_product_guide.py >> "$LOG" 2>&1
    echo "pytest exit=$?" >> "$LOG" )
  echo "probe $1 end $(date '+%H:%M:%S'): $(grep -E '^[0-9]+ (passed|failed)' "$LOG" | tail -n 1) | $(tail -n 1 "$LOG")"
  if [ -d knowledge-browser-evidence ]; then
    mv knowledge-browser-evidence "$T/r129m-probe-$1-evidence" && echo "  evidence folder of probe $1 moved out of the clone"
  fi
}
run A "control: the tree as it is (static files of HEAD)"
git checkout -q "$OLD" -- app/static/billing-desk.css app/static/billing-desk.js app/static/index.html || { echo "CHECKOUT OF THE OLD STATIC FILES FAILED"; exit 1; }
echo "--- probe B: uncommitted files of the clone (the three static files put back to $OLD)"; git status --porcelain
[ "$(git status --porcelain | wc -l | tr -d ' ')" = "3" ] || { echo "EXPECTED EXACTLY THREE MODIFIED FILES"; exit 1; }
for f in app/static/billing-desk.css app/static/billing-desk.js app/static/index.html; do
  [ "$(git hash-object "$f")" = "$(git rev-parse "$OLD:$f")" ] || { echo "$f IS NOT THE VERSION OF $OLD"; exit 1; }
done
echo "the three static files are byte-identical to their versions of $OLD"
run B "probe: the three static files of $OLD (billing-desk.css, billing-desk.js, index.html), server code and tests of HEAD"
echo "--- verdict lines"
grep -H -E '^(FAILED|SKIPPED|ERROR) |^[0-9]+ (passed|failed)|^pytest exit=' "$T"/r129m-probe-?.log | cut -c1-240
git checkout -q -- . && echo "clone restored: uncommitted lines $(git status --porcelain | wc -l | tr -d ' ')"
date '+probe end %H:%M:%S'
