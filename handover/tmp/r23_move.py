from pathlib import Path
path = Path(r"C:\Users\PC\Documents\Codex\2026-11-23\o\outputs\AMC-STRATEGY-PROVENANCE-01\tmp\r23.py")
lines = path.read_text(encoding="utf-8").split("\n")
definition = next(l for l in lines if l.startswith('AD54 = (f"| AD-54 |'))
lines.remove(definition)
i = next(n for n, l in enumerate(lines) if l.startswith('c.after("| AD-53 |", [AD54])'))
lines.insert(i, definition)
path.write_text("\n".join(lines), encoding="utf-8")
print("moved the definition; neighbours:", lines[i - 1][:30], "|", lines[i + 2][:40])
