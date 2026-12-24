#!/usr/bin/env bash
# Run 126: the records agent's rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the real
# repo at 44506d8 for every attempt: tmp/r126-records-clone, then r126-records-clone-2, -3, ... with a suffix and a note when
# an earlier attempt's folder exists), with the CURRENT documents of tmp/r126-clone (the main session's document clone, copied
# by the main session's r126_doc.sh). The rehearsal: setup of the temporary workspace with the fictitious logs, part A
# (rehearsal: the REAL fingerprint check at the head on the clone), the item commit by the main session's r126_doc.sh in
# REHEARSAL mode (copy the three documents, document check on the working tree, item commit, document check on the committed
# tree, runtime check APPROVED), the dry run of r126.py (part C without WRITE=1, which stops for the preview reading), the
# preview diff, then part C with WRITE=1 (real write, dupecheck, shape check, guard, messages, records commit) — then, with
# the release SIMULATED (backup/HEAD.txt updated, the fictitious lock removed, a fictitious release log), the spot check with
# its seeds and the evidence tool. No lock on the real lab, no lab environment, no Docker, no browser, no real release, no
# migrate anywhere, no suite anywhere.
# Every attempt writes its own log: tmp/r126rec-reh-<n>-real.log.
# Usage: r126rec_rehrun.sh <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; N="${1:-1}"
exec > >(tee "$T/r126rec-reh-$N-real.log") 2>&1
BASE="$T/r126-records-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r126-agent-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r126-records-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 44506d8 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
echo "=== setup (attempt $N, CURRENT documents, clone $C) ==="
"$PY" -X utf8 "$T/r126_rehearse_setup.py" "$WM" "$CM" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -12 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -16 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
SRCDIR="$T/r126-clone"
echo "documents taken from: $SRCDIR (CURRENT, commit $(git -C "$SRCDIR" rev-parse --short HEAD))"
echo "=== part A (rehearsal: the REAL fingerprint check at the head of the clone) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r126_a.sh" 2>&1 | tail -5 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== DOC (the main session's item-commit tool in REHEARSAL mode: current documents, two document checks, item commit) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r126_doc.sh" 2>&1 | tail -10 | cut -c1-220 || { echo "PART DOC FAILED"; exit 1; }
CODE7="$(tr -d '[:space:]' < "$WS/tmp/r126-item-commit-rehearsal.txt")"
echo "item commit $CODE7"
for n in run_close.py run_docs_lib.py r126.py r126_messages.py r126_spotcheck.py r126_evidence.py r126_title.py r126_previewdiff.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== dry run of r126.py — part C without WRITE=1 stops here for the preview reading ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r126_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r126_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-59l-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -20 "$WS/logs/AD-59l-dry-1.out" | cut -c1-240; exit 1; }
echo "=== preview diff against the records of run 125 (read by the main session in the real run) ==="
"$PY" -X utf8 "$T/r126_previewdiff.py" "$CM" 44506d8 "$WS/tmp/r126_preview.txt" "$WS/tmp/r126-previewdiff.txt" || { echo "PREVIEWDIFF FAILED"; exit 1; }
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r126_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59l-release.log"
echo "=== spot check (REAL documents, CURRENT clone) ==="
"$PY" -X utf8 "$WS/tmp/r126_spotcheck.py" "$CM" "$SM" 2>&1 | tail -34 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go red) ==="
for s in 1 2 3 4 5; do
  "$PY" -X utf8 "$WS/tmp/r126_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59l-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59l-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== evidence (post-release tool on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r126_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal REAL (attempt $N) end %H:%M:%S"
