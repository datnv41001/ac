#!/usr/bin/env bash
# Run 129: the records agent's rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the real
# repo at 253e07b for every attempt: tmp/r129-records-clone, then r129-records-clone-2, -3, ... with a note when an earlier
# attempt's folder exists), with the PLACEHOLDER documents of tmp/r129-rec-docclone (built by the setup from the eight OLD
# anchors of the documents brief; the real document tools of the documents agent are not needed in this rehearsal: the
# document check runs through the workspace stub via DOCCHECK). The rehearsal: setup of the temporary workspace with the
# fictitious logs and placeholder arm logs, part A (rehearsal: the REAL fingerprint check at the head on the clone), part
# DOC (copy the three documents, the field-10 check by command, the document check via the stub, the item commit with the
# subject «AD-59 closed at L3 in lab», the second document check, the runtime check APPROVED), the dry run of r129.py (part
# C without WRITE=1, which stops for the preview reading), the preview diff, then part C with WRITE=1 (real write,
# dupecheck, shape check, guard, messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the
# fictitious lock removed, a fictitious release log), the spot check with every seed and the evidence tool.
# No lock on the real lab, no lab environment, no Docker, no browser, no real release, no migrate anywhere, no suite anywhere.
# Every attempt writes its own log: tmp/r129rec-reh-<n>-real.log.
# Usage: r129rec_rehrun.sh <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; N="${1:-1}"
exec > >(tee "$T/r129rec-reh-$N-real.log") 2>&1
BASE="$T/r129-records-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r129-agent-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r129-records-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 253e07b && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
echo "=== setup (attempt $N, PLACEHOLDER documents, clone $C) ==="
"$PY" -X utf8 "$T/r129_rehearse_setup.py" "$WM" "$CM" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -12 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -16 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
SRCDIR="${R129_SRC:-$T/r129-rec-docclone}"
DCOV=""; [ -z "${R129_SRC:-}" ] && DCOV="DOCCHECK=$WS/tmp/doccheck_stub.py"
echo "documents taken from: $SRCDIR (uncommitted; $([ -n "${R129_SRC:-}" ] && echo 'REAL documents of tmp/r129-clone, the REAL document check runs' || echo 'REHEARSAL placeholders, the stub document check runs'))"
echo "=== part A (rehearsal: the REAL fingerprint check at the head of the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r129_a.sh" 2>&1 | tail -5 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== DOC (copy the three documents, field 10 by command, the document check, the item commit) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 $DCOV bash "$T/r129_doc.sh" 2>&1 | tail -16 | cut -c1-220 || { echo "PART DOC FAILED"; exit 1; }
CODE7="$(tr -d '[:space:]' < "$WS/tmp/r129-item-commit-rehearsal.txt")"
echo "item commit $CODE7"
for n in run_close.py run_docs_lib.py r129.py r129_field10.py r129_messages.py r129_title.py r129_item_message.py r129_spotcheck.py r129_evidence.py r129_previewdiff.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== dry run of r129.py — part C without WRITE=1 stops here for the preview reading ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r129_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r129_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-59o-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -20 "$WS/logs/AD-59o-dry-1.out" | cut -c1-240; exit 1; }
echo "=== preview diff against the records of run 128 (read by the main session in the real run) ==="
"$PY" -X utf8 "$T/r129_previewdiff.py" "$CM" 253e07b "$WS/tmp/r129_preview.txt" "$WS/tmp/r129-previewdiff.txt" || { echo "PREVIEWDIFF FAILED"; exit 1; }
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r129_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59o-release.log"
echo "=== spot check ==="
"$PY" -X utf8 "$WS/tmp/r129_spotcheck.py" "$CM" "$SM" 2>&1 | tail -8 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go red) ==="
for s in 1 2 3 4 5 6 7 8 9 10; do
  "$PY" -X utf8 "$WS/tmp/r129_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59o-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59o-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== evidence (post-release tool on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r129_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal REAL (attempt $N) end %H:%M:%S"
