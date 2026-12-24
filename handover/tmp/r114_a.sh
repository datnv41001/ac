#!/usr/bin/env bash
# Run 114, part A (under the lock): take the lock, the checks of the head of the run, patch the three documents, check them, commit
# them on their own, check again, then the first dry run of the closing script. The token is never printed.
set -euo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; E="$W/evidence/AD-60"; R="$W/main"
WM="$(cygpath -m "$W")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
DOCS="docs/IMPLEMENTATION_STATUS.md docs/INFLUENCE-OPERATIONS.md docs/PR9-TRACEABILITY.md"
cd "$R"
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "70830ea" ] || { echo "HEAD MOVED"; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
date '+A start %H:%M:%S'
set +e
"$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-60 > "$L/AD-60u-run-begin.out" 2> "$L/AD-60u-run-begin.err"
RB=$?
set -e
echo "run-begin exit $RB"
[ "$RB" -eq 0 ] || { echo "run-begin failed; STALE lines: $(grep -c STALE "$L/AD-60u-run-begin.out")"; exit 1; }
date '+lock taken %H:%M:%S'
"$PY" -X utf8 "$T/r106_lockcopy.py" "$W/lab/RUN.lock" "$L/AD-60u-lock.txt"
"$PY" -X utf8 "$T/r114_model.py" "$WM" before > "$L/AD-60u-model-before.out" 2>&1 || echo "MODEL TOOL EXIT NON-ZERO (model container running?)"
"$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/AD-60u-automation.log" 2>&1 || echo "automation check exit $?"
echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/AD-60u-automation.log")"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$T/r114-fpcheck.out" 2>&1 || echo "runtime lock check exit $?"
grep "RESULT" "$T/r114-fpcheck.out" || tail -2 "$T/r114-fpcheck.out"
git status --short --branch
git log -3 --oneline | cut -c1-100
git diff --stat
git diff --cached --stat
docker ps --format '{{.Names}} {{.Status}}' | grep -i "amc-auto" | cut -c1-80
"$PY" -X utf8 "$T/r114_patch_docs.py" "$RM" > "$T/r114-patch-write.out" 2>&1 || { tail -4 "$T/r114-patch-write.out"; echo "PATCH FAILED"; exit 1; }
tail -1 "$T/r114-patch-write.out"
set +e
"$PY" -X utf8 "$T/r114_doccheck.py" "$RM" > "$T/r114-doccheck-pre.out" 2>&1
DC1=$?
set -e
tail -1 "$T/r114-doccheck-pre.out"
[ "$DC1" -eq 0 ] || { grep -a "^FAIL\|Traceback" "$T/r114-doccheck-pre.out" | head -5; echo "DOCCHECK BEFORE COMMIT FAILED"; exit 1; }
"$PY" -X utf8 "$T/r114_messages.py" item "$TM/r114-doccheck-pre.out"
git add $DOCS
git commit -q -F "$T/r114-commit-msg-item.txt"
git log -1 --format='%h %ci %s' | cut -c1-120
set +e
"$PY" -X utf8 "$T/r114_doccheck.py" "$RM" > "$T/r114-doccheck-post.out" 2>&1
DC2=$?
set -e
tail -1 "$T/r114-doccheck-post.out"
[ "$DC2" -eq 0 ] || { echo "DOCCHECK AFTER COMMIT FAILED"; exit 1; }
cmp "$T/r114-doccheck-pre.out" "$T/r114-doccheck-post.out" && echo "doccheck before == after"
cp "$T/r114-doccheck-post.out" "$E/doccheck-114.txt"
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" $DOCS > "$L/AD-60u-docshape-doc.out"
echo "item documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/AD-60u-docshape-doc.out")"
"$PY" -X utf8 "$T/r114_model.py" "$WM" after > "$L/AD-60u-model-after.out" 2>&1 || echo "MODEL TOOL EXIT NON-ZERO"
set +e
"$PY" -X utf8 "$T/r114.py" "$RM" "$WM" --dry > "$L/AD-60u-dry-1.out" 2> "$T/r114-dry1-err.txt"
D1=$?
echo "exit $D1" >> "$L/AD-60u-dry-1.out"
set -e
echo "dry 1 exit $D1"
tail -3 "$L/AD-60u-dry-1.out" | cut -c1-400
tail -4 "$T/r114-dry1-err.txt" | cut -c1-500
git status --short --branch
date '+A end %H:%M:%S'
