#!/usr/bin/env bash
# Run 118: rehearsal BEFORE the lock of everything the lock phase will do on the lab, on the scratch clone (same migrations as
# HEAD, so no migrate): the PostgreSQL lab arm of the two test files, then the ten in-memory mutations and the three controls.
# No lock, no docker command, no env file content printed. The lab environment is loaded inside a subshell only.
# Usage: r118_lab_rehearse.sh <clone> <workspace (has logs/ and tmp/)> <label>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"
C="$1"; WS="$2"; LABEL="$3"
mkdir -p "$WS/logs" "$WS/tmp"
cd "$C" || exit 1
echo "lab rehearsal start $(date '+%H:%M:%S') tree $(git rev-parse --short HEAD) uncommitted=$(git status --porcelain | wc -l | tr -d ' ')"
(
  set -a; . "$W/lab/auto.env"; set +a
  export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs tests/test_billing.py tests/test_billing_invoicing.py > "$WS/logs/$LABEL-lab-1.log" 2>&1
  echo "lab arm pytest exit=$?" >> "$WS/logs/$LABEL-lab-1.log"
)
tail -1 "$WS/logs/$LABEL-lab-1.log"
[ "${4:-}" = "ARM-ONLY" ] && { date '+lab rehearsal (arm only) end %H:%M:%S'; exit 0; }
(
  set -a; . "$W/lab/auto.env"; set +a
  export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -X utf8 "$T/r118_mutate.py" "$(cygpath -m "$C")" "$(cygpath -m "$WS")" --control --label="$LABEL" > "$WS/logs/$LABEL-mutate.log" 2>&1
  echo "mutation driver exit=$?" >> "$WS/logs/$LABEL-mutate.log"
)
grep -E "^mutation |^control |^RESULT|^tree |exit=" "$WS/logs/$LABEL-mutate.log" | cut -c1-230
date '+lab rehearsal end %H:%M:%S'
