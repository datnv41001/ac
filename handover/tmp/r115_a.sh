#!/usr/bin/env bash
# Run 115, part A (under the lock): take the lock, the checks of the head of the run, then the first dry run of the closing script.
# The token is never printed. Nothing under app/, migrations/ or tests/ changes in this run, so no test is run and no item commit is made.
set -euo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; E="$W/evidence/AD-59"; R="$W/main"
WM="$(cygpath -m "$W")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
mkdir -p "$E"
cd "$R"
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "33e1031" ] || { echo "HEAD MOVED"; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
date '+A start %H:%M:%S'
set +e
"$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-59 > "$L/AD-59a-run-begin.out" 2> "$L/AD-59a-run-begin.err"
RB=$?
set -e
echo "run-begin exit $RB"
[ "$RB" -eq 0 ] || { echo "run-begin failed; STALE lines: $(grep -c STALE "$L/AD-59a-run-begin.out")"; exit 1; }
date '+lock taken %H:%M:%S'
"$PY" -X utf8 "$T/r106_lockcopy.py" "$W/lab/RUN.lock" "$L/AD-59a-lock.txt"
"$PY" -X utf8 "$T/r114_model.py" "$WM" before > "$L/AD-59a-model-before.out" 2>&1 || echo "MODEL TOOL EXIT NON-ZERO (model container running?)"
"$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/AD-59a-automation.log" 2>&1 || echo "automation check exit $?"
echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/AD-59a-automation.log")"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$T/r115-fpcheck.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$T/r115-fpcheck.out" || tail -2 "$T/r115-fpcheck.out"
git status --short --branch
git log -3 --oneline | cut -c1-100
git diff --stat
git diff --cached --stat
docker ps --format '{{.Names}} {{.Status}}' | grep -i "amc-auto" | cut -c1-80
"$PY" -X utf8 "$T/r114_model.py" "$WM" after > "$L/AD-59a-model-after.out" 2>&1 || echo "MODEL TOOL EXIT NON-ZERO"
set +e
"$PY" -X utf8 "$T/r115.py" "$RM" "$WM" --dry > "$L/AD-59a-dry-1.out" 2> "$T/r115-dry1-err.txt"
D1=$?
echo "exit $D1" >> "$L/AD-59a-dry-1.out"
set -e
echo "dry 1 exit $D1"
tail -3 "$L/AD-59a-dry-1.out" | cut -c1-400
tail -4 "$T/r115-dry1-err.txt" | cut -c1-500
date '+A end %H:%M:%S'
