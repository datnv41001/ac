from pathlib import Path
path = Path(r"C:\Users\PC\Documents\Codex\2026-11-23\o\outputs\AMC-STRATEGY-PROVENANCE-01\tmp\r23.py")
text = path.read_text(encoding="utf-8")
old = ('for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):\n'
       '    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(f"| {field} |")]))\n')
assert text.count(old) == 1
new = ('def brief_line(field):\n'
       '    start = c._line(HEAD)\n'
       '    end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))\n'
       '    found = [i for i in range(start, end) if c.rows[i].startswith(f"| {field} |")]\n'
       '    assert len(found) == 1, (field, len(found))\n'
       '    return c.rows[found[0]]\n\n\n'
       'for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):\n'
       '    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(brief_line(field)))\n')
path.write_text(text.replace(old, new), encoding="utf-8")
print("trust lines fixed")
