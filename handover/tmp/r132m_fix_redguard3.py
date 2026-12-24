"""Run 132 (main session): section 3 of the ledger holds no pipe at all, so the rehearsal hook takes the first non-empty line AFTER
the heading (a text line of the protected section) and appends the sentence there. Exact-match patch of r132.py.
Usage: r132m_fix_redguard3.py"""
from pathlib import Path
p = Path(__file__).resolve().parent / "r132.py"
t = p.read_text(encoding="utf-8")
old = '''    k3 = next(i for i in range(h3 + 1, end3) if "|" in c.rows[i])  # a line INSIDE the protected section (it holds no table row)
    trust_text(c.rows[k3])
    c.rows[k3] = c.rows[k3].rstrip() + " (câu sửa bất hợp pháp của đường đỏ)"
'''
new = '''    k3 = next(i for i in range(h3 + 1, end3) if c.rows[i].strip())  # the first text line INSIDE the protected section (it holds no table row)
    assert not c.rows[k3].startswith("## "), c.rows[k3][:40]
    trust_text(c.rows[k3])
    c.rows[k3] = c.rows[k3].rstrip() + " (câu sửa bất hợp pháp của đường đỏ)"
'''
assert t.count(old) == 1
p.write_text(t.replace(old, new), encoding="utf-8", newline="\n")
print("patched: the fault lands on the first text line of section 3")
