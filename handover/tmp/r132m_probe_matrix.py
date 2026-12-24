"""Run 132 (main session): READ-ONLY — the conventions of the matrix section «Dòng thêm bởi AD-19» (cell count, the SQLite and
lab cells) and the test that reads this section, so that the rows of run 132 follow them. Output: tmp/r132m-model-matrix2.out
Usage: r132m_probe_matrix.py"""
from pathlib import Path

W = Path(__file__).resolve().parent.parent
raw = (W / "main" / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes().decode("utf-8")
L = raw.split("\r\n")
s = next(i for i, x in enumerate(L) if x.startswith("## Dòng thêm bởi AD-19"))
rows = [y for y in L[s:] if y.startswith("| ") and not y.startswith("| Lượt ghi dòng") and not y.startswith("|---")]
shapes = {}
for r in rows:
    c = [x.strip() for x in r.strip().strip("|").split("|")]
    key = (len(c), c[4] if len(c) > 5 else "?", c[5] if len(c) > 5 else "?")
    shapes[key] = shapes.get(key, 0) + 1
out = [f"rows in the section: {len(rows)}", f"(cells, sqlite cell, lab cell) -> count: {sorted(shapes.items())}"]
out.append("--- rows whose SQLite cell is not «đạt» (first 4, 260 chars):")
out += [r[:260] for r in rows if [x.strip() for x in r.strip().strip("|").split("|")][4] != "đạt"][:4]
src = (W / "main" / "tests" / "test_threat_model_stage3.py").read_text(encoding="utf-8")
out.append(f"--- tests/test_threat_model_stage3.py ({src.count(chr(10))} lines):")
out.append(src)
(W / "tmp" / "r132m-model-matrix2.out").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"written: {len(rows)} rows; shapes {sorted(shapes.items())}")
