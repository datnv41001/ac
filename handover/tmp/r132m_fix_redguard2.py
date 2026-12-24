"""Run 132 (main session): the rehearsal hook of r132.py must change a line INSIDE section 3 (the first line of that section that holds a
pipe): section 3 has no table row, so «the first row after the heading» was the header row of the table of section 7, which the
guard does not protect (red-path attempt 5 of run 132: the records commit went through in the scratch clone). Exact-match patch.
Usage: r132m_fix_redguard2.py"""
from pathlib import Path
p = Path(__file__).resolve().parent / "r132.py"
t = p.read_text(encoding="utf-8")
old = '''    k3 = next(i for i in range(c._line("## 3. "), len(c.rows)) if c.rows[i].startswith("| "))
    trust_text(c.rows[k3])
    c.rows[k3] = c.rows[k3].rstrip()[:-1].rstrip() + " (câu sửa bất hợp pháp của đường đỏ) |"
'''
new = '''    h3 = c._line("## 3. ")
    end3 = next(i for i in range(h3 + 1, len(c.rows)) if c.rows[i].startswith("## "))
    k3 = next(i for i in range(h3 + 1, end3) if "|" in c.rows[i])  # a line INSIDE the protected section (it holds no table row)
    trust_text(c.rows[k3])
    c.rows[k3] = c.rows[k3].rstrip() + " (câu sửa bất hợp pháp của đường đỏ)"
'''
assert t.count(old) == 1
p.write_text(t.replace(old, new), encoding="utf-8", newline="\n")
print("patched the rehearsal hook of r132.py: the fault now lands inside section 3")
