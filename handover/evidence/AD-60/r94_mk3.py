from pathlib import Path
p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)
rep('''RED, SQ, LAB = verdict(f"{PREFIX}-red.log"), verdict(f"{PREFIX}-sqlite-3.log"), verdict(f"{PREFIX}-lab-final.log")
if PROVISIONAL:
    LAB = list(c.fact(provisional_lab=(None, "26", None, None, "0.00"))["provisional_lab"])
''', '''RED, SQ = verdict(f"{PREFIX}-red.log"), verdict(f"{PREFIX}-sqlite-3.log")
if PROVISIONAL:
    LAB = list(c.fact(provisional_lab=(None, "26", None, None, "0.00"))["provisional_lab"])
else:
    LAB = verdict(f"{PREFIX}-lab-final.log")
''')
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("stage 3b ok")
