from pathlib import Path
p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
old = '''for name in ("fingerprint-check.log", "fingerprint-check-2.log"):
    assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-{name}"), name
'''
assert s.count(old) == 1
s = s.replace(old, '''assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-fingerprint-check.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fingerprint-check-2.log")
''')
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("mk7 ok")
