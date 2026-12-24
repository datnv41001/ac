#!/usr/bin/env bash
# Run 123, part A (under the lock): take the lock with --item AD-59 (output NEVER printed: it goes to
# logs/AD-59i-run-begin.out, only the exit code is printed; the lock copy is masked by r116_lockcopy.py), the automation-log
# comparison, then the runtime fingerprint CHECK at the head of the run. No file under app/ or migrations/ changes in this
# run, so NO fingerprint is recorded anywhere in run 123 and the check must print APPROVED at 5e78f8f. The script says
# «không fingerprint mới — fingerprint runtime giữ <12 hex>» with the newest key read from the lock record.
# Rehearsal on a clone (no lock, no automation check): R=<clone> WS=<temp W> REHEARSAL=1 bash r123_a.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59i
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
if [ "${REHEARSAL:-0}" != "1" ]; then
  [ "$(git rev-parse --short HEAD)" = "5e78f8f" ] || { echo "HEAD MOVED"; exit 1; }
fi
mapfile -t FILES < "$T/r123-item-files.txt" || exit 1
[ "${#FILES[@]}" -eq 4 ] || { echo "ITEM LIST WRONG: ${#FILES[@]}"; exit 1; }
for f in "${FILES[@]}"; do [ -f "${SRC:-$T/r123-clone}/$f" ] || { echo "NOT IN ${SRC:-$T/r123-clone}: $f"; exit 1; }; done
date '+A start %H:%M:%S'
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: no lock taken, no automation check"
else
  [ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT"; exit 1; }
  [ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
  "$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-59 > "$L/$LB-run-begin.out" 2> "$L/$LB-run-begin.err"; RB=$?
  echo "run-begin exit $RB"
  if [ "$RB" -ne 0 ]; then
    if [ "$RB" -eq 3 ]; then echo "ANOTHER RUN HOLDS THE LOCK (exit 3) — STOP"; else echo "run-begin failed ($RB)"; fi
    exit 1
  fi
  date '+lock taken %H:%M:%S'
  "$PY" -X utf8 "$T/r116_lockcopy.py" "$W/lab/RUN.lock" "$L/$LB-lock.txt" AD-59 || exit 1
  "$PY" -X utf8 "$T/r116_model.py" "$WM" before "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"  # the before-measure of the model calls, once, right after the lock (the agent's script never took it; r123.py reads both files)
  "$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/$LB-automation.log" 2>&1 || echo "automation check exit $?"
  echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/$LB-automation.log")"
fi
# ---- the runtime fingerprint check of the head of the run: APPROVED expected; NO append happens anywhere in run 123
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fpcheck-head.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$L/$LB-fpcheck-head.out"
grep -q "RESULT: APPROVED" "$L/$LB-fpcheck-head.out" || { echo "FINGERPRINT NOT APPROVED AT THE HEAD OF THE RUN — STOP"; exit 1; }
ls "$L"/"$LB"-fp-append*.out >/dev/null 2>&1 && { echo "AN APPEND LOG ALREADY EXISTS — run 123 records NO fingerprint"; exit 1; }
FP12="$("$PY" -X utf8 "$T/r123_fp12.py" migrations/registry-runtime.lock.json)"
[ -n "$FP12" ] || { echo "LOCK RECORD UNREADABLE"; exit 1; }
[ "$FP12" = "e7000ae9da77" ] || { echo "NEWEST FINGERPRINT IS $FP12, NOT e7000ae9da77 — STOP"; exit 1; }
echo "không fingerprint mới — fingerprint runtime giữ \`$FP12\`"
date '+A end %H:%M:%S'
