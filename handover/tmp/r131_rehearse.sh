#!/usr/bin/env bash
# Run 131 (records agent): the rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the
# real repo at 88b5a33 for every attempt: tmp/r131-rec-clone, then r131-rec-clone-2, -3, ...), with the REAL inputs of the
# run (the texts of the main session, the facts files of the review-facts agent, the item files/marker/matrix rows of the
# tests agent and the REAL tests clone tmp/r131-clone; placeholders only for what does not exist yet). Placeholder logs in
# the exact shapes the lock-phase scripts write (the lab arm and the mutation driver are NEVER run in a rehearsal — their
# placeholders stand; the default suite runs REAL on the clone). The REAL steps: part A (the fingerprint check), part ITEM
# (copy, sha256 against the marker, ruff, targeted tests on SQLite, the item commit, the tree equality, the committed-tree
# check), the lab recheck of the placeholder, the default suite, part C dry (facts -> fill -> --dry, stops for the preview
# reading), part C WRITE=1 (matrix rows, write, dupecheck, doc shape of FOUR documents, guard, messages, records commit),
# then, with the release SIMULATED (backup/HEAD updated, the fictitious lock removed, a fictitious release log), the spot
# check with its seeds, the previewdiff, the evidence tool. No lock on the real lab, no lab environment, no Docker, no
# browser, no real release, no migrate anywhere. Every attempt writes its own log: tmp/r131rec-reh-<mode>-<n>-real.log.
# Usage: r131_rehearse.sh <item|noitem> <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-item}"; N="${2:-1}"
case "$MODE" in item|noitem) ;; *) echo "MODE WRONG: $MODE"; exit 1;; esac
exec > >(tee "$T/r131rec-reh-$MODE-$N-real.log") 2>&1
BASE="$T/r131-rec-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r131-rec-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r131-rec-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 88b5a33 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
echo "=== REAL-MODE-SHAPE check of r131_item.sh (REHEARSAL unset, WS unset, a sandbox W; the script must reach a legitimate check failure, never «unbound variable») ==="
SBX="$T/r131-rec-w-sandbox"; rm -rf "$SBX"; mkdir -p "$SBX/logs" "$SBX/lab" "$SBX/tmp" "$SBX/evidence"
printf 'item=AD-61\nstarted=2026-12-18T13:00:00\ntoken=<masked 32 chars>\n' > "$SBX/logs/AD-61b-lock.txt"
( cd "$T/r131-rec-clone" 2>/dev/null || cd "$C"; R="$(pwd -W 2>/dev/null || pwd)" bash "$T/r131_item.sh" 2>&1 | tail -2 | cut -c1-160; echo "shape-check exit ${PIPESTATUS[0]}" ) | grep -v "unbound variable" || true
( cd "$C"; R="$(pwd -W 2>/dev/null || pwd)" bash "$T/r131_item.sh" > "$SBX/logs/shape-check.out" 2>&1 ); SEX=$?
if grep -q "unbound variable" "$SBX/logs/shape-check.out"; then echo "REAL-MODE-SHAPE FAILED: unbound variable"; cat "$SBX/logs/shape-check.out" | tail -4 | cut -c1-200; exit 1; fi
echo "REAL-MODE-SHAPE ok (exit $SEX without any unbound variable: $(tail -1 "$SBX/logs/shape-check.out" | cut -c1-140))"
rm -rf "$SBX"
ARGS=()
[ "$MODE" = "noitem" ] && ARGS+=(--noitem)
echo "=== setup ($MODE, attempt $N, clone $C) ==="
"$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -16 "$WS-setup.log" | cut -c1-240
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -20 "$WS-setup.log" | cut -c1-240; exit 1; }
mv "$WS-setup.log" "$T/r131rec-reh-$MODE-$N-setup.log" || true
if [ -n "${REUSE:-}" ]; then
  "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" --reuse-logs "$(cygpath -m "$REUSE")" || { echo "REUSE FAILED"; exit 1; }
  echo "logs seeded byte-identical from $REUSE (the earlier attempt)"
