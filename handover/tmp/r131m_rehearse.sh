#!/usr/bin/env bash
# Run 131 (main session): the OWN rehearsal of the records tools on a scratch clone (a fresh `git clone --shared` of the real
# repo at 88b5a33 for every attempt: tmp/r131m-rec-clone, then -2, -3, ...) with the REAL inputs (texts, facts, item files of
# the tests clone) and — instead of the typed placeholders of the records agent — the REAL logs of the own pre-lock run
# (r131m_rehearse_seed.py: the lab arm, the mutation driver, the default suite; bodies byte-identical, first/last line in the
# shapes of r131_lab.sh / r131_mutate.sh / r131_default.sh). REAL on the clone: part A (the fingerprint check), part ITEM
# (copy, sha256, ruff, the targeted tests on SQLite, the item commit, the tree equality, the committed check), the facts step,
# the fill, the dry run, the write, the dupe check, the doc shape, the guard, the messages, the records commit. No lock on the
# real lab, no lab environment, no Docker, no real release, no migrate.
# Cases (each its own log tmp/r131m-reh-<case>-<n>.log):
#   green-item | green-noitem   the whole chain; after the write: release simulated, spot check + seeds, previewdiff, evidence
#   red-marker                 a hex digit of the freeze marker flipped: part ITEM refuses at the sha256 check, no item commit
#   red-dirty                  an untracked file in the clone: part C refuses TREE DIRTY
#   red-wronghead              the clone at 88b5a33~1: part C refuses the head
#   red-mutresult              the mutation log says 5 of 6: the facts step refuses, no dry run
#   red-nomutlines             the mutation log without any «mutation N: … KILLED» line: the facts step refuses (finding C1)
#   red-protected              the closing tool ITSELF changes a protected section-3 row: the guard refuses BEFORE the records commit
# Usage: r131m_rehearse.sh <case> <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; CASE="${1:-green-item}"; N="${2:-1}"
case "$CASE" in green-item|green-noitem|red-marker|red-dirty|red-wronghead|red-mutresult|red-nomutlines|red-protected) ;; *) echo "CASE WRONG: $CASE"; exit 1;; esac
exec > >(tee "$T/r131m-reh-$CASE-$N.log") 2>&1
BASE="$T/r131m-rec-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
WS="$T/r131-rec-w"                      # the workspace r131_rehearse_setup.py builds (it wipes and rebuilds it)
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r131m-rec-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
echo "=== $(date '+%H:%M:%S') case $CASE attempt $N"
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 88b5a33 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=(); case "$CASE" in green-noitem|red-wronghead) ARGS=(--noitem);; esac
"$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$T/r131m-reh-$CASE-$N-setup.log" 2>&1 || { echo "SETUP FAILED"; tail -12 "$T/r131m-reh-$CASE-$N-setup.log" | cut -c1-240; exit 1; }
grep -E "fictitious run lock|item inputs|texts of the main" "$T/r131m-reh-$CASE-$N-setup.log" | cut -c1-200
case "$CASE" in red-*) rm -rf "$WS-red"; mv "$WS" "$WS-red"; WS="$WS-red"; SM="$(cygpath -m "$WS")";; esac
redok() { echo "RED OK: $1"; exit 0; }
redbad() { echo "RED FAILED: $1"; exit 1; }
[ "$CASE" != "red-wronghead" ] || git reset -q --hard 88b5a33~1
case "$CASE" in green-noitem|red-wronghead) NEED_ITEM=0;; *) NEED_ITEM=1;; esac
if [ "$CASE" != "red-wronghead" ]; then   # part A runs in BOTH shapes before part C (it writes the fingerprint check the facts step reads)
  echo "=== $(date '+%H:%M:%S') part A (rehearsal)"
  R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_a.sh" 2>&1 | tail -4 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
fi
if [ "$NEED_ITEM" = "1" ]; then
  if [ "$CASE" = "red-marker" ]; then
    "$PY" -X utf8 - "$WS/tmp/r131-doc-ready.txt" <<'PYEOF'
import re, sys
from pathlib import Path
p = Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
h = re.search(r"^([0-9a-f]{64})  tests/test_support_desk\.py$", t, re.M).group(1)
p.write_text(t.replace(h, h[0] + ("0" if h[1] != "0" else "1") + h[2:], 1), encoding="utf-8", newline="")
print("fault written: one hex digit of the support-desk hash flipped in the marker")
PYEOF
  fi
  echo "=== $(date '+%H:%M:%S') part ITEM (real)"
  R="$C" WS="$WS" SRC="$T/r131-clone" REHEARSAL=1 bash "$T/r131_item.sh" > "$WS/logs/item-phase.out" 2>&1; IX=$?
  tail -7 "$WS/logs/item-phase.out" | cut -c1-240
  if [ "$CASE" = "red-marker" ]; then
    grep -q "SHA256 DIFFERS FROM THE MARKER" "$WS/logs/item-phase.out" && [ "$IX" -ne 0 ] && [ "$(git rev-parse --short HEAD)" = "88b5a33" ] && [ "$(git status --porcelain | wc -l)" = "3" ] && redok "part ITEM refused at the sha256 check (exit $IX), HEAD still 88b5a33, the three copied files stand uncommitted (the case of the run book addendum)"
    redbad "exit $IX, HEAD $(git rev-parse --short HEAD)"
  fi
  [ "$IX" -eq 0 ] || { echo "PART ITEM FAILED ($IX)"; exit 1; }
  CODE7="$(tr -d '[:space:]' < "$WS/tmp/r131-item-commit-rehearsal.txt")"
  "$PY" -X utf8 "$T/r131m_rehearse_seed.py" "$SM" "$CODE7" || { echo "SEED FAILED"; exit 1; }
  case "$CASE" in red-dirty) echo "deliberately untracked" > UNTRACKED-RED.txt; echo "fault written: an untracked file";; red-mutresult|red-nomutlines|red-protected) "$PY" -X utf8 "$T/r131m_rehearse_tamper.py" "$SM" "${CASE#red-}" || exit 1;; esac
