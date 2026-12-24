#!/usr/bin/env bash
# Run 130: the records agent's rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the real
# repo at 7dbd3be for every attempt: tmp/r130-clone, then r130-clone-2, -3, ... with a note when an earlier attempt's folder
# exists) with the temporary workspace tmp/r130-w built by r130_rehearse_setup.py. The rehearsal: setup, part A (rehearsal:
# the REAL runtime fingerprint check at the head of the clone), the dry run of r130.py (part C without WRITE=1, which stops
# for the preview reading), the preview diff against 7dbd3be, then part C with WRITE=1 (dupe check, real write, shape check,
# guard, messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the fictitious lock removed,
# a fictitious release log), the spot check, every seed and the evidence tool.
# No lock on the real lab, no lab environment, no Docker, no real release, no migrate anywhere, no suite anywhere.
# Every attempt writes its own log: tmp/r130-reh-<n>-real.log.
# Usage: r130_rehearse.sh <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; N="${1:-1}"
exec > >(tee "$T/r130-reh-$N-real.log") 2>&1
BASE="$T/r130-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r130-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r130-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 7dbd3be && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
echo "=== setup (attempt $N, clone $C) ==="
"$PY" -X utf8 "$T/r130_rehearse_setup.py" "$WM" "$CM" > "$T/r130-reh-$N-setup.log" 2>&1; SETUPEXIT=$?
tail -8 "$T/r130-reh-$N-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -16 "$T/r130-reh-$N-setup.log" | cut -c1-220; exit 1; }
for n in run_close.py run_docs_lib.py r130.py r130_sheet.py r130_messages.py r130_spotcheck.py r130_evidence.py r130_previewdiff.py r72_guard.py r117_dupecheck.py doc_shape_check.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== part A (rehearsal: the REAL runtime fingerprint check at the head of the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r130_a.sh" 2>&1 | tail -5 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== dry run of r130.py — part C without WRITE=1 stops here for the preview reading ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r130_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r130_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-61a-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -20 "$WS/logs/AD-61a-dry-1.out" | cut -c1-240; exit 1; }
echo "=== preview diff against the records of run 129 (the main session reads it in the real run) ==="
"$PY" -X utf8 "$T/r130_previewdiff.py" "$CM" 7dbd3be "$WS/tmp/r130_preview.txt" "$T/r130-reh-$N-previewdiff.txt" || { echo "PREVIEWDIFF FAILED"; exit 1; }
echo "=== part C (WRITE=1: dupe check, real write on the clone, shape check, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r130_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-61a-release.log"
echo "=== spot check ==="
"$PY" -X utf8 "$WS/tmp/r130_spotcheck.py" "$CM" "$SM" 2>&1 | tail -8 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must end with a RED line at column 0 and exit 0; a crash is a faulty seed) ==="
SEEDS="$(grep -oE '^[ ]+[0-9]+: lambda ' "$WS/tmp/r130_spotcheck.py" | grep -oE '[0-9]+' | sort -n | tr '\n' ' ')"
echo "seeds found in the tool: $SEEDS"
[ -n "$SEEDS" ] || { echo "NO SEEDS FOUND IN THE TOOL"; exit 1; }
for s in $SEEDS; do
  "$PY" -X utf8 "$WS/tmp/r130_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-61a-spotcheck-seed-$s.out" 2>&1; SE=$?
  LAST="$(tail -1 "$WS/logs/AD-61a-spotcheck-seed-$s.out")"
  case "$LAST" in RED*) ;; *) echo "SEED $s FAULTY: the last line does not start with RED at column 0:"; tail -3 "$WS/logs/AD-61a-spotcheck-seed-$s.out" | cut -c1-200; exit 1;; esac
  if [ "$SE" -ne 0 ]; then echo "SEED $s CRASHED OR EXITED NON-ZERO (exit $SE): a faulty seed, not a red one"; exit 1; fi
  echo "seed $s: red as intended | $LAST" | cut -c1-200
done
echo "=== evidence (post-release tool on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r130_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal REAL (attempt $N) end %H:%M:%S"
