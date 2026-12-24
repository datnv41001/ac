from pathlib import Path
led = Path(Path(__file__).resolve().parent / "r126rec-led44506d8.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
OLDLP = next(r for r in led if r.startswith("| Lượt trước |"))
i0 = OLDLP.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = OLDLP.index(ENDM, i0) + len(ENDM)
CARRIED = OLDLP[i0:i1]
pos = 0
while True:
    p = CARRIED.find("lượt này", pos)
    if p < 0:
        break
    print(f"@{p}: …{CARRIED[max(0, p - 90):p + 30]}…")
    pos = p + 1