fi
if [ "$MODE" = "item" ]; then
  echo "=== part A (rehearsal: the REAL fingerprint check at the head) ==="
  R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_a.sh" 2>&1 | tail -5 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
  echo "=== part ITEM (real copy + sha256 vs marker + ruff + targeted SQLite + item commit + tree equality + committed check) ==="
  if [ -s "$T/r131-doc-ready.txt" ]; then SRC="$T/r131-clone"; else SRC="$WS/tmp/r131-item-standin"; fi
  echo "item files taken from: $SRC"
  R="$C" WS="$WS" SRC="$SRC" REHEARSAL=1 bash "$T/r131_item.sh" 2>&1 | tail -8 | cut -c1-240 || { echo "PART ITEM FAILED"; exit 1; }
  CODE7="$(tr -d '[:space:]' < "$WS/tmp/r131-item-commit-rehearsal.txt")"
  "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" --lab-recheck || { echo "LAB RECHECK FAILED"; exit 1; }
  "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" --default-tree "$CODE7" || { echo "DEFAULT TREE REWRITE FAILED"; exit 1; }
  echo "lab tree: $CODE7 clean; item commit $CODE7"
  echo "=== the default suite, REAL on the clone (skipped when the reused log already carries a verdict) ==="
  if grep -q "pytest exit=" "$WS/logs/AD-61b-default-1.log" 2>/dev/null; then
    echo "default log reused from an earlier attempt: $(grep -E '^[0-9]+ passed' "$WS/logs/AD-61b-default-1.log" | tail -1 | cut -c1-120)"
  else
    R="$C" L="$WS/logs" LB="AD-61b" bash "$T/r131_default.sh" 2>&1 | tail -4 | cut -c1-220 || { echo "DEFAULT SUITE FAILED"; exit 1; }
  fi
fi
for n in run_close.py run_docs_lib.py r131.py r131_review_text.py r131_messages.py r131_spotcheck.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== part C dry (facts -> fill -> --dry, stops here for the preview reading) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_c.sh" 2>&1 | tail -8 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r131_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-61b-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -24 "$WS/logs/AD-61b-dry-1.out" | cut -c1-240; exit 1; }
echo "=== part C WRITE=1 (matrix rows, write, dupecheck, docshape of four documents, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r131_c.sh" 2>&1 | tail -16 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-61b-release.log"
echo "=== spot check ($MODE) ==="
"$PY" -X utf8 "$WS/tmp/r131_spotcheck.py" "$CM" "$SM" 2>&1 | tail -8 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
grep -q "RESULT: spot check" "$WS/evidence/AD-61/spotcheck-131.txt" && grep "RESULT: spot check" "$WS/evidence/AD-61/spotcheck-131.txt"
echo "=== spot check with the seeds (every seed must end RED at column 0 and exit 0) ==="
SEEDS="1 2 3 4 5 6 7 8 9 10 11 12"
if [ "$MODE" = "item" ]; then SEEDS="1 2 3 4 5 6 7 8 10 11 12"; else SEEDS="1 2 3 4 8 9 10 11"; fi
# seeds 5, 6, 7 and 12 exercise the item shape only (floor, matrix, mutation log, item commit in «Kế tiếp»); seed 9 exercises the no-item shape («Sàn test» byte for byte)
for s in $SEEDS; do
  "$PY" -X utf8 "$WS/tmp/r131_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-61b-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-61b-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED (exit $SE)"; tail -3 "$WS/logs/AD-61b-spotcheck-seed-$s.out" | cut -c1-200; exit 1; }
  grep -q "^RED seed" "$WS/logs/AD-61b-spotcheck-seed-$s.out" || { echo "SEED $s HAS NO RED LINE AT COLUMN 0"; exit 1; }
done
echo "=== previewdiff ==="
"$PY" -X utf8 "$WS/tmp/r131_previewdiff.py" "$CM" "88b5a33" "$WS/tmp/r131_preview.txt" "$T/r131-rec-prev-$MODE-$N-diff.txt" | tail -2
echo "=== preview saved (masked) for the two-attempt comparison ==="
sed -E 's/[0-9]{2}:[0-9]{2}:[0-9]{2}/HH:MM:SS/g; s/[0-9]{2}:[0-9]{2}/HH:MM/g; s/on [0-9]{4}-[0-9]{2}-[0-9]{2}/on YYYY-MM-DD/g; s#\([0-9]+,[0-9]+ s\)#(S s)#g' "$WS/tmp/r131_preview.txt" > "$T/r131-rec-prev-$MODE-$N-masked.txt"
wc -c "$T/r131-rec-prev-$MODE-$N-masked.txt"
echo "=== evidence (post-release tool on the simulated release; refuses a second run) ==="
"$PY" -X utf8 "$WS/tmp/r131_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r131_evidence.py" "$CM" "$SM" > /dev/null 2>&1; EV2=$?
[ "$EV2" -ne 0 ] && echo "second evidence run refused as designed (exit $EV2)" || { echo "THE SECOND EVIDENCE RUN WAS NOT REFUSED"; exit 1; }
date "+rehearsal REAL ($MODE, attempt $N) end %H:%M:%S"
