"""Run 129 documents agent: the worddiff of the document clone for the main session's reading.
Per edit: the file, the line number, the OLD text and the NEW text exactly as they stand in the clone —
the texts are taken from r129_patch_docs.py (imported, dry, on the before copies; never retyped) and each is
verified against the files: the OLD text must stand exactly once on that line of the before copy, the NEW text
exactly once on that line of the patched clone. Plus the counts of lines and of CR of each file before and after.
Usage: r129-doc-worddiff.py <clone> <before-dir> <out-file>"""
import contextlib
import importlib.util
import io
import sys
from pathlib import Path

clone, before_dir, out_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
TOOL = Path(__file__).resolve().parent / "r129_patch_docs.py"
spec = importlib.util.spec_from_file_location("r129_patch_docs_mod", TOOL)
mod = importlib.util.module_from_spec(spec)
old_argv, sys.argv = sys.argv, [str(TOOL), str(before_dir)]
with contextlib.redirect_stdout(io.StringIO()) as captured:
    spec.loader.exec_module(mod)
sys.argv = old_argv
assert "RESULT: 8 edits checked (dry; nothing written)" in captured.getvalue(), captured.getvalue()
out = []


def say(line):
    out.append(line)
    print(line)


say(f"worddiff of the document clone {clone.name} (before copies in {before_dir.name})")
total = 0
for path, edits in mod.EDITS.items():
    name = path.relative_to(before_dir).as_posix()
    before_text = (before_dir / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
    after_text = (clone / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
    before_lines, after_lines = before_text.split("\n"), after_text.split("\n")
    for label, old, new_raw in edits:
        new = new_raw.format(**mod.VALUES)
        assert "{" not in new and "}" not in new, (name, label, "placeholder left")
        assert before_text.count(old) == 1, (name, label, "OLD not once in before")
        assert after_text.count(new) == 1, (name, label, "NEW not once in after")
        line_no = next(i for i, line in enumerate(after_lines, 1) if new in line)
        assert old in before_lines[line_no - 1], (name, label, line_no, "OLD is not on the same line in before")
        say(f"{label} | {name} | line {line_no}")
        say(f"OLD: {old}")
        say(f"NEW: {new}")
        say("")
        total += 1
assert total == 8, total
for path, edits in mod.EDITS.items():
    name = path.relative_to(before_dir).as_posix()
    b, a = (before_dir / name).read_bytes(), (clone / name).read_bytes()
    say(f"counts | {name} | before: {b.count(chr(10).encode())} lines, {b.count(chr(13).encode())} CR | "
        f"after: {a.count(chr(10).encode())} lines, {a.count(chr(13).encode())} CR | "
        f"lines equal: {b.count(chr(10).encode()) == a.count(chr(10).encode())}, CR equal: {b.count(chr(13).encode()) == a.count(chr(13).encode())}")
say(f"8 edits listed; texts verified in the files of {clone.name} and its before copies")
out_path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
