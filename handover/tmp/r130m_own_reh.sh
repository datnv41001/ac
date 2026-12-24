#!/usr/bin/env bash
# Run 130 (main session): own rehearsal of the WHOLE lock phase on a fresh shared clone of main (7dbd3be), in an own temporary
# workspace tmp/r130m-own-w built by the GENERATED copy of the records agent's setup tool (tmp/r130m_gen_own.py from
# tmp/r130_rehearse_setup.py: name substitution only). Modes:
#   green      part A (rehearsal), part C dry (the preview is kept as tmp/r130m-own-preview-green-<n>.txt AND as the reference
#              tmp/r130m-own-preview-green.txt for the real preview), part C WRITE=1, release simulated, spot check, every seed
#              (read from the spot-check tool), evidence
#   red-dirty  one protected section of the ledger changed in the WORKING TREE of the clone before WRITE=1: part C refuses before
#              it writes (TREE DIRTY, its first check), no commit
#   red-guard  the fault comes from the CLOSING TOOL ITSELF: the workspace copy of r130.py adds one trailing space to a line of
#              section 3 during the write (the tree is clean before the write), so only the guard can stop the commit
#   (attempt 3, 11:16 on 18/12/2026, planted the fault of red-guard in the working tree: part C stopped on TREE DIRTY — a correct
#   refusal with 0 commits — so the guard path needs the tool probe; the two red paths are separate modes since then)
# No lock on the real lab, no lab environment, no Docker, no real release, no migrate, no suite anywhere.
# Every attempt writes its own log tmp/r130m-own-reh-<n>-<mode>.log.
# Model: tmp/r129m_own_reh.sh (run 129) without its item-commit part.
# Usage: r130m_own_reh.sh <attempt n> [green|red-dirty|red-guard]
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; N="${1:-1}"; MODE="${2:-green}"; HEAD0=7dbd3be; LB=AD-61a
case "$MODE" in green|red-dirty|red-guard) ;; *) echo "unknown mode: $MODE"; exit 2;; esac
LOG="$T/r130m-own-reh-$N-$MODE.log"; [ -e "$LOG" ] && { echo "LOG EXISTS: $LOG"; exit 2; }
exec > >(tee "$LOG") 2>&1
date "+own rehearsal $N ($MODE) start %H:%M:%S"
[ -e "$W/lab/RUN.lock" ] && { echo "A REAL LOCK EXISTS: no rehearsal now"; exit 1; }
[ "$(git -C "$W/main" rev-parse --short HEAD)" = "$HEAD0" ] || { echo "THE REAL HEAD MOVED: the rehearsal is for $HEAD0"; exit 1; }
BASE="$T/r130m-own-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
case "$C" in *"/tmp/r130m-own-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard "$HEAD0" && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
WS="$T/r130m-own-w"; WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
echo "=== setup (own workspace $WS; the generated copy of the setup tool) ==="
"$PY" -X utf8 "$T/r130m_gen_own.py" "$T/r130_rehearse_setup.py" "$T/r130m_own_setup.py" --force || { echo "GENERATOR REFUSED"; exit 1; }
"$PY" -X utf8 "$T/r130m_own_setup.py" "$WM" "$CM" > "$T/r130m-own-setup.out" 2>&1; SET=$?
tail -n 2 "$T/r130m-own-setup.out" | cut -c1-220
[ "$SET" -eq 0 ] || { echo "SETUP FAILED ($SET)"; tail -n 14 "$T/r130m-own-setup.out" | cut -c1-220; exit 1; }
echo "=== part A (rehearsal) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r130_a.sh" > "$WS/a.out" 2>&1; PA=$?
tail -n 4 "$WS/a.out" | cut -c1-200
[ "$PA" -eq 0 ] || { echo "PART A FAILED ($PA)"; exit 1; }
echo "=== part C (dry run: stops for the preview reading) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r130_c.sh" > "$WS/c-dry.out" 2>&1; PCD=$?
tail -n 6 "$WS/c-dry.out" | cut -c1-240
if [ "$PCD" -ne 0 ] || [ -z "$(ls "$WS/logs/$LB"-dry-*.out 2> /dev/null)" ] || ! grep -q "problems 0" "$(ls "$WS/logs/$LB"-dry-*.out | tail -1)"; then echo "DRY RUN RED ($PCD)"; tail -n 20 "$(ls "$WS/logs/$LB"-dry-*.out 2>/dev/null | tail -1)" | cut -c1-240; exit 1; fi
[ -s "$WS/tmp/r130_preview.txt" ] || { echo "NO PREVIEW"; exit 1; }
head -n 1 "$WS/tmp/r130_preview.txt" | cut -c1-200
echo "preview lines: $(grep -c '' "$WS/tmp/r130_preview.txt")"
cp "$WS/tmp/r130_preview.txt" "$T/r130m-own-preview-green-$N.txt"
case "$MODE" in
  red-guard) ;;  # the reference preview stays the one of the last GREEN attempt
  *) cp "$WS/tmp/r130_preview.txt" "$T/r130m-own-preview-green.txt" ;;
