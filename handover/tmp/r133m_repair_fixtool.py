"""Run 133 (main session): repair tmp/r133m_fix_closing.py after a shell heredoc turned the two characters backslash-n into a
real line break inside three string literals (lines that address r132.py 149, 162 and 174): those three edits become substring
edits of the ORIGINAL line (helper subline), so no escape sequence stands in the tool's source any more.
Usage: r133m_repair_fixtool.py"""
from pathlib import Path

T = Path(__file__).resolve().parent
p = T / "r133m_fix_closing.py"
lines = p.read_text(encoding="utf-8").split("\n")
assert lines[70].startswith('one(149, "AD-61 part two tests, targeted tests on SQLite", r\'    assert SQL.split("'), lines[70][:90]
assert lines[80].startswith("blk(179, 185, "), lines[80][:40]
NEW = [
    "subline(149, \"AD-61 part two tests, targeted tests on SQLite\", \"AD-61 part three tests, targeted tests on SQLite\")",
    "subline(162, \"AD-61 part two tests, targeted tests on the lab branch\", \"AD-61 part three tests, targeted tests on the lab branch\")",
    "subline(174, \"mutations of part two of AD-61 (q133_mutate.py, scratch copies only)\", \"mutations of part three of AD-61 (q133_mutate.py, in memory only)\")",
]
assert 'one(155, "assert SV_P == SV_S == len(TESTS_ITEM)"' in lines[73], lines[73][:70]
lines[70:80] = NEW
text = "\n".join(lines)
OLD_HEAD = 'L = text.split("\\n")\n'
assert text.count(OLD_HEAD) == 1, text.count(OLD_HEAD)
text = text.replace(OLD_HEAD, OLD_HEAD + "L0 = list(L)  # the lines of the generated copy before any edit (for the substring edits)\n")
OLD_DEF = "E = []\n"
assert text.count(OLD_DEF) == 1
text = text.replace(OLD_DEF, OLD_HEAD.split("\n")[0] + "\n" + OLD_DEF) if False else text
HELPER = '''

def subline(n, old_part, new_part):
    """replace ONE substring of the original line n (it must stand there once); the rest of the line stays as generated"""
    assert L0[n - 1].count(old_part) == 1, (n, old_part[:50], L0[n - 1].count(old_part))
    blk(n, n, old_part, old_part, L0[n - 1].replace(old_part, new_part))
'''
marker = "\ndef blk(first, last, exp_first, exp_last, new):"
assert text.count(marker) == 1
text = text.replace(marker, HELPER + marker)
compile(text, "fix", "exec")
p.write_text(text, encoding="utf-8", newline="\n")
print("r133m_fix_closing.py repaired (three substring edits, helper subline); compiles")
