#!/usr/bin/env bash
# Run 113, part A1 (under the lock): take the lock and make the checks of the head of the run. The long test arms are started by separate
# background commands right after this script. The token is never printed.
set -euo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; R="$W/main"
WM="$(cygpath -m "$W")"; RM="$(cygpath -m "$R")"
sed 's/Run 112/Run 113/g; s/r112/r113/g' "$T/r112_model.py" > "$T/r113_model.py"
cd "$R"
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "ec7f755" ] || { echo "HEAD MOVED"; exit 1; }
date '+A1 start %H:%M:%S'
set +e
"$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-60 > "$L/AD-60t-run-begin.out" 2> "$L/AD-60t-run-begin.err"
RB=$?
set -e
echo "run-begin exit $RB"
[ "$RB" -eq 0 ] || { echo "run-begin failed; STALE lines: $(grep -c STALE "$L/AD-60t-run-begin.out")"; exit 1; }
date '+lock taken %H:%M:%S'
"$PY" -X utf8 "$T/r106_lockcopy.py" "$W/lab/RUN.lock" "$L/AD-60t-lock.txt"
"$PY" -X utf8 "$T/r113_model.py" "$WM" before > "$L/AD-60t-model-before.txt"
"$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/AD-60t-automation.log"
echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/AD-60t-automation.log")"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$T/r113-fpcheck.out"
grep "RESULT" "$T/r113-fpcheck.out"
git status --short --branch
git log -3 --oneline | cut -c1-100
git diff --stat
git diff --cached --stat
docker ps --format '{{.Names}} {{.Status}}' | grep -i "amc-auto" | cut -c1-80
date '+A1 end %H:%M:%S'
