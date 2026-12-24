"""Run 132 (main session): one exact-match patch of the two harness defects the first red-path run showed (nothing here touches a
lock-phase tool):
  (1) the red script looked for the refusal message in its own tee'd log, while the output of the script under test went to
      /dev/null -> the output of each script under test goes to tmp/r132-red-<case>-<n>-out.log and the grep reads that file;
  (2) the red script used a workspace of its own name, but the setup always built tmp/r132-rec-w -> the setup takes the name
      from the environment R132_WS (default r132-rec-w) and the red script exports R132_WS=r132-rec-w-red.
Usage: r132m_fix_red.py"""
from pathlib import Path

T = Path(__file__).resolve().parent
p = T / "r132_red.sh"
t = p.read_text(encoding="utf-8")
OUT = '"$T/r132-red-$CASE-$N-out.log"'
edits = [
    ('R="$C" WS="$WS" REHEARSAL=1 bash "$T/r132_c.sh" > /dev/null 2>&1; RC=$?', f'R="$C" WS="$WS" REHEARSAL=1 bash "$T/r132_c.sh" > {OUT} 2>&1; RC=$?', 3),
    ('grep -q "TREE DIRTY" "$T/r132-red-$CASE-$N.log"', f'grep -q "TREE DIRTY" {OUT}', 1),
    ('grep -qE "HEAD MOVED|NEITHER THE ITEM COMMIT" "$T/r132-red-$CASE-$N.log"', f'grep -qE "HEAD MOVED|NEITHER THE ITEM COMMIT" {OUT}', 1),
    ('R="$C" WS="$WS" SRC="$T/r132-clone" REHEARSAL=1 bash "$T/r132_item.sh" > /dev/null 2>&1; RC=$?', f'R="$C" WS="$WS" SRC="$T/r132-clone" REHEARSAL=1 bash "$T/r132_item.sh" > {OUT} 2>&1; RC=$?', 1),
    ('grep -q "SHA256 DIFFERS FROM THE MARKER" "$T/r132-red-$CASE-$N.log"', f'grep -q "SHA256 DIFFERS FROM THE MARKER" {OUT}', 1),
    ('grep -qE "THE FACTS STEP FAILED" "$T/r132-red-$CASE-$N.log"', f'grep -qE "THE FACTS STEP FAILED" {OUT}', 1),
    ('R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r132_c.sh" > /dev/null 2>&1; RC=$?', f'R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r132_c.sh" > {OUT} 2>&1; RC=$?', 1),
    ('grep -qE "GUARD FAILED|protected section changed" "$T/r132-red-$CASE-$N.log"', f'grep -qE "GUARD FAILED|protected section changed" {OUT}', 1),
    ('WS="$T/r132-rec-w-red"\n', 'WS="$T/r132-rec-w-red"\nexport R132_WS=r132-rec-w-red  # the setup builds the workspace of the red paths under this name\n', 1),
]
for old, new, count in edits:
    assert t.count(old) == count, (old[:60], t.count(old), count)
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8", newline="\n")
s = T / "r132_rehearse_setup.py"
u = s.read_text(encoding="utf-8")
old = 'WS = W / "tmp" / "r132-rec-w"\n'
assert u.count(old) == 1
u = u.replace(old, 'WS = W / "tmp" / os.environ.get("R132_WS", "r132-rec-w")  # the red paths build theirs under another name\n')
s.write_text(u, encoding="utf-8", newline="\n")
print("patched: r132_red.sh (9 spans) and r132_rehearse_setup.py (1 span)")
