#!/usr/bin/env bash
# Run 131 (records agent): the RED PATHS — each one must STOP BEFORE THE COMMIT (and mostly before the write), with a clear
# refusal message, on scratch clones only. Cases:
#   dirty     an untracked file in the clone: part C (dry stage) refuses TREE DIRTY
#   wronghead the clone reset to the commit before 88b5a33: part C refuses the head check
#   marker    one hex digit of the freeze marker changed in the workspace: part ITEM refuses at the sha256 check
#   mutresult the mutation placeholder log altered (5 of 6): the facts step of part C refuses before the dry run
#   protected a row of PROTECTED ledger section 3 changed after the dry run: the write succeeds, the GUARD refuses before
#             the records commit
# Usage: r131_red.sh <dirty|wronghead|marker|mutresult|protected> <case n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; CASE="${1:-dirty}"; N="${2:-1}"
exec > >(tee "$T/r131-red-$CASE-$N.log") 2>&1
BASE="$T/r131-rec-clone-red"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
WS="$T/r131-rec-w-red"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" && git reset -q --hard 88b5a33 && git clean -fdq
rm -rf "$WS"
echo "=== red path $CASE (clone $C) ==="
case "$CASE" in
  dirty)
    echo "deliberately untracked" > UNTRACKED-RED.txt
    R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_c.sh" > /dev/null 2>&1; RC=$?
    grep -q "TREE DIRTY" "$T/r131-red-$CASE-$N.log" && [ "$RC" -ne 0 ] && { echo "RED OK: part C refused the dirty tree (exit $RC), nothing written"; git -C "$C" log -1 --format='%h %s' | cut -c1-100; exit 0; }
    echo "RED FAILED: exit $RC"; tail -5 "$T/r131-red-$CASE-$N.log" | cut -c1-200; exit 1 ;;
  wronghead)
    git reset -q --hard 88b5a33~1
    R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_c.sh" > /dev/null 2>&1; RC=$?
    grep -qE "HEAD MOVED|NEITHER THE ITEM COMMIT" "$T/r131-red-$CASE-$N.log" && [ "$RC" -ne 0 ] && { echo "RED OK: part C refused the wrong head (exit $RC)"; git -C "$C" log -1 --format='%h %s' | cut -c1-100; exit 0; }
    echo "RED FAILED: exit $RC"; tail -5 "$T/r131-red-$CASE-$N.log" | cut -c1-200; exit 1 ;;
  marker|mutresult)
    ARGS=(); [ "$CASE" = "mutresult" ] || ARGS=()
    "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" > /dev/null 2>&1 || { echo "SETUP FAILED"; exit 1; }
    R="$C" WS="$WS" SRC="$T/r131-clone" REHEARSAL=1 bash "$T/r131_a.sh" > /dev/null 2>&1 || { echo "PART A FAILED"; exit 1; }
    if [ "$CASE" = "marker" ]; then
      M="$WS/tmp/r131-doc-ready.txt"
      "$PY" -X utf8 - "$M" <<'PYEOF'
import sys, re
from pathlib import Path
p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
m = re.search(r"^([0-9a-f]{64})  tests/test_support_desk\.py$", t, re.M)
flipped = m.group(1)[0] + ("0" if m.group(1)[1] != "0" else "1") + m.group(1)[2:]
p.write_text(t.replace(m.group(1), flipped, 1), encoding="utf-8", newline="")
print("one hex digit of the support-desk hash flipped in the marker")
PYEOF
      R="$C" WS="$WS" SRC="$T/r131-clone" REHEARSAL=1 bash "$T/r131_item.sh" > /dev/null 2>&1; RC=$?
      grep -q "SHA256 DIFFERS FROM THE MARKER" "$T/r131-red-$CASE-$N.log" && [ "$RC" -ne 0 ] && { echo "RED OK: part ITEM refused at the sha256 check (exit $RC), no item commit"; git -C "$C" log -1 --format='%h %s' | cut -c1-100; exit 0; }
      echo "RED FAILED: exit $RC"; tail -5 "$T/r131-red-$CASE-$N.log" | cut -c1-200; exit 1
    fi
    # mutresult: run the item phase green first (reusing the attempt-3 logs keeps the default suite), then tamper the driver log
    if [ -d "${REUSE:-}" ]; then "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" --reuse-logs "$(cygpath -m "$REUSE")" > /dev/null 2>&1; fi
    R="$C" WS="$WS" SRC="$T/r131-clone" REHEARSAL=1 bash "$T/r131_item.sh" > /dev/null 2>&1 || { echo "PART ITEM FAILED (unexpected)"; exit 1; }
    CODE7="$(tr -d '[:space:]' < "$WS/tmp/r131-item-commit-rehearsal.txt")"
    "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" --default-tree "$CODE7" > /dev/null 2>&1
    "$PY" -X utf8 - "$WS/logs/AD-61b-mut-lab-1.log" <<'PYEOF'
