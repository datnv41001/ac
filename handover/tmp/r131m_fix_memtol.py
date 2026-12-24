"""Run 131 (main session, post-release): repair of tmp/r131m_memory_patch.py — its second pass (rehearsed on a copy) stopped on
«the feedback file on disk differs»: the APPLICATION'S OWN MEMORY WRITER adds to and rewraps memory files after they were written
(the feedback file gained two sections and metadata keys; the feedback index line, a feedback paragraph and two frontmatters
changed too). The tool asserted byte equality. Now the tool touches only what it owns and tolerates everything else:
  - the closed record: only the paragraph «Post-release and main-session usage: …» is replaced (or appended when missing);
  - an index line or a state bullet that exists is kept as it stands; one that is missing is inserted;
  - a feedback file that exists is kept; an appended paragraph counts as present when its first 60 characters stand in the file.
Usage: r131m_fix_memtol.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131m_memory_patch.py"
t = path.read_text(encoding="utf-8")
EDITS = [
    ('''if target.exists():
    old = target.read_bytes().decode("utf-8")
    assert old.split(MARK)[0] == CORE.split(MARK)[0], "the closed record on disk differs outside its last paragraph"
    target.write_bytes(CORE.encode("utf-8"))
    REPORT.append(f"{NEW}: last paragraph updated ({'DONE' if DONE else 'STILL OPEN'})")
''',
     '''if target.exists():
    # the application's own memory writer may add to or rewrap a file after it was written: the tool replaces ONLY the paragraph it
    # owns (from the marker to the next blank line) and asserts nothing about the rest of the file
    old = target.read_bytes().decode("utf-8")
    tail = CORE.split(MARK, 1)[1].rstrip("\\n")
    if MARK in old:
        before, rest = old.split(MARK, 1)
        after = rest.split("\\n\\n", 1)[1] if "\\n\\n" in rest else ""
        new = before + MARK + tail + ("\\n\\n" + after if after else "") + "\\n"
        REPORT.append(f"{NEW}: the post-release paragraph replaced ({'DONE' if DONE else 'STILL OPEN'})")
    else:
        new = old.rstrip("\\n") + "\\n" + MARK + tail + "\\n"
        REPORT.append(f"{NEW}: the post-release paragraph appended ({'DONE' if DONE else 'STILL OPEN'})")
    target.write_bytes(new.encode("utf-8"))
'''),
    ('''if fb.exists():
    assert fb.read_bytes().decode("utf-8") == FBTEXT, "the feedback file on disk differs"
    REPORT.append(f"kept {FB}")
''',
     '''if fb.exists():
    REPORT.append(f"kept {FB} (the application's memory writer may have added to it)")
'''),
    ('''else:
    assert len(i_new) == 1 and lines[i_new[0]] == INDEX, "the closed index line of run 131 differs"
    REPORT.append("MEMORY.md: closed index line of run 131 kept")
i_new = line_once(text="\\n".join(lines), prefix=f"- [AMC run 131 closed]({NEW}) — ", name="MEMORY run-131 closed line")
lines = "\\n".join(lines).split("\\n")
if not any(l.startswith("- [AMC: usage-limit stall and takeover of a stopped agent](") for l in lines):
    lines.insert(i_new + 1, FBINDEX)
    REPORT.append("MEMORY.md: feedback index line inserted")
else:
    assert lines[i_new + 1] == FBINDEX, "the feedback index line differs"
    REPORT.append("MEMORY.md: feedback index line kept")
''',
     '''elif not i_new:
    lines.insert(line_once("\\n".join(lines), "- [AMC run 130 closed](amc-run-130-closed.md) — ", "MEMORY run-130 index line"), INDEX)
    REPORT.append("MEMORY.md: closed index line of run 131 inserted above run 130")
else:
    REPORT.append("MEMORY.md: closed index line of run 131 kept as it stands")
i_new = line_once(text="\\n".join(lines), prefix=f"- [AMC run 131 closed]({NEW}) — ", name="MEMORY run-131 closed line")
lines = "\\n".join(lines).split("\\n")
if not any(l.startswith("- [AMC: usage-limit stall and takeover of a stopped agent](") for l in lines):
    lines.insert(i_new + 1, FBINDEX)
    REPORT.append("MEMORY.md: feedback index line inserted")
else:
    REPORT.append("MEMORY.md: feedback index line kept as it stands")
'''),
    ('''    i = line_once(text, "- Current state after run 131 (", "location: the run-131 state bullet")
    assert lines[i] == NEWHEAD, "the run-131 state bullet differs"
    REPORT.append("location: the run-131 state bullet is already there")
''',
     '''    line_once(text, "- Current state after run 131 (", "location: the run-131 state bullet")
    REPORT.append("location: the run-131 state bullet is already there (kept as it stands)")
'''),
    ('''    head = paragraph.strip().split("\\n")[0][:60]
    if paragraph.strip() in text:
''',
     '''    head = paragraph.strip().split("\\n")[0][:60]
    if head in text:  # the application's memory writer may have rewrapped the file: the first 60 characters identify the paragraph
'''),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:70])
    t = t.replace(old, new)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131m_memory_patch.py repaired: tolerant second pass ({len(EDITS)} edits); {len(t.splitlines())} lines")
