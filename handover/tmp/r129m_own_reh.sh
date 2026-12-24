#!/usr/bin/env bash
# Run 129 (main session): own rehearsal of the WHOLE lock phase on a fresh shared clone with the REAL documents of tmp/r129-clone
# (SRC) and the REAL document check tmp/r129_doccheck.py (no stub), in an own temporary workspace tmp/r129m-own-w built by the
# generated copy of the records agent's setup tool. Modes:
#   green       part A (rehearsal), part DOC (real documents + the real document check), part C dry, preview diff, part C
#               WRITE=1, release simulated, spot check, every seed (read from the spot-check tool), evidence — the preview is
#               the reference the real preview is compared with
#   red-field10 one progress char of a journey of the item turned to «F» in the workspace arm log: part DOC must STOP before the commit
#   red-doc     one stale phrase put back into a PRIVATE copy of one document: part DOC must STOP before the commit
# No lock on the real lab, no lab environment, no Docker, no browser, no real release, no migrate, no suite anywhere.
# Every attempt writes its own log tmp/r129m-own-reh-<n>-<mode>.log.
# Usage: r129m_own_reh.sh <attempt n> [green|red-field10|red-doc]
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; N="${1:-1}"; MODE="${2:-green}"
case "$MODE" in green|red-field10|red-doc) ;; *) echo "unknown mode: $MODE"; exit 2;; esac
LOG="$T/r129m-own-reh-$N-$MODE.log"; [ -e "$LOG" ] && { echo "LOG EXISTS: $LOG"; exit 2; }
exec > >(tee "$LOG") 2>&1
date "+own rehearsal $N ($MODE) start %H:%M:%S"
[ -e "$W/lab/RUN.lock" ] && { echo "A REAL LOCK EXISTS: no rehearsal now"; exit 1; }
BASE="$T/r129m-own-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
case "$C" in *"/tmp/r129m-own-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 253e07b && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
WS="$T/r129m-own-w"; WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
echo "=== setup (own workspace $WS; the generated copy of the final setup tool) ==="
"$PY" -X utf8 "$T/r129m_gen_own.py" "$T/r129_rehearse_setup.py" "$T/r129m_own_setup.py" --force || { echo "GENERATOR REFUSED"; exit 1; }
"$PY" -X utf8 "$T/r129m_own_setup.py" "$WM" "$CM" > "$T/r129m-own-setup.out" 2>&1; SET=$?
tail -n 2 "$T/r129m-own-setup.out" | cut -c1-220
[ "$SET" -eq 0 ] || { echo "SETUP FAILED ($SET)"; tail -n 14 "$T/r129m-own-setup.out" | cut -c1-220; exit 1; }
SRC="$T/r129-clone"
case "$MODE" in
  red-field10) "$PY" -X utf8 "$T/r129m_own_tamper.py" field10 "$SM" || { echo "TAMPER FAILED"; exit 1; } ;;
  red-doc) rm -rf "$WS/docsrc"; cp -r "$T/r129-clone" "$WS/docsrc" && SRC="$WS/docsrc" || { echo "PRIVATE COPY FAILED"; exit 1; }
            "$PY" -X utf8 "$T/r129m_own_tamper.py" doc "$SM/docsrc/docs/IMPLEMENTATION_STATUS.md" || { echo "TAMPER FAILED"; exit 1; } ;;
esac
echo "=== part A (rehearsal: the real fingerprint check at the head of the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r129_a.sh" > "$WS/a.out" 2>&1; PA=$?
tail -n 4 "$WS/a.out" | cut -c1-200
[ "$PA" -eq 0 ] || { echo "PART A FAILED ($PA)"; exit 1; }
echo "=== part DOC (documents from $SRC; the REAL document check tmp/r129_doccheck.py) ==="
R="$C" WS="$WS" SRC="$SRC" REHEARSAL=1 bash "$T/r129_doc.sh" > "$WS/doc.out" 2>&1; PD=$?
tail -n 16 "$WS/doc.out" | cut -c1-220
if [ "$MODE" != "green" ]; then
  echo "=== red mode: part DOC exit $PD (must be non-zero) | HEAD $(git rev-parse --short HEAD) (must be 253e07b) | commits since 253e07b: $(git rev-list --count 253e07b..HEAD) (must be 0)"
  echo "STOP lines in the part DOC output: $(grep -c 'STOP' "$WS/doc.out") (must be at least 1)"
  git status --short | cut -c1-80
  git checkout -q -- docs/BILLING-OPERATIONS.md docs/IMPLEMENTATION_STATUS.md docs/PR9-TRACEABILITY.md
  [ -z "$(git status --porcelain)" ] && echo "the restore hint works: the tree is clean again at $(git rev-parse --short HEAD)"
  if [ "$PD" -eq 0 ]; then echo "RED PATH WRONG: part DOC did not stop"; exit 1; fi
  if [ "$(git rev-list --count 253e07b..HEAD)" != "0" ]; then echo "RED PATH WRONG: a commit was made"; exit 1; fi
  if ! grep -q 'STOP' "$WS/doc.out"; then echo "RED PATH WRONG: no STOP line"; exit 1; fi
  if [ -n "$(git status --porcelain)" ]; then echo "RED PATH WRONG: the tree is not clean after the restore"; exit 1; fi
  echo "RED PATH OK"
  date "+own rehearsal $N ($MODE) end %H:%M:%S"
  exit 0
