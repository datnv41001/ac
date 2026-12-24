#!/usr/bin/env bash
# Run 117: the reviewer's rehearsal of the whole records chain on the scratch clone of the records agent ($W/tmp/r117-records-clone),
# with the REAL changed app/billing.py of the code clone, the three agent usage files of run 116 under this run's names
# (placeholders), and placeholder logs in the exact shapes of the real run. Builds the temporary workspace, runs part A
# (rehearsal: sheet commit + item files + targeted tests on SQLite + red-log copy), part LAB (rehearsal: the REAL fingerprint
# check/append of scripts/auto_runtime_lock.py on the clone's tree), part COMMIT (rehearsal: real ruff + the item commit), the dry
# run of r117.py, the reading copy of every changed row, then part C (rehearsal: real write on the clone, guard, messages, records
# commit). No lock, no lab, no Docker, no browser, no release. Docker-touching steps of part A and part C are real-mode only.
# Usage: r117_rehearse.sh <finished|running>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"
C="$T/r117-records-clone"; WS="$T/r117-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
[ -e "$C/.git" ] && [ "$(git -C "$C" rev-parse --show-toplevel)" = "$(cygpath -m "$C")" ] || { echo "NOT THE SCRATCH CLONE"; exit 1; }
case "$C" in *"/tmp/r117-records-clone") ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
[ -f "$T/r117-clone/app/billing.py" ] || { echo "THE REAL CHANGED app/billing.py IS MISSING IN THE CODE CLONE"; exit 1; }
cd "$C" || exit 1
git reset -q --hard a41a73b && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=()
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE) ==="
"$PY" -X utf8 "$T/r117_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" | tail -6 | cut -c1-200
# --- main session: the REAL input shape of run 117 (no code agent: the main session wrote the page on the code clone; the real
# usage files of the two agents; the seven red runs of the clone that came from the test side)
rm -f "$WS/tmp/r117-code-agent-meta.json"
printf '{"red": 1, "green": 1, "new_page_red_runs": 7, "new_page_red_test_side": 4, "new_page_red_page_side": 3}
' > "$WS/tmp/r117-journey-clone.json"
cp "$T/r117-agent-meta.json" "$WS/tmp/r117-agent-meta.json"; cp "$T/r117-records-agent-meta.json" "$WS/tmp/r117-records-agent-meta.json"
echo "real input shape set: code agent file removed, journey clone json rewritten, two real usage files copied"
echo "=== part A (rehearsal) ==="
REDLOG="$WS/logs/AD-59c-journey-red.log" SRC="$WS/stubs-src" R="$C" WS="$WS" REHEARSAL=1 bash "$T/r117_a.sh" 2>&1 | tail -14 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== part LAB (rehearsal: the real fingerprint check/append on the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r117_lab.sh" 2>&1 | grep -v "^recorded digests" | tail -12 | cut -c1-220 || { echo "PART LAB FAILED"; exit 1; }
echo "=== part COMMIT (rehearsal) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r117_commit.sh" 2>&1 | tail -8 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
"$PY" -X utf8 "$T/r117_rec_patchlog.py" "$WM" "$CM" | cut -c1-160
for n in run_close.py run_docs_lib.py r117.py r117_sheet.py r117_messages.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== dry run of r117.py ($MODE) ==="
RUNARG=""; [ "$MODE" = "running" ] && RUNARG="--suite-running"
"$PY" -X utf8 "$T/r117.py" "$CM" "$SM" --dry $RUNARG > "$WS/logs/AD-59c-dry-1.out" 2> "$WS/tmp/dry-err.txt"; D=$?
echo "dry run exit $D"; tail -2 "$WS/logs/AD-59c-dry-1.out" | cut -c1-300; tail -4 "$WS/tmp/dry-err.txt" | cut -c1-400
[ "$D" -eq 0 ] || { echo "DRY RUN FAILED"; exit 1; }
cp "$WS/tmp/r117_preview.txt" "$WS/tmp/r117-preview-$MODE.txt"
"$PY" -X utf8 "$T/r106_readdelta.py" "$CM" "$WS/tmp/r117_preview.txt" "$WS/tmp/r117-readdelta-$MODE.txt" | cut -c1-200
echo "=== part C (rehearsal: real write on the clone, no backup, no release) ==="
R="$C" WS="$WS" REHEARSAL=1 MODE="$MODE" bash "$T/r117_c.sh" 2>&1 | tail -16 | cut -c1-240 || { echo "PART C FAILED"; exit 1; }
date "+rehearsal ($MODE) end %H:%M:%S"
