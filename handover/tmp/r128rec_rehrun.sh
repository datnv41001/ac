#!/usr/bin/env bash
# Run 128: the records agent's rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the real
# repo at b17a914 for every attempt: tmp/r128-records-clone, then r128-records-clone-2, -3, ... with a suffix and a note when
# an earlier attempt's folder exists), with the REAL inputs of this run (the two collect lists, the journey-excluded list, the
# server-files collect, the reader report, the usage record). The rehearsal: setup of the temporary workspace with the
# fictitious logs and the PLACEHOLDER arms (no arm is run anywhere), part A (rehearsal: the REAL runtime check on the clone),
# the dry run of r128.py (part C without WRITE=1, which stops for the preview reading), the preview diff, then part C with
# WRITE=1 (dupecheck, real write, shape check, guard, redacted summaries of the red arm, messages, records commit) — then,
# with the release SIMULATED (backup/HEAD.txt updated, the fictitious lock removed, a fictitious release log), the spot check
# and its seeds (each must go RED) and the evidence tool. No lock on the real lab, no lab environment, no Docker, no browser,
# no real release, no migrate anywhere, no suite run anywhere.
# Every attempt writes its own log: tmp/r128rec-reh-<n>-real.log.
# Usage: r128rec_rehrun.sh <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; N="${1:-1}"; MODE="${2:-green}"
exec > >(tee "$T/r128rec-reh-$N-real.log") 2>&1
BASE="$T/r128-records-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r128-agent-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r128-records-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard b17a914 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
echo "=== setup (attempt $N, clone $C) ==="
"$PY" -X utf8 -I "$T/r128_rehearse_setup.py" "$WM" "$CM" "$MODE" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -14 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -16 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
for n in run_close.py run_docs_lib.py r128.py r128_messages.py r128_spotcheck.py r128_evidence.py r128_redacted.py r128_title.py r128_previewdiff.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== part A (rehearsal: the REAL runtime check at the head of the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r128_a.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== dry run of r128.py — part C without WRITE=1 stops here for the preview reading ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r128_c.sh" 2>&1 | tail -8 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r128_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-59n-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -20 "$WS/logs/AD-59n-dry-1.out" | cut -c1-240; exit 1; }
echo "=== preview diff against the records of run 127 (read by the main session in the real run) ==="
"$PY" -X utf8 -I "$T/r128_previewdiff.py" "$CM" b17a914 "$WS/tmp/r128_preview.txt" "$WS/tmp/r128-previewdiff.txt" || { echo "PREVIEWDIFF FAILED"; exit 1; }
echo "=== part C (WRITE=1: dupecheck, real write, shape check, guard, redacted summaries, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r128_c.sh" 2>&1 | tail -16 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59n-release.log"
echo "=== spot check (REAL inputs, CURRENT clone) ==="
"$PY" -X utf8 -I "$WS/tmp/r128_spotcheck.py" "$CM" "$SM" 2>&1 | tail -40 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go RED) ==="
for s in 1 2 3 4 5 6 7; do
  "$PY" -X utf8 -I "$WS/tmp/r128_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59n-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59n-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== evidence (post-release tool on the simulated release) ==="
"$PY" -X utf8 -I "$WS/tmp/r128_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal REAL (attempt $N) end %H:%M:%S"