esac
case "$MODE" in
  red-dirty)
    # one protected section changed in the working tree BEFORE the write: section 3 (hard rules) gains one trailing space
    LINE="$(grep -n -m1 '^## 3\.' docs/AMC-AUTO-DEV-LEDGER.md | cut -d: -f1)"
    [ -n "$LINE" ] || { echo "NO SECTION 3 HEADING"; exit 1; }
    "$PY" -X utf8 -c "import sys; from pathlib import Path; p = Path(sys.argv[1]); b = p.read_bytes(); eol = b'\r\n' if b'\r\n' in b else b'\n'; lines = b.split(eol); n = int(sys.argv[2]) - 1; lines[n] = lines[n] + b' '; p.write_bytes(eol.join(lines)); print('protected line changed:', n + 1, lines[n][:60].decode('utf-8'))" docs/AMC-AUTO-DEV-LEDGER.md "$((LINE + 2))"
    ;;
  red-guard)
    # the fault is written by the closing tool itself (the workspace copy part C runs in a rehearsal): the tree is clean before
    # the write, dupe check and shape check pass, so only the guard's «protected sections identical» test can stop the commit
    "$PY" -X utf8 - "$WS/tmp/r130.py" <<'PYEOF' || { echo "PROBE NOT PLANTED"; exit 1; }
import sys
from pathlib import Path
p = Path(sys.argv[1])
text = p.read_text(encoding="utf-8")
old = "\nprint(c.write())\n"
assert text.count(old) == 1, text.count(old)
new = ("\n_pk = next(i for i, r in enumerate(c.rows) if r.startswith('## 3. ')); c.rows[_pk + 2] = c.rows[_pk + 2] + ' '  # RED-GUARD PROBE\n"
       "print('RED-GUARD PROBE: one trailing space added to ledger line', _pk + 3)\n"
       "print(c.write())\n")
p.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
print("red-guard probe planted in the workspace copy of the closing tool: section 3, one trailing space, written by the tool itself")
PYEOF
    ;;
esac
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r130_c.sh" > "$WS/c-write.out" 2>&1; PCW=$?
tail -n 14 "$WS/c-write.out" | cut -c1-240
if [ "$MODE" != "green" ]; then
  case "$MODE" in red-dirty) WANT="TREE DIRTY" ;; red-guard) WANT="GUARD FAILED" ;; esac
  echo "=== red mode $MODE: part C (WRITE) exit $PCW (must be non-zero) | commits since $HEAD0: $(git rev-list --count "$HEAD0"..HEAD) (must be 0) | «$WANT» lines: $(grep -c "$WANT" "$WS/c-write.out") (must be at least 1)"
  git checkout -q -- docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md
  cp "$T/r130.py" "$WS/tmp/r130.py"
  if [ "$PCW" -eq 0 ]; then echo "RED PATH WRONG: nothing stopped the commit"; exit 1; fi
  if [ "$(git rev-list --count "$HEAD0"..HEAD)" != "0" ]; then echo "RED PATH WRONG: a commit was made"; exit 1; fi
  if ! grep -q "$WANT" "$WS/c-write.out"; then echo "RED PATH WRONG: no $WANT line — the stop came from elsewhere:"; grep -n -i 'fail\|stop\|error\|dirty\|refus' "$WS/c-write.out" | cut -c1-200; exit 1; fi
  [ -z "$(git status --porcelain)" ] && echo "the restore works: the tree of the clone is clean again at $(git rev-parse --short HEAD); the workspace copy of the tool equals the real tool: $(cmp -s "$T/r130.py" "$WS/tmp/r130.py" && echo yes || echo NO)"
  echo "RED PATH OK ($WANT)"
  date "+own rehearsal $N ($MODE) end %H:%M:%S"
  exit 0
fi
[ "$PCW" -eq 0 ] || { echo "PART C (WRITE) FAILED ($PCW)"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\nkhông còn khóa\n(own rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/$LB-release.log"
echo "=== spot check ==="
"$PY" -X utf8 "$WS/tmp/r130_spotcheck.py" "$CM" "$SM" > "$WS/spotcheck.out" 2>&1; SP=$?
head -n 1 "$WS/spotcheck.out" | cut -c1-120; grep "^RED" "$WS/spotcheck.out" | cut -c1-240; tail -n 1 "$WS/spotcheck.out" | cut -c1-120
[ "$SP" -eq 0 ] || { echo "SPOTCHECK RED ($SP)"; exit 1; }
echo "=== spot check with every seed (each must go red) ==="
SEEDS="$("$PY" -X utf8 -c "import re, sys; print(' '.join(str(n) for n in sorted({int(x) for x in re.findall(r'^[ ]+(\d+): lambda ', open(sys.argv[1], encoding='utf-8').read(), re.M)})))" "$T/r130_spotcheck.py")"
echo "seeds read from the tool: $SEEDS"
[ -n "$SEEDS" ] || { echo "NO SEEDS READ"; exit 1; }
for s in $SEEDS; do
  "$PY" -X utf8 "$WS/tmp/r130_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/$LB-spotcheck-seed-$s.out" 2>&1; SE=$?
  LAST="$(tail -n 1 "$WS/logs/$LB-spotcheck-seed-$s.out")"
  echo "seed $s: exit $SE | ${LAST:0:150}"
  if [ "$SE" -ne 0 ]; then echo "SEED $s EXIT $SE"; exit 1; fi
  case "$LAST" in RED*) ;; *) echo "SEED $s NOT CAUGHT (the last line does not start with RED at column 0)"; exit 1;; esac
done
echo "=== evidence (post-release tool on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r130_evidence.py" "$CM" "$SM" > "$WS/evidence.out" 2>&1; EV=$?
tail -n 4 "$WS/evidence.out" | cut -c1-400
[ "$EV" -eq 0 ] || { echo "EVIDENCE FAILED ($EV)"; exit 1; }
echo "the real lab lock: $([ -e "$W/lab/RUN.lock" ] && echo '!!! A REAL LOCK EXISTS' || echo none) | real HEAD $(git -C "$W/main" rev-parse --short HEAD) | real dirty lines $(git -C "$W/main" status --porcelain | wc -l | tr -d ' ')"
date "+own rehearsal $N (green) end %H:%M:%S"
