"""Run 128 (main session): one last fix of tmp/r128m_memory_patch.py (one parenthesis too many after «three variants»). Usage: r128m_fixmem5.py <tmp dir>"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "r128m_memory_patch.py"
text = p.read_text(encoding="utf-8")
old, new = "found five faults and run three variants))", "found five faults and run three variants)"
assert text.count(old) == 1, text.count(old)
p.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
print("memory patch fixed: 1 replacement")
