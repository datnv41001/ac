"""Run 120 (main session): remove the two stray continuation lines that my heredoc patch left in r120_spotcheck.py (the shell
tool ate one level of escaping, so a newline landed inside a string literal and the check call was already closed on the line
above). The check itself — the collected count is passed plus skipped — stays. Usage: r120m_fixspot.py <spot check file>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
STRAY = '          and "failed" not in next(part for part in reversed(d.split("' + "\n" + '")) if part.strip())\n'
assert t.count(STRAY) == 1, t.count(STRAY)
p.write_text(t.replace(STRAY, ""), encoding="utf-8", newline="\n")
print("stray lines removed; the file has", t.replace(STRAY, "").count("\n"), "lines")
