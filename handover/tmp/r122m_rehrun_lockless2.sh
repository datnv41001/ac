# VARIANT «TWO runs without a lock» (made by r122m_mkreh3.py)
# VARIANT «one run without a lock» (made by r122m_mkreh2.py from r122m_rehrun.sh)
#!/usr/bin/env bash
# Run 122 (MAIN SESSION copy of r122_rehearse.sh, made by r122m_mkreh.py): the third argument 1 = REAL item files of
# tmp/r122-clone instead of the placeholder set, and (finished mode) the body of the real default-suite rehearsal log
# tmp/r122-main-w/logs/AD-59h-mainreh-2-default-1.log instead of the fictitious numbers. Below: the agent's header.
# Run 122: the records agent's rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the real
# repo at 52416d8 for every attempt: tmp/r122-records-clone, then r122-records-clone-2, -3, ... with a suffix and a note when an
# earlier attempt's folder exists), with a PLACEHOLDER set of item files (tmp/r122-placehold, built by r122_rehearse_setup.py:
# one file per path of r122-item-files.txt; the three new files carry clearly marked minimal shapes — the migration text, the
# gateway module with its eight routes, a pure test file; the patched copies carry the item's edits of the contract gate, the
# publisher, main.py and the gate test; real enough for git, ruff, the real fingerprint check/append and the targeted tests on
# SQLite), placeholder logs in the exact shapes the lock-phase scripts write (the lab arm and the default suite are placeholders;
# the fingerprint checks, the append, the sheet commit, the targeted tests on SQLite, ruff, the item commit, the dry run, the
# write, the guard, the messages and the records commit run REAL on the clone). Runs part A (rehearsal: the REAL fingerprint
# check at the head), SHEET (real amendment + commit on the clone), FP (real check APPROVABLE + real append + real SQLite tests;
# no lab up/migrate/lab arm), COMMIT (real ruff + real item commit + the committed-tree check), the dry run of r122.py (part C
# without WRITE=1, which stops for the preview reading), then part C with WRITE=1 (real write, dupecheck, shape check, guard,
# messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the fictitious lock removed, a
# fictitious release log), the spot check with its eight seeds, the labels tool and the evidence tool. No lock on the real lab,
# no lab environment, no Docker, no browser, no real release. Docker-touching steps of parts A and C are real-mode only.
# Every attempt writes its own log: tmp/r122-reh-<mode>-<n>.log (the attempt number is the second argument).
# Usage: r122_rehearse.sh <finished|running> <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"; N="${2:-1}"
case "$MODE" in finished|running) ;; *) echo "MODE WRONG: $MODE"; exit 1;; esac
REAL="${3:-}"; SRCDIR=""
exec > >(tee "$T/r122m-rehlock2-$MODE-$N${REAL:+-real}.log") 2>&1
BASE="$T/r122-records-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r122-w"; PH="$WS/tmp/r122-placehold"  # the placeholder item files live inside the rehearsal workspace (built by the setup)
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r122-records-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 52416d8 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=()
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE, attempt $N, clone $C) ==="
"$PY" -X utf8 "$T/r122_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -6 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -12 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
# the real notes of the real unfolded tally lines (the setup copied the real tally log): without them the closing refuses
[ -f "$W/tmp/r122-lockless.json" ] && cp "$W/tmp/r122-lockless.json" "$WS/tmp/r122-lockless.json"
# the variant «one run without a lock since the last closing»: a tally line and its note in the REHEARSAL workspace only
echo "$(date '+%Y-%m-%dT%H:%M:%S') BLOCKED AD-59" >> "$WS/logs/run-tally.log"
"$PY" -X utf8 "$T/r122m_locknote.py" "$SM" --rehearsal "$(tail -1 "$WS/logs/run-tally.log")" || { echo "LOCKLESS SETUP FAILED"; exit 1; }
echo "lockless variant: $(tail -1 "$WS/logs/run-tally.log") | folded before: $(cat "$WS/logs/run-tally.folded")"
sleep 1; echo "$(date '+%Y-%m-%dT%H:%M:%S') BLOCKED AD-59" >> "$WS/logs/run-tally.log"
"$PY" -X utf8 "$T/r122m_locknote.py" "$SM" --rehearsal "$(tail -1 "$WS/logs/run-tally.log")" || { echo "LOCKLESS SETUP FAILED"; exit 1; }
echo "lockless variant 2: $(tail -n 2 "$WS/logs/run-tally.log" | tr "\n" ";") | folded before: $(cat "$WS/logs/run-tally.folded")"
SRCDIR="$PH"
if [ "$REAL" = "1" ]; then
  SRCDIR="$T/r122-clone"  # the REAL item files; the rehearsal clone records its own fingerprint
  REALDEF="$T/r122-main-w/logs/AD-59h-mainreh-2-default-1.log"
  if [ "$MODE" = "finished" ] && grep -q "^pytest exit=0" "$REALDEF" 2>/dev/null; then
    { head -1 "$WS/logs/AD-59h-default-1.log"; tail -n +2 "$REALDEF"; } > "$WS/logs/AD-59h-default-1.new" \
      && mv "$WS/logs/AD-59h-default-1.new" "$WS/logs/AD-59h-default-1.log"
    echo "default-suite placeholder body replaced by the REAL rehearsal log of the main session: $(tail -2 "$REALDEF" | head -1 | cut -c1-120)"
  else
    echo "the placeholder default log stands (mode $MODE, real log exit: $(tail -1 "$REALDEF" 2>/dev/null | cut -c1-40))"
  fi
