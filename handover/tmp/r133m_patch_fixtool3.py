"""Run 133 (main session): the line-450 edit of tmp/r133m_fix_closing.py replaced the whole line by its f-string tail (the
c.swap prefix was lost); it becomes a substring edit. Usage: r133m_patch_fixtool3.py"""
from pathlib import Path

T = Path(__file__).resolve().parent
p = T / "r133m_fix_closing.py"
lines = p.read_text(encoding="utf-8").split("\n")
hits = [i for i, ln in enumerate(lines) if ln.startswith('one(450, "(phép thử của phần hai AD-61 trong", ')]
assert len(hits) == 1, hits
lines[hits[0]] = 'subline(450, "(phép thử của phần hai AD-61 trong", "(phép thử của phần ba AD-61 trong")'
text = "\n".join(lines)
compile(text, "fix", "exec")
p.write_text(text, encoding="utf-8", newline="\n")
print("patched: line 450 is a substring edit now")
