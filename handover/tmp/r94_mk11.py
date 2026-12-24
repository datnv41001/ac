"""Run 94: patch the default-suite log assertion of r94.py (the header of this run's log is one line)."""
from pathlib import Path

p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
old = '''    assert DT.split("\\n")[0] == f"tree {CODE} uncommitted=0" and "on the clean tree of the item commit" in DT.split("\\n")[1], DT.split("\\n")[:10]'''
new = '''    assert DT.split("\\n")[0].startswith(f"tree {CODE} uncommitted=0 |") and "on the clean tree of the item commit" in DT.split("\\n")[0], DT.split("\\n")[:10]'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("mk11 ok")
