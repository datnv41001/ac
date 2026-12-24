#!/usr/bin/env bash
# Run 123: the RECORDS-AGENT rehearsal with the REAL page inputs — the third argument 1 = the REAL item files of tmp/r123-clone
# (requires tmp/r123-page-report.txt to exist), the real sheet texts, observations and screenshots of tmp/r123-w and tmp/r123-page.
# The lock phase runs exactly as in r123_rehearse.sh; only the sources of the copied inputs change. The verify log of the main
# session (tmp/r123-w/logs/AD-59i-page-main-verify.log) and the clone default-suite log stay where they are: NEITHER is a run log
# and neither is copied into any $W/logs.
# Usage: r123rec_rehrun.sh <finished|running> <attempt n> 1
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"; N="${2:-1}"; REAL="${3:-}"
case "$MODE" in finished|running) ;; *) echo "MODE WRONG: $MODE"; exit 1;; esac
[ "$REAL" = "1" ] || { echo "ARGUMENT 3 MUST BE 1 (this is the REAL-inputs runner); for placeholders use r123_rehearse.sh"; exit 1; }
[ -e "$T/r123-page-report.txt" ] || { echo "REFUSED: tmp/r123-page-report.txt does not exist yet — rehearse with placeholders (r123_rehearse.sh)"; exit 1; }
exec > >(tee "$T/r123rec-reh-$MODE-$N-real.log") 2>&1
BASE="$T/r123-records-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r123-recw"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r123-records-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 5e78f8f && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=(--real)
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE, attempt $N, REAL item files, clone $C) ==="
"$PY" -X utf8 "$T/r123_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -10 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -14 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
SRCDIR="$T/r123-clone"
echo "item files taken from: $SRCDIR (REAL)"
echo "=== part A (rehearsal: the REAL fingerprint check at the head) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r123_a.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== SHEET (real amendment + commit on the clone, real page texts) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r123_sheet.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "SHEET FAILED"; exit 1; }
SHEET7="$(tr -d '[:space:]' < "$WS/tmp/r123-sheet-commit.txt")"
echo "=== COPY (the four REAL item files, sha256 compared, fp check APPROVED) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r123_copy.sh" 2>&1 | tail -8 | cut -c1-220 || { echo "PART COPY FAILED"; exit 1; }
echo "=== the journey placeholder takes the REAL sheet commit ==="
"$PY" -X utf8 "$T/r123_rehearse_setup.py" "$WM" "$CM" --journey-tree "$SHEET7" || { echo "JOURNEY TREE REWRITE FAILED"; exit 1; }
echo "=== ruff for real on the clone (the real run runs it inside r123_journey.sh; this rehearsal has no browser step) ==="
"$PY" -m ruff check app tests migrations scripts > "$WS/logs/AD-59i-ruff.log" 2>&1; RF=$?
tail -2 "$WS/logs/AD-59i-ruff.log" | cut -c1-200
[ "$RF" -eq 0 ] && grep -q "All checks passed!" "$WS/logs/AD-59i-ruff.log" || { echo "RUFF FAILED ($RF)"; exit 1; }
echo "=== COMMIT (real item commit + the committed-tree check) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r123_commit.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
CODE7="$(tr -d '[:space:]' < "$WS/tmp/r123-item-commit-rehearsal.txt")"
"$PY" -X utf8 "$T/r123_rehearse_setup.py" "$WM" "$CM" --default-tree "$CODE7" || { echo "DEFAULT TREE REWRITE FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r123.py r123_messages.py r123_sheet.py r123_spotcheck.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "journey tree $SHEET7+page; item commit $CODE7; default tree $CODE7"
echo "=== dry run of r123.py ($MODE, REAL page) — part C without WRITE=1 stops here for the preview reading ==="
MODEARG=""; [ "$MODE" = "running" ] && MODEARG="MODE=running"
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 bash "$T/r123_c.sh" 2>&1 | tail -8 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r123_preview.txt" | sed 's/^/preview lines: /'
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r123_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59i-release.log"
echo "=== spot check ($MODE, REAL page) ==="
"$PY" -X utf8 "$WS/tmp/r123_spotcheck.py" "$CM" "$SM" 2>&1 | tail -30 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds ==="
for s in 1 2 3 4 5 6 7 8 9; do
  if [ "$s" = "4" ] && [ "$MODE" != "finished" ]; then echo "seed 4 skipped (needs the finished mode)"; continue; fi
  "$PY" -X utf8 "$WS/tmp/r123_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59i-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59i-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== labels and evidence ==="
"$PY" -X utf8 "$WS/tmp/r123_labels.py" "$C/docs/AMC-AUTO-DEV-LEDGER.md" "$WS/logs/AD-59i-release.log" "$WS/logs/AD-59i-lock.txt" || { echo "LABELS FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r123_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal REAL ($MODE, attempt $N) end %H:%M:%S"