fi
echo "item files taken from: $SRCDIR"
echo "=== part A (rehearsal: the REAL fingerprint check at the head) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r122_a.sh" 2>&1 | tail -5 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== SHEET (real amendment + commit on the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r122_sheet.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "SHEET FAILED"; exit 1; }
echo "=== FP (real check APPROVABLE + real append + real targeted tests on SQLite) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r122_fp.sh" 2>&1 | tail -12 | cut -c1-220 || { echo "PART FP FAILED"; exit 1; }
echo "=== the lab placeholder takes the REAL numbers of the SQLite run and the sheet commit (before COMMIT reads them) ==="
SHEET7="$(tr -d '[:space:]' < "$WS/tmp/r122-sheet-commit.txt")"
"$PY" -X utf8 "$T/r122_rehearse_setup.py" "$WM" "$CM" --lab-recheck "$SHEET7" || { echo "LAB RECHECK FAILED"; exit 1; }
echo "=== COMMIT (real ruff + real item commit + the committed-tree check) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r122_commit.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
CODE7="$(tr -d '[:space:]' < "$WS/tmp/r122-item-commit-rehearsal.txt")"
# the real logs of this rehearsal are re-stamped in the order of the lock phase (the fictitious lock of the setup starts earlier
# than the real steps run; the ordering assert «the fingerprint is recorded before the migrate» must read a true order)
"$PY" -X utf8 "$T/r122_rehearse_setup.py" "$WM" "$CM" --default-tree "$CODE7" || { echo "DEFAULT TREE REWRITE FAILED"; exit 1; }
"$PY" -X utf8 "$T/r122_rehearse_setup.py" "$WM" "$CM" --restamp || { echo "RE-STAMP FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r122.py r122_messages.py r122_sheet.py r122_spotcheck.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "lab placeholder rewritten: tree $SHEET7+part3; item commit $CODE7; default tree $CODE7"
head -1 "$WS/logs/AD-59h-lab-1.log" | cut -c1-160; head -1 "$WS/logs/AD-59h-default-1.log" | cut -c1-160
echo "=== dry run of r122.py ($MODE) — part C without WRITE=1 stops here for the preview reading ==="
MODEARG=""; [ "$MODE" = "running" ] && MODEARG="MODE=running"
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 bash "$T/r122_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r122_preview.txt" | sed 's/^/preview lines: /'
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r122_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59h-release.log"
echo "=== spot check ($MODE) ==="
"$PY" -X utf8 "$WS/tmp/r122_spotcheck.py" "$CM" "$SM" 2>&1 | tail -34 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go red; plantability asserted by the tool; seeds 4 and 6 exercise the floor rows and run in the finished mode only) ==="
for s in 1 2 3 4 5 6 7 8; do
  if { [ "$s" = "4" ] || [ "$s" = "6" ]; } && [ "$MODE" != "finished" ]; then echo "seed $s skipped (needs the finished mode)"; continue; fi
  "$PY" -X utf8 "$WS/tmp/r122_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59h-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59h-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== labels and evidence (post-release tools on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r122_labels.py" "$C/docs/AMC-AUTO-DEV-LEDGER.md" "$WS/logs/AD-59h-release.log" "$WS/logs/AD-59h-lock.txt" || { echo "LABELS FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r122_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal ($MODE, attempt $N) end %H:%M:%S"
