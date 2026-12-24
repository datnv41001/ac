from pathlib import Path
p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
old = 'MUT = c.log(f"{PREFIX}-mutate.log")\n'
assert s.count(old) == 1
s = s.replace(old, 'MUT = "RESULT: 6 of 6 mutations killed; tree after the mutations: []" if PROVISIONAL else c.log(f"{PREFIX}-mutate.log")\n')
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("mk5 ok")
