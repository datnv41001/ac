#!/usr/bin/env bash
# Run 129 (main session), BEFORE the lock: the timing probe of the guide's contrast audit, repeated N times (the journey's own
# steps, instrumented: the audit immediately after the theme switch AND after 1.5 s). Runs on the scratch clone tmp/r129m-probe-clone
# (tree 253e07b + the probe file tests/browser_zz_r129_probe.py, untracked) with the lab environment sourced and AMC_TEST_PG=1.
# No lock is needed (a clone; the real repository is not written). Outputs: tmp/r129m-probe-seq-<n>.json, log tmp/r129m-probe-seq.log.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r129m-probe-clone"; LOG="$T/r129m-probe-seq.log"; N="${1:-3}"
[ -e "$W/lab/RUN.lock" ] && { echo "A LOCK EXISTS — no probe"; exit 1; }
[ -e "$LOG" ] && { echo "LOG EXISTS: $LOG"; exit 1; }
cd "$C" || exit 1
echo "tree $(git rev-parse --short HEAD) + the probe file (untracked) | the journey's steps instrumented: audit immediately and after 1.5 s, $N sequential runs, lab env sourced, AMC_TEST_PG=1, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')" > "$LOG"
for n in $(seq 1 "$N"); do
  OUT="$T/r129m-probe-seq-$n.json"; SHOTS="$T/r129m-probe-seq-$n-shots"
  [ -e "$OUT" ] && { echo "OUTPUT EXISTS: $OUT"; exit 1; }
  echo "--- run $n start $(date '+%H:%M:%S')" >> "$LOG"
  ( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=. R129_PROBE_OUT="$(cygpath -m "$OUT")" R129_PROBE_SHOTS="$(cygpath -m "$SHOTS")"
    "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short -rfs --no-fold-skipped tests/browser_zz_r129_probe.py >> "$LOG" 2>&1
    echo "pytest exit=$?" >> "$LOG" )
  [ -d knowledge-browser-evidence ] && mv knowledge-browser-evidence "$T/r129m-probe-seq-$n-evidence"
done
grep -E '^(--- run|[0-9]+ passed|[0-9]+ failed|pytest exit)' "$LOG"
date '+probe end %H:%M:%S'
