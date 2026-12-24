#!/usr/bin/env bash
# Run 124: the records agent's rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the real
# repo at cc8bc9c for every attempt: tmp/r124-records-clone, then r124-records-clone-2, -3, ... with a suffix and a note when an
# earlier attempt's folder exists), with the REAL item files of tmp/r124-clone (the main session's code clone at 20f72eb).
# Placeholder logs in the exact shapes the lock-phase scripts write (the lab arm is a placeholder rewritten from the real SQLite
# run; the default suite body is the main session's REAL rehearsal log on the final clone tree; the fingerprint checks, the
# append, the sheet commit, the targeted tests on SQLite, ruff, the item commit, the dry run, the write, the guard, the messages
# and the records commit run REAL on the clone). Runs part A (rehearsal: the REAL fingerprint check at the head), SHEET (real
# amendment + commit on the clone, the main session's tool in REHEARSAL mode), FP (real check APPROVABLE + real append + real
# SQLite tests; no lab up/migrate/lab arm), COMMIT (real ruff + real item commit + the committed-tree check), the dry run of
# r124.py (part C without WRITE=1, which stops for the preview reading), then part C with WRITE=1 (real write, dupecheck, shape
# check, guard, messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the fictitious lock
# removed, a fictitious release log), the spot check with its six seeds, the labels tool and the evidence tool. No lock on the
# real lab, no lab environment, no Docker, no browser, no real release.
# Every attempt writes its own log: tmp/r124rec-reh-<mode>-<n>-real.log.
# Usage: r124rec_rehrun.sh <finished|running> <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"; N="${2:-1}"
case "$MODE" in finished|running) ;; *) echo "MODE WRONG: $MODE"; exit 1;; esac
exec > >(tee "$T/r124rec-reh-$MODE-$N-real.log") 2>&1
BASE="$T/r124-records-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r124-agent-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r124-records-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard cc8bc9c && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=()
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE, attempt $N, REAL item files, clone $C) ==="
"$PY" -X utf8 "$T/r124_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -12 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -16 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
SRCDIR="$T/r124-clone"
echo "item files taken from: $SRCDIR (REAL)"
echo "=== part A (rehearsal: the REAL fingerprint check at the head) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r124_a.sh" 2>&1 | tail -5 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== SHEET (real amendment + commit on the clone, the main session's tool in REHEARSAL mode) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r124_sheet.sh" 2>&1 | tail -8 | cut -c1-220 || { echo "SHEET FAILED"; exit 1; }
SHEET7="$(tr -d '[:space:]' < "$WS/tmp/r124-sheet-commit.txt")"
echo "=== FP (real check APPROVABLE + real append no. 222 + real targeted tests on SQLite) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r124_fp.sh" 2>&1 | tail -12 | cut -c1-220 || { echo "PART FP FAILED"; exit 1; }
echo "=== the lab placeholder takes the REAL numbers of the SQLite run and the sheet commit ==="
"$PY" -X utf8 "$T/r124_rehearse_setup.py" "$WM" "$CM" --lab-recheck "$SHEET7" || { echo "LAB RECHECK FAILED"; exit 1; }
echo "=== COMMIT (real ruff + real item commit + the committed-tree check) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r124_commit.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
CODE7="$(tr -d '[:space:]' < "$WS/tmp/r124-item-commit-rehearsal.txt")"
"$PY" -X utf8 "$T/r124_rehearse_setup.py" "$WM" "$CM" --default-tree "$CODE7" || { echo "DEFAULT TREE REWRITE FAILED"; exit 1; }
"$PY" -X utf8 "$T/r124_rehearse_setup.py" "$WM" "$CM" --restamp || { echo "RE-STAMP FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r124.py r124_messages.py r124_sheet.py r124_spotcheck.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "lab tree $SHEET7+note; item commit $CODE7; default tree $CODE7"
head -1 "$WS/logs/AD-59j-lab-1.log" | cut -c1-160; head -1 "$WS/logs/AD-59j-default-1.log" | cut -c1-160
echo "=== dry run of r124.py ($MODE) — part C without WRITE=1 stops here for the preview reading ==="
MODEARG=""; [ "$MODE" = "running" ] && MODEARG="MODE=running"
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 bash "$T/r124_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r124_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-59j-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -20 "$WS/logs/AD-59j-dry-1.out" | cut -c1-240; exit 1; }
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r124_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59j-release.log"
echo "=== spot check ($MODE, REAL item files) ==="
"$PY" -X utf8 "$WS/tmp/r124_spotcheck.py" "$CM" "$SM" 2>&1 | tail -30 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the six seeds (each must go red; seed 4 needs the finished mode) ==="
for s in 1 2 3 4 5 6; do
  if [ "$s" = "4" ] && [ "$MODE" != "finished" ]; then echo "seed 4 skipped (needs the finished mode)"; continue; fi
  "$PY" -X utf8 "$WS/tmp/r124_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59j-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59j-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== labels and evidence (post-release tools on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r124_labels.py" "$C/docs/AMC-AUTO-DEV-LEDGER.md" "$WS/logs/AD-59j-release.log" "$WS/logs/AD-59j-lock.txt" || { echo "LABELS FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r124_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal REAL ($MODE, attempt $N) end %H:%M:%S"
