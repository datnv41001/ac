"""Run 78: read-back of the memory write — the note and the index on disk must equal the two parts of the last dry run.
Usage: r78_memory_readback.py <dry file> <note> <index> <index before this write>"""
import sys
from pathlib import Path

note_part, index_part = (part.encode("utf-8") for part in Path(sys.argv[1]).read_text(encoding="utf-8").split("\n\n===== INDEX =====\n"))
note, index = Path(sys.argv[2]).read_bytes(), Path(sys.argv[3]).read_bytes()
assert note == note_part and index == index_part, (len(note), len(note_part), len(index), len(index_part))
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
state = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
pointer = [line for line in index.decode("utf-8").split("\n") if line.startswith("- [AMC project location & env caveats](")]
assert len(state) == 1 and lines[state[0]].startswith("- Current state after run 78 (2026-12-13 23:51, HEAD `b2528be`") and len(pointer) == 1
assert " state after run 78 (2026-12-13 23:51, HEAD `b2528be`): " in pointer[0] and "run 77 (" not in pointer[0]
entries = sum(1 for line in index.decode("utf-8").split("\n") if line.startswith("- ["))
before = sum(1 for line in Path(sys.argv[4]).read_text(encoding="utf-8").split("\n") if line.startswith("- ["))
assert entries == before, "the number of index entries changed"
print(f"read-back equal: note {len(note)} bytes, {len(lines)} lines, state bullet at line {state[0] + 1} ({len(lines[state[0]])} chars); "
      f"index {len(index)} bytes, pointer {len(pointer[0])} chars; index entries {entries} (the same as before the write)")