fi
echo "=== $(date '+%H:%M:%S') part C dry (real)"
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_c.sh" > "$WS/logs/c-dry.out" 2>&1; RC=$?
tail -7 "$WS/logs/c-dry.out" | cut -c1-300
case "$CASE" in
  red-dirty)      grep -q "TREE DIRTY" "$WS/logs/c-dry.out" && [ "$RC" -ne 0 ] && [ "$(git status --porcelain | wc -l)" = "1" ] && redok "part C refused the dirty tree (exit $RC), nothing written"; redbad "exit $RC" ;;
  red-wronghead)  grep -q "REHEARSAL HEAD IS NEITHER" "$WS/logs/c-dry.out" && [ "$RC" -ne 0 ] && redok "part C refused the wrong head (exit $RC)"; redbad "exit $RC" ;;
  red-mutresult)  grep -q "THE FACTS STEP FAILED" "$WS/logs/c-dry.out" && [ "$RC" -ne 0 ] && [ ! -e "$WS/logs/AD-61b-dry-1.out" ] && redok "the facts step refused the 5-of-6 mutation log (exit $RC), no dry run, no write"; redbad "exit $RC" ;;
  red-nomutlines) grep -q "THE FACTS STEP FAILED" "$WS/logs/c-dry.out" && [ "$RC" -ne 0 ] && [ ! -e "$WS/logs/AD-61b-dry-1.out" ] && grep -q "MUTK\|mutation" "$WS/tmp/r131-write-err.txt" && redok "the facts step refused the mutation log without «mutation» lines (exit $RC)"; redbad "exit $RC" ;;
esac
[ "$RC" -eq 0 ] || { echo "DRY FAILED ($RC)"; exit 1; }
grep -q "problems 0" "$WS/logs/AD-61b-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; exit 1; }
cp "$WS/tmp/r131_preview.txt" "$T/r131m-preview-$CASE-$N.txt" && echo "preview saved: tmp/r131m-preview-$CASE-$N.txt ($(grep -c '^' "$WS/tmp/r131_preview.txt") lines)"
echo "=== $(date '+%H:%M:%S') part C WRITE=1 (real on the clone)"
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r131_c.sh" > "$WS/logs/c-write.out" 2>&1; WC=$?
tail -12 "$WS/logs/c-write.out" | cut -c1-300
if [ "$CASE" = "red-protected" ]; then
  NCOM="$(git log --oneline 88b5a33..HEAD | wc -l | tr -d ' ')"
  grep -q "RED-FAULT: the closing tool itself changed protected row" "$WS/logs/c-write.out" && grep -q "GUARD FAILED" "$WS/logs/c-write.out" && [ "$WC" -ne 0 ] && [ "$NCOM" = "1" ] && redok "the tool wrote the protected change, the guard refused (exit $WC) BEFORE the records commit; commits after 88b5a33: $NCOM (the item commit only)"
  redbad "exit $WC, commits after 88b5a33: $NCOM"
fi
[ "$WC" -eq 0 ] || { echo "WRITE FAILED ($WC)"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE WRITE"; git status --short; exit 1; }
echo "=== release simulated, then the post-release tools (spot check + seeds, previewdiff, evidence) — exceptions here do not block the lock"
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"; rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"; printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-61b-release.log"
"$PY" -X utf8 "$WS/tmp/r131_spotcheck.py" "$CM" "$SM" > "$WS/logs/spotcheck.out" 2>&1; SE=$?; tail -3 "$WS/logs/spotcheck.out" | cut -c1-240; echo "spot check exit $SE"
SEEDS="1 2 3 4 8 9 10 11"; [ "$CASE" = "green-item" ] && SEEDS="1 2 3 4 5 6 7 8 10 11 12"
for s in $SEEDS; do "$PY" -X utf8 "$WS/tmp/r131_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/spotcheck-seed-$s.out" 2>&1; X=$?; printf 'seed %s: exit %s | %s\n' "$s" "$X" "$(tail -1 "$WS/logs/spotcheck-seed-$s.out" | cut -c1-150)"; done
"$PY" -X utf8 "$WS/tmp/r131_previewdiff.py" "$CM" "88b5a33" "$WS/tmp/r131_preview.txt" "$T/r131m-prevdiff-$CASE-$N.txt" 2>&1 | tail -2 | cut -c1-240; echo "previewdiff exit ${PIPESTATUS[0]}"
"$PY" -X utf8 "$WS/tmp/r131_evidence.py" "$CM" "$SM" 2>&1 | tail -3 | cut -c1-300; echo "evidence exit ${PIPESTATUS[0]}"
date "+rehearsal $CASE attempt $N end %H:%M:%S"
