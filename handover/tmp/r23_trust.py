from pathlib import Path
path = Path(r"C:\Users\PC\Documents\Codex\2026-11-23\o\outputs\AMC-STRATEGY-PROVENANCE-01\tmp\r23.py")
text = path.read_text(encoding="utf-8")
old = 'HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"\n'
assert text.count(old) == 1
new = old + ('from run_close import NUMBER\n'
             'for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):\n'
             '    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(f"| {field} |")]))\n')
path.write_text(text.replace(old, new), encoding="utf-8")
print("trust lines added")
