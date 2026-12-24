"""Run 111: print the anchors the closing script will swap, from the committed ledger (never typed from memory).
Usage: r111_anchors.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, OUT = sys.argv[1], Path(sys.argv[2])
led = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
rows = led.split("\n")
out = []


def row(prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def around(text, needle, before=120, after=260):
    """The segment around a needle; a count other than one is reported in the line (the closing script asserts what it swaps)."""
    if text.count(needle) != 1:
        return f"(count {text.count(needle)} of {needle!r}) " + (text[max(0, text.index(needle) - before):text.index(needle) + len(needle) + after] if needle in text else "(absent)")
    i = text.index(needle)
    return text[max(0, i - before):i + len(needle) + after]


for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    out.append(f"COUNTER {row(f'| {label} |')}")
item = row("| AD-60 |")
out.append("ITEM TAIL " + item[-330:])
hd = row("| Hạng mục đang làm |")
out.append("HD 1 " + around(hd, "; còn cập nhật tài liệu module, dòng MKT-14 và đóng ở mức L3 trong lab.", 200, 60))
out.append("HD 2 " + around(hd, "Việc kế: lượt 111 lấy khóa bằng mã `AD-60`", 40, 420))
vk = row("| Việc kế |")
out.append("VK 1 " + around(vk, "Việc kế: lượt 111 lấy khóa bằng mã `AD-60`", 60, 420))
def maybe(text, needle, before=120, after=260):
    """The segment around a needle that may be absent or repeated: report the count, never assert."""
    if text.count(needle) != 1:
        return f"(count {text.count(needle)} of {needle!r}) " + (text[max(0, text.index(needle) - before):text.index(needle) + len(needle) + after] if needle in text else "")
    return around(text, needle, before, after)


out.append("VK 2 " + maybe(vk, "lượt kế nữa", 200, 420))
out.append("VK 2b " + maybe(vk, "sau đó", 300, 200))
out.append("VK 2c " + maybe(vk, "cập nhật tài liệu module cho lối rút lại", 200, 300))
out.append("VK 3 " + around(vk, "mẫu `$W/tmp/r110.py`", 420, 520))
lich = row("| Lịch |")
out.append("LICH 1 " + around(lich, "lần kiểm gần nhất", 20, 80))
out.append("LICH 2 " + around(lich, "`active` ở đầu lượt 109 và lượt 110", 30, 260))
out.append("LICH 3 " + around(lich, "lượt định kỳ có khóa tính đến lượt này", 60, 120))
ke = row("| Kế tiếp |")
i = ke.rindex("; Lượt 110 (")
out.append("KE TAIL " + ke[i:])
cp = [r for r in rows if r.startswith("**Checkpoint cho lượt kế")][0]
out.append(f"CP LEN {len(cp)}")
for needle, b, a in (("Việc ưu tiên: lượt 111 lấy khóa bằng mã `AD-60`", 60, 330), ("(3) sau bản cập nhật của tài liệu module cho lối rút lại", 20, 420), ("mẫu `$W/tmp/r110.py`", 160, 420),
                     ("Bắt đầu bằng:", 20, 330), ("`active` ở đầu lượt 109 và lượt 110 (sau chuỗi", 80, 200), ("tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 111", 60, 160),
                     ("Lần review 8 kế (lần thứ 14)", 20, 160), ("trong khi chưa đẩy lên GitHub cho tới khi chủ dự án yêu cầu", 60, 160)):
    out.append(f"CP [{needle[:28]}] " + maybe(cp, needle, b, a))
start = next(i for i, r in enumerate(rows) if r.startswith("### AD-60 · "))
end = next(i for i in range(start + 1, len(rows)) if rows[i].startswith(("### ", "## ")))
out.append(f"SHEET heading: {rows[start][:80]} | rows {start}..{end}")
for r in rows[start:end]:
    m = re.match(r"^\| (\d+)\. ", r)
    if m and m.group(1) in ("10", "11", "14", "15"):
        out.append(f"FIELD {m.group(1)} len {len(r)} tail: " + r[-330:])
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("anchors written:", len(out))
