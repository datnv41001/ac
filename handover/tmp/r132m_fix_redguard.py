"""Run 132 (main session): the red path «protected» must reach the GUARD. Planting the fault in the working tree made part C stop
at its first check («TREE DIRTY») before the write (the lesson of run 130: the fault has to be written by the closing tool
itself). Two exact-match patches:
  (1) r132.py gains a rehearsal-only hook: with R132_RED_GUARD=1 the closing itself appends one sentence to the first table row
      of PROTECTED ledger section 3 just before the GUARD line (inert unless the variable is set; the lock script never sets it;
      even if it were set the guard refuses before the records commit);
  (2) r132_red.sh no longer tampers the file: it sets R132_RED_GUARD=1 on the WRITE=1 call only (the dry run stays clean).
Usage: r132m_fix_redguard.py"""
from pathlib import Path

T = Path(__file__).resolve().parent
p = T / "r132.py"
t = p.read_text(encoding="utf-8")
old = '# --- the guard line, the facts file, the tally fold, the write ----------------------------------------------------------------------------\n'
assert t.count(old) == 1
new = old + '''if os.environ.get("R132_RED_GUARD") == "1":  # rehearsal of the red path «protected» only: the fault is written by THIS tool, so it reaches the guard
    k3 = next(i for i in range(c._line("## 3. "), len(c.rows)) if c.rows[i].startswith("| "))
    trust_text(c.rows[k3])
    c.rows[k3] = c.rows[k3].rstrip()[:-1].rstrip() + " (câu sửa bất hợp pháp của đường đỏ) |"
'''
t = t.replace(old, new)
p.write_text(t, encoding="utf-8", newline="\n")
r = T / "r132_red.sh"
s = r.read_text(encoding="utf-8")
a = s.index('    "$PY" -X utf8 - "$C" <<\'PYEOF\'\nimport sys\nfrom pathlib import Path\nc = Path(sys.argv[1])')
b = s.index("PYEOF\n", a + 10) + len("PYEOF\n")
s = s[:a] + '    echo "the fault of this red path is written by the closing tool itself (R132_RED_GUARD=1 on the WRITE=1 call)"\n' + s[b:]
old2 = '    R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r132_c.sh" > "$T/r132-red-$CASE-$N-out.log" 2>&1; RC=$?\n'
assert s.count(old2) == 1
s = s.replace(old2, '    R132_RED_GUARD=1 R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r132_c.sh" > "$T/r132-red-$CASE-$N-out.log" 2>&1; RC=$?\n')
r.write_text(s, encoding="utf-8", newline="\n")
print("patched r132.py (rehearsal hook) and r132_red.sh (the fault now comes from the closing tool)")
