import json
from pathlib import Path
T = Path(__file__).resolve().parent
led = (T / "r126rec-led44506d8.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
OLDLP = next(r for r in led if r.startswith("| Lượt trước |"))
TEXTS = json.loads((T / "r126-texts.json").read_text(encoding="utf-8"))
for key in ("luottruoc_head", "luottruoc_repairs_intro", "luottruoc_limits", "luottruoc_history"):
    t = TEXTS[key]
    print(key, "| lượt này:", t.count("lượt này"), "| braces:", "{" in t, "| tail:", repr(t[-60:]))
i0 = OLDLP.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = OLDLP.index(ENDM, i0) + len(ENDM)
print("carried lượt này:", OLDLP[i0:i1].count("lượt này"))
import re
print("STILL-like lượt này: n/a")
print("head has {READ}:", "{READ}" in TEXTS["luottruoc_head"])
