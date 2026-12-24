#!/usr/bin/env bash
# Run 132 (main session): the rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the
# real repo at cef150e for every attempt: tmp/r132-rec-clone, then r132-rec-clone-2, -3, ...), with the REAL inputs of the
# run (the texts, the item lists/marker/matrix rows and the REAL scratch clone tmp/r132-clone; the reader report and the usage
# JSON real once they exist). Placeholder logs in the exact shapes the lock-phase scripts write for the three phases that are
# never run in a rehearsal (the lab arm, the mutation driver, the default suite): their bodies are the REAL pre-lock logs.
# The REAL steps: part A (the fingerprint check), part ITEM (copy, sha256 against the marker, ruff, targeted tests on SQLite,
# the item commit, the tree equality, the committed-tree check), part C dry (facts -> fill -> --dry, stops for the preview
# reading), part C WRITE=1 (matrix rows, write, dupecheck, doc shape of FOUR documents, guard, messages, records commit).
# With SPOT=1 the release is SIMULATED afterwards (backup/HEAD updated, the fictitious lock removed, a fictitious release log)
# and the post-release tools run on the workspace. No lock on the real lab, no lab environment, no Docker, no browser, no
# real release, no migrate anywhere. Every attempt writes its own log: tmp/r132rec-reh-<mode>-<n>-real.log.
# Usage: [SPOT=1] r132_rehearse.sh <item|noitem> <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-item}"; N="${2:-1}"
case "$MODE" in item|noitem) ;; *) echo "MODE WRONG: $MODE"; exit 1;; esac
exec > >(tee "$T/r132rec-reh-$MODE-$N-real.log") 2>&1
BASE="$T/r132-rec-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r132-rec-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r132-rec-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
echo "=== REAL-MODE-SHAPE check of the five lock-phase scripts (REHEARSAL unset, R = the scratch clone, W = the real W without a lock: each must stop at «LOCK MISSING», its first check after the tree check, never «unbound variable»; nothing is written before it) ==="
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard cef150e && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
for s in r132_a.sh r132_item.sh r132_lab.sh r132_mutate.sh r132_c.sh; do
  R="$C" bash "$T/$s" > "$T/r132-shape-$s.out" 2>&1; SX=$?
  if grep -q "unbound variable" "$T/r132-shape-$s.out"; then echo "REAL-MODE-SHAPE FAILED: unbound variable in $s"; tail -4 "$T/r132-shape-$s.out" | cut -c1-200; exit 1; fi
  grep -q "LOCK MISSING" "$T/r132-shape-$s.out" && [ "$SX" -ne 0 ] && echo "REAL-MODE-SHAPE ok: $s stopped at «$(grep -m1 'LOCK MISSING' "$T/r132-shape-$s.out" | cut -c1-60)» (exit $SX)" || { echo "REAL-MODE-SHAPE FAILED: $s exit $SX: $(tail -2 "$T/r132-shape-$s.out" | cut -c1-160)"; exit 1; }
  rm -f "$T/r132-shape-$s.out"
done
[ -z "$(git status --porcelain)" ] || { echo "THE SHAPE CHECK WROTE INTO THE CLONE"; exit 1; }
ARGS=()
[ "$MODE" = "noitem" ] && ARGS+=(--noitem)
echo "=== setup ($MODE, attempt $N, clone $C) ==="
"$PY" -X utf8 "$T/r132_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -14 "$WS-setup.log" | cut -c1-240
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -20 "$WS-setup.log" | cut -c1-240; exit 1; }
mv "$WS-setup.log" "$T/r132rec-reh-$MODE-$N-setup.log" || true
echo "=== part A (rehearsal: the REAL fingerprint check at the head) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r132_a.sh" 2>&1 | tail -5 | cut -c1-220; AEX=${PIPESTATUS[0]}
[ "$AEX" -eq 0 ] || { echo "PART A FAILED (exit $AEX)"; exit 1; }
if [ "$MODE" = "item" ]; then
  echo "=== part ITEM (real copy + sha256 vs marker + ruff + targeted SQLite + item commit + tree equality + committed check) ==="
  SRC="$T/r132-clone"
  echo "item files taken from: $SRC"
  R="$C" WS="$WS" SRC="$SRC" REHEARSAL=1 bash "$T/r132_item.sh" 2>&1 | tail -9 | cut -c1-240; IEX=${PIPESTATUS[0]}
  [ "$IEX" -eq 0 ] || { echo "PART ITEM FAILED (exit $IEX)"; exit 1; }
  CODE7="$(tr -d '[:space:]' < "$WS/tmp/r132-item-commit-rehearsal.txt")"
  "$PY" -X utf8 "$T/r132_rehearse_setup.py" "$WM" "$CM" --default-tree "$CODE7" || { echo "DEFAULT TREE REWRITE FAILED"; exit 1; }
  echo "phase placeholders now name the item commit $CODE7"
fi
for n in run_close.py run_docs_lib.py r132.py r132_texts_fill.py r132_messages.py r132_matrix.py r132_item_message.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== part C dry (facts -> fill -> --dry, stops here for the preview reading) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r132_c.sh" 2>&1 | tail -8 | cut -c1-240; DEX=${PIPESTATUS[0]}
[ "$DEX" -eq 0 ] || { echo "PART C (DRY) FAILED (exit $DEX)"; tail -12 "$WS/tmp/r132-write-err.txt" 2>/dev/null | cut -c1-300; exit 1; }
grep -c "^" "$WS/tmp/r132_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-61c-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -24 "$WS/logs/AD-61c-dry-1.out" | cut -c1-240; exit 1; }
echo "=== part C WRITE=1 (matrix rows, write, dupecheck, docshape of four documents, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r132_c.sh" 2>&1 | tail -16 | cut -c1-240; WEX=${PIPESTATUS[0]}
[ "$WEX" -eq 0 ] || { echo "PART C (WRITE) FAILED (exit $WEX)"; tail -12 "$WS/tmp/r132-write-err.txt" 2>/dev/null | cut -c1-300; exit 1; }
echo "=== commits of the rehearsal clone after cef150e ==="
git log --format='%h %s' cef150e..HEAD | cut -c1-150
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE RECORDS COMMIT"; git status --short; exit 1; }
if [ "${SPOT:-0}" = "1" ]; then
  echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
  git rev-parse HEAD > "$WS/backup/HEAD.txt"
  rm -f "$WS/lab/RUN.lock"
  REL_AT="$(date '+%H:%M:%S')"
  printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-61c-release.log"
  echo "=== post-release chain on the simulated release ==="
  bash "$T/r132m_spot_rehearse.sh" "$C" "$WS" "$MODE-$N" || { echo "POST-RELEASE REHEARSAL FAILED"; exit 1; }
fi
date "+rehearsal ($MODE, attempt $N) end %H:%M:%S"
