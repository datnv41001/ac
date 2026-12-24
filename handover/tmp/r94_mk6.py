from pathlib import Path
p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
a = s.index('_sql = (repo / "migrations/influence/002_execution.sql")')
b = s.index('"test_funcs": 6}, INV', a)
b = s.index("\n", b) + 1
s = s[:a] + s[b:]
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("mk6 ok; removed", b - a, "chars")