fi
[ "$PD" -eq 0 ] || { echo "PART DOC FAILED ($PD)"; exit 1; }
for n in run_close.py run_docs_lib.py r129.py r129_field10.py r129_messages.py r129_title.py r129_item_message.py r129_spotcheck.py r129_evidence.py r129_previewdiff.py r129-texts.json; do
  cmp -s "$T/$n" "$WS/tmp/$n" || echo "TOOL DIFFERS (changed in the real tmp since the setup): $n"
done
echo "=== part C (dry run: stops for the preview reading) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r129_c.sh" > "$WS/c-dry.out" 2>&1; PCD=$?
tail -n 6 "$WS/c-dry.out" | cut -c1-240
if [ "$PCD" -ne 0 ] || ! grep -q "problems 0" "$WS/logs/AD-59o-dry-1.out"; then echo "DRY RUN RED ($PCD)"; tail -n 20 "$WS/logs/AD-59o-dry-1.out" | cut -c1-240; exit 1; fi
echo "preview lines: $(grep -c '' "$WS/tmp/r129_preview.txt")"
"$PY" -X utf8 "$T/r129_previewdiff.py" "$CM" 253e07b "$WS/tmp/r129_preview.txt" "$WS/tmp/r129-previewdiff.txt" || { echo "PREVIEWDIFF FAILED"; exit 1; }
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r129_c.sh" > "$WS/c-write.out" 2>&1; PCW=$?
tail -n 14 "$WS/c-write.out" | cut -c1-240
[ "$PCW" -eq 0 ] || { echo "PART C (WRITE) FAILED ($PCW)"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(own rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59o-release.log"
echo "=== spot check ==="
"$PY" -X utf8 "$WS/tmp/r129_spotcheck.py" "$CM" "$SM" > "$WS/spotcheck.out" 2>&1; SP=$?
head -n 1 "$WS/spotcheck.out" | cut -c1-120; grep "^RED" "$WS/spotcheck.out" | cut -c1-240
[ "$SP" -eq 0 ] || { echo "SPOTCHECK RED ($SP)"; exit 1; }
echo "=== spot check with every seed (each must go red) ==="
SEEDS="$("$PY" -X utf8 -c "import re, sys; print(' '.join(str(n) for n in sorted({int(x) for x in re.findall(r'^[ ]+(\d+): lambda ', open(sys.argv[1], encoding='utf-8').read(), re.M)})))" "$T/r129_spotcheck.py")"
echo "seeds read from the tool: $SEEDS"
for s in $SEEDS; do
  "$PY" -X utf8 "$WS/tmp/r129_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59o-spotcheck-seed-$s.out" 2>&1; SE=$?
  LAST="$(tail -n 1 "$WS/logs/AD-59o-spotcheck-seed-$s.out")"
  echo "seed $s: exit $SE | ${LAST:0:150}"
  if [ "$SE" -ne 0 ]; then echo "SEED $s EXIT $SE"; exit 1; fi
  case "$LAST" in *RED*) ;; *) echo "SEED $s NOT CAUGHT"; exit 1;; esac
done
echo "=== evidence (post-release tool on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r129_evidence.py" "$CM" "$SM" > "$WS/evidence.out" 2>&1; EV=$?
tail -n 4 "$WS/evidence.out" | cut -c1-400
[ "$EV" -eq 0 ] || { echo "EVIDENCE FAILED ($EV)"; exit 1; }
echo "the real lab lock: $([ -e "$W/lab/RUN.lock" ] && echo '!!! A REAL LOCK EXISTS' || echo none)"
date "+own rehearsal $N (green) end %H:%M:%S"