import sys
from pathlib import Path
p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
assert "RESULT: 6 of 6 mutations killed" in t
p.write_text(t.replace("RESULT: 6 of 6 mutations killed", "RESULT: 5 of 6 mutations killed", 1), encoding="utf-8", newline="")
print("the mutation log altered: 5 of 6")
PYEOF
    R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_c.sh" > /dev/null 2>&1; RC=$?
    grep -qE "THE FACTS STEP FAILED" "$T/r131-red-$CASE-$N.log" && [ "$RC" -ne 0 ] && { echo "RED OK: the facts step refused the altered mutation log (exit $RC), no dry run, no write"; git -C "$C" log -1 --format='%h %s' | cut -c1-100; exit 0; }
    echo "RED FAILED: exit $RC"; tail -8 "$T/r131-red-$CASE-$N.log" | cut -c1-200; exit 1 ;;
  protected)
    "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" > /dev/null 2>&1 || { echo "SETUP FAILED"; exit 1; }
    if [ -d "${REUSE:-}" ]; then "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" --reuse-logs "$(cygpath -m "$REUSE")" > /dev/null 2>&1; fi
    R="$C" WS="$WS" SRC="$T/r131-clone" REHEARSAL=1 bash "$T/r131_a.sh" > /dev/null 2>&1 || { echo "PART A FAILED"; exit 1; }
    R="$C" WS="$WS" SRC="$T/r131-clone" REHEARSAL=1 bash "$T/r131_item.sh" > /dev/null 2>&1 || { echo "PART ITEM FAILED"; exit 1; }
    CODE7="$(tr -d '[:space:]' < "$WS/tmp/r131-item-commit-rehearsal.txt")"
    "$PY" -X utf8 "$T/r131_rehearse_setup.py" "$WM" "$CM" --default-tree "$CODE7" > /dev/null 2>&1
    R="$C" WS="$WS" REHEARSAL=1 bash "$T/r131_c.sh" > "$T/r131-red-$CASE-$N-dry.log" 2>&1 || { echo "DRY FAILED (unexpected)"; exit 1; }
    "$PY" -X utf8 - "$C" <<'PYEOF'
import subprocess, sys
from pathlib import Path
c = Path(sys.argv[1])
led = c / "docs" / "AMC-AUTO-DEV-LEDGER.md"
t = led.read_text(encoding="utf-8")
anchor = t.index("## 3. ")
line_at = t.index("\n", t.index("|", anchor)) + 2
rows = t[line_at:].split("\n")
rows[0] = rows[0] + " (câu sửa bất hợp pháp của đường đỏ)"  # one protected row gains a sentence
led.write_text(t[:line_at] + "\n".join(rows), encoding="utf-8", newline="")
print("a protected section-3 row changed after the dry run")
PYEOF
    R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r131_c.sh" > /dev/null 2>&1; RC=$?
    if grep -qE "GUARD FAILED|protected section changed" "$T/r131-red-$CASE-$N.log" && [ "$RC" -ne 0 ]; then
      NCOMMITS=$(git -C "$C" log --oneline 88b5a33..HEAD | wc -l | tr -d ' ')
      echo "RED OK: the guard refused the protected-section change (exit $RC) BEFORE the records commit; commits after 88b5a33: $NCOMMITS (item + records expected 2, a records commit must NOT exist)"
      git -C "$C" log --oneline 88b5a33..HEAD | cut -c1-110
      git -C "$C" log -1 --format=%s | grep -q "records" && { echo "RED FAILED: a records commit exists"; exit 1; }
      exit 0
    fi
    echo "RED FAILED: exit $RC"; tail -8 "$T/r131-red-$CASE-$N.log" | cut -c1-200; exit 1 ;;
  *) echo "CASE WRONG: $CASE"; exit 1 ;;
esac
