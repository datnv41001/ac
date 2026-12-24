import sys
from pathlib import Path
lines = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
i7, i8, i11, i12 = (next(n for n, l in enumerate(lines) if l.startswith(h)) for h in ("## 7.", "## 8.", "## 11.", "## 12."))
rows = [l for l in lines[i7:i8] if l.startswith("| AD-")]
print("section 7 rows", len(rows), "| header:", next(l for l in lines[i7:i8] if l.startswith("| Mã") or l.startswith("| Hạng")))
for key in ("| Kế tiếp |", "| Blocker |", "| Trạng thái lịch", "**Checkpoint cho lượt kế"):
    hit = [l for l in lines if l.startswith(key)]
    print(key, "->", (hit[0][:260] + " … [" + str(len(hit[0])) + " chars]") if hit else "(none)")
last = [l for l in lines[i11:i12] if l.startswith("| ")]
print("last row of section 11:", last[-1][:200])
print("section 11 header:", next(l for l in lines[i11:i12] if l.startswith("| Rủi ro"))[:120])
print("heading 8:", lines[i8][:80], "| heading 9:", next(l for l in lines if l.startswith("## 9."))[:60])
