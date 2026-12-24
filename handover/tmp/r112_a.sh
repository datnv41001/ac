#!/usr/bin/env bash
# Run 112, part A (under the lock): take the lock, the checks of the head of the run, patch the two status documents, check them,
# commit them on their own, check again, then the first dry run of the closing script. The token is never printed.
set -euo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; E="$W/evidence/AD-60"; R="$W/main"
WM="$(cygpath -m "$W")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R"
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "9e87ea2" ] || { echo "HEAD MOVED"; exit 1; }
date '+A start %H:%M:%S'
set +e
"$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-60 > "$L/AD-60s-run-begin.out" 2> "$L/AD-60s-run-begin.err"
RB=$?
set -e
echo "run-begin exit $RB"
[ "$RB" -eq 0 ] || { echo "run-begin failed; STALE lines: $(grep -c STALE "$L/AD-60s-run-begin.out")"; exit 1; }
date '+lock taken %H:%M:%S'
"$PY" -X utf8 "$T/r106_lockcopy.py" "$W/lab/RUN.lock" "$L/AD-60s-lock.txt"
"$PY" -X utf8 "$T/r112_model.py" "$WM" before > "$L/AD-60s-model-before.txt"
"$PY" -X utf8 "$T/automation_check.py" "C:/Users/PC/.zcode/v2/tasks-index.sqlite" "$RM/docs/AMC-AUTO-DEV-INSTRUCTIONS.md" automation-f9c20095-e65b-4316-b0b4-5ddb11318ba1 > "$L/AD-60s-automation.log"
echo "automation IDENTICAL lines: $(grep -c IDENTICAL "$L/AD-60s-automation.log")"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$T/r112-fpcheck.out"
grep "RESULT" "$T/r112-fpcheck.out"
git status --short --branch
git log -3 --oneline | cut -c1-100
git diff --stat
git diff --cached --stat
"$PY" -X utf8 "$T/r112_patch_status.py" "$RM" "$WM" --write > "$T/r112-patch-write.out"
tail -1 "$T/r112-patch-write.out"
"$PY" -X utf8 "$T/r112_doccheck.py" "$RM" "$WM" "$TM/r112-doccheck-pre.out" > "$L/AD-60s-doccheck-pre.log"
tail -1 "$L/AD-60s-doccheck-pre.log"
cp "$T/r112-impl-spans.out" "$T/r112-rehearsal-impl-spans.out"
cp "$T/r112-pr9-spans.out" "$T/r112-rehearsal-pr9-spans.out"
"$PY" -X utf8 "$T/r112_wordspans.py" "$RM" "$RM/docs/IMPLEMENTATION_STATUS.md" "$TM/r112-impl-spans.out"
"$PY" -X utf8 "$T/r112_wordspans.py" "$RM" "$RM/docs/PR9-TRACEABILITY.md" "$TM/r112-pr9-spans.out"
cat "$T/r112-impl-spans.out" "$T/r112-pr9-spans.out" > "$T/r112-doc-spans.out"
cmp "$T/r112-doc-spans.out" <(cat "$T/r112-rehearsal-impl-spans.out" "$T/r112-rehearsal-pr9-spans.out") && echo "spans equal the rehearsal"
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/IMPLEMENTATION_STATUS.md docs/PR9-TRACEABILITY.md > "$L/AD-60s-docshape-pre.out"
git add docs/IMPLEMENTATION_STATUS.md docs/PR9-TRACEABILITY.md
git commit -q -F "$T/r112-commit-msg-doc.txt"
git log -1 --format='%h %ci %s' | cut -c1-120
"$PY" -X utf8 "$T/r112_doccheck.py" "$RM" "$WM" "$TM/r112-doccheck-post.out" > "$L/AD-60s-doccheck.out"
tail -1 "$L/AD-60s-doccheck.out"
cp "$TM/r112-doccheck-post.out" "$E/doccheck-112.txt"
cmp "$T/r112-doccheck-pre.out" "$T/r112-doccheck-post.out" && echo "doccheck before == after"
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/IMPLEMENTATION_STATUS.md docs/PR9-TRACEABILITY.md > "$L/AD-60s-docshape-doc.out"
grep -c "unterminated': 0" "$L/AD-60s-docshape-doc.out"
"$PY" -X utf8 "$T/r112_model.py" "$WM" after > "$L/AD-60s-model-after.txt"
set +e
"$PY" -X utf8 "$T/r112.py" "$RM" "$WM" --dry --agent-meta "$TM/r112-agent-meta.json" > "$L/AD-60s-dry-1.out" 2> "$T/r112-dry1-err.txt"
echo "dry 1 exit $?"
set -e
tail -2 "$L/AD-60s-dry-1.out" | cut -c1-300
tail -2 "$T/r112-dry1-err.txt" | cut -c1-300
git status --short --branch
date '+A end %H:%M:%S'
