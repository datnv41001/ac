from pathlib import Path
p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
a = s.index("for number in (")
b = s.index("\n", a)
print("old list:", s[a:b])
s = s[:a] + "for number in (209, 208, 1200, 742, 458, 43, 1208, 746, 462, 21, 26, 12, 14, 6, 14, 10, 9, 4, 25, 2, 7, 19):" + s[b:]
old = '"guards": 13, "routes": 6, "excepts": 6, "test_funcs": 10}, INV'
assert s.count(old) == 1
s = s.replace(old, '"guards": 14, "routes": 6, "excepts": 6, "test_funcs": 10}, INV')
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("mk8 ok")
