#!/usr/bin/env bash
# Run 118: the reviewer's rehearsal of the whole records chain on the scratch clone of the records agent ($W/tmp/r118-records-clone,
# built with `git clone --shared` of the real repo at 3e48298), with the REAL changed tests/test_billing_invoicing.py of the code
# clone ($W/tmp/r118-clone), placeholder logs in the exact shapes of the real run, and the agent usage file placeholder under this
# run's name. Runs part A (rehearsal: the REAL fingerprint check + the REAL targeted tests on SQLite + the item file copy), part
# LAB (rehearsal: the REAL fingerprint check; the mutation driver runs ONCE as a smoke test with --only=3 --control WITHOUT the
# lab environment — the aggregate placeholder log stands for the real ten-mutant measurement), part COMMIT (rehearsal: real ruff +
# the item commit with the real subject), the dry run of r118.py, the reading copy of every changed row, part C (rehearsal: real
# write on the clone, guard, messages, records commit), then — with the release SIMULATED (backup/HEAD.txt updated, the fictitious
# lock removed, a fictitious release log) — the spot check, the labels tool and the evidence tool. No lock on the real lab, no lab
# environment, no Docker, no browser, no real release. Docker-touching steps of part A and part C are real-mode only.
# Usage: r118_rehearse.sh <finished|running>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"
C="$T/r118-records-clone"; WS="$T/r118-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r118-records-clone") ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
[ -f "$T/r118-clone/tests/test_billing_invoicing.py" ] || { echo "THE REAL CHANGED TEST FILE IS MISSING IN THE CODE CLONE"; exit 1; }
if [ ! -e "$C/.git" ]; then
  git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
fi
cd "$C" || exit 1
git reset -q --hard 3e48298 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=()
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE) ==="
"$PY" -X utf8 "$T/r118_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -6 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; exit 1; }
rm -f "$WS-setup.log"
echo "=== part A (rehearsal) ==="
SRC="$T/r118-clone" R="$C" WS="$WS" REHEARSAL=1 bash "$T/r118_a.sh" 2>&1 | tail -12 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== mutation driver smoke run on the clone (no lab env: mutant 3 killed on SQLite, race/lost-issue controls skip) ==="
"$PY" -X utf8 "$WS/tmp/r118_mutate.py" "$CM" "$SM" --only=3 --control > "$WS/logs/AD-59d-mutate-smoke.log" 2>&1
echo "smoke exit $? (1 expected: the lab-only controls skip without the lab)"; grep -E "^mutation |^control |^RESULT" "$WS/logs/AD-59d-mutate-smoke.log" | cut -c1-160
[ "$(git status --porcelain | wc -l | tr -d ' ')" = "1" ] || { echo "SMOKE LEFT AN UNEXPECTED TREE"; git status --short; exit 1; }
echo "=== part LAB (rehearsal: the real fingerprint check on the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r118_lab.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART LAB FAILED"; exit 1; }
echo "=== part COMMIT (rehearsal) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r118_commit.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r118.py r118_messages.py r118_mutate.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
sed -i "1s/^tree [0-9a-f]* uncommitted=0/tree $(git -C "$C" rev-parse --short HEAD) uncommitted=0/" "$WS/logs/AD-59d-default-1.log"
head -1 "$WS/logs/AD-59d-default-1.log" | cut -c1-140
echo "=== dry run of r118.py ($MODE) ==="
RUNARG=""; [ "$MODE" = "running" ] && RUNARG="--suite-running"
"$PY" -X utf8 "$WS/tmp/r118.py" "$CM" "$SM" --dry $RUNARG > "$WS/logs/AD-59d-dry-1.out" 2> "$WS/tmp/dry-err.txt"; D=$?
echo "dry run exit $D"; tail -2 "$WS/logs/AD-59d-dry-1.out" | cut -c1-300; tail -4 "$WS/tmp/dry-err.txt" | cut -c1-400
[ "$D" -eq 0 ] || { echo "DRY RUN FAILED"; exit 1; }
cp "$WS/tmp/r118_preview.txt" "$WS/tmp/r118-preview-$MODE.txt"
"$PY" -X utf8 "$T/r106_readdelta.py" "$C" "$WS/tmp/r118_preview.txt" "$WS/tmp/r118-readdelta-$MODE.txt" | cut -c1-200
echo "=== part C (rehearsal: real write on the clone, no backup, no release) ==="
R="$C" WS="$WS" REHEARSAL=1 MODE="$MODE" bash "$T/r118_c.sh" 2>&1 | tail -16 | cut -c1-240 || { echo "PART C FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59d-release.log"
echo "=== spot check ($MODE) ==="
"$PY" -X utf8 "$WS/tmp/r118_spotcheck.py" "$CM" "$SM" 2>&1 | tail -30 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== labels and evidence (post-release tools on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r118_labels.py" "$C/docs/AMC-AUTO-DEV-LEDGER.md" "$WS/logs/AD-59d-release.log" "$WS/logs/AD-59d-lock.txt" || { echo "LABELS FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r118_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal ($MODE) end %H:%M:%S"
