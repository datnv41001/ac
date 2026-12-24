"""Run 133 (main session, read-only): print only the SPANS of the ledger at HEAD of the real main that the swaps of run 133
replace or read (each span with its line number), so the old strings of the closing are copied from the document, not from
memory. Usage: r133m_probe_spans.py <out file>"""
import re
import sys
from pathlib import Path

REPO = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/main")
out = Path(sys.argv[1])
lines = (REPO / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
W = []


CURNO = "?"


def row(prefix):
    global CURNO
    CURNO = next(i for i, ln in enumerate(lines, 1) if ln.startswith(prefix))
    return lines[CURNO - 1]


def span(label, text, pattern, flags=0, width=None):
    m = re.search(pattern, text, flags)
    W.append(f"## {label} (L{CURNO}): " + ("NOT FOUND" if not m else (m.group(0) if width is None else m.group(0)[:width])))
    return m


r = row("| AD-61 |")
W.append(f"## section 7 AD-61 row: {len(r)} chars")
W.append(r)
r = row("| T-06 ·")
W.append(f"## section 7 T-06 row: {len(r)} chars")
W.append(r)
for f in ("| 5. ", "| 8. ", "| 10. ", "| 11. ", "| 14. ", "| 15. "):
    s = next(i for i, ln in enumerate(lines) if ln.startswith("### AD-61 · "))
    e = next(i for i in range(s + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
    r = next(ln for ln in lines[s:e] if ln.startswith(f))
    W.append(f"## sheet field {f} ({len(r)} chars)")
    W.append(r)
vk = row("| Việc kế |")
span("Việc kế @ models", vk, r"`\$W/tmp/r13\d\.py` cho lượt.*?(?= `$W/tmp/r1\d\d\.py` cho lượt|; )")
span("Việc kế @ plan", vk, r"Việc kế: lượt \d+ viết.*?không tự quyết;")
W.append("## Việc kế tail (last 500 chars)")
W.append(vk[-500:])
hd = row("| Hạng mục đang làm |")
W.append(f"## Hạng mục đang làm ({len(hd)} chars), last 620 chars")
W.append(hd[-620:])
cp = next(ln for ln in lines if ln.startswith("**Checkpoint cho lượt kế"))
span("Checkpoint @ head", cp, r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", width=120)
span("Checkpoint @ prio", cp, r"Việc ưu tiên: lượt \d+ viết.*?chờ chủ dự án;")
span("Checkpoint @ lich", cp, r"Lịch: ứng dụng báo `enabled` \d, `active` ở đầu lượt \d+ và lượt \d+ \(lượt thứ [\w ]+? liên tiếp\), trước đó `paused` ở đầu lượt \d+")
span("Checkpoint @ autocheck", cp, r"tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt \d+, không tự tạo lịch mới\.")
span("Checkpoint @ begin", cp, r"Bắt đầu bằng:.*?`tests/test_influence\.py`\. Việc dang:")
span("Checkpoint @ parts", cp, r"phép thử của phần một có từ lượt.*?lưu trữ phần B\.")
W.append(f"## Checkpoint row {len(cp)} chars; mentions r78.py {cp.count('r78.py')} times; «chưa chạy lại trên lab dựng lại» {cp.count('chưa chạy lại trên lab dựng lại')}")
st = row("| Sàn test |")
span("Sàn test @ head", st, r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `[0-9a-f]{7}` \(.*?\): \d+ phép thử thu thập, \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \([\d,]+ s\)\. So với sàn trước đó.*?sàn mới [\d,]+\. ")
kt = row("| Kiểm thử |")
span("Kiểm thử @ head", kt, r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lần đạt sàn gần nhất: lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`, sàn mới[^;]*; lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`, \(sàn mới[^;]*\); ")
kn = row("| Kế tiếp |")
W.append(f"## Kế tiếp ({len(kn)} chars), last 700 chars")
W.append(kn[-700:])
lich = row("| Lịch |")
span("Lịch @ totals", lich, r"Một trăm [\w ]*? lượt định kỳ có khóa tính đến lượt này; trong đó [\w ]*? lượt có tiến triển")
span("Lịch @ active", lich, r"trạng thái `\w+` ở đầu lượt \d+ và lượt \d+ \(lượt \d+ mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ [\w ]+? liên tiếp báo hoạt động trở lại; trước đó `enabled` \d, trạng thái `\w+` ở đầu lượt \d+, sau một lượt liên tiếp báo tạm dừng")
span("Lịch @ checked", lich, r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)")
span("Lịch @ sched", lich, r"review 8 gần nhất ở đầu lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} \(lần thứ \d+\), lần thứ \d+ mở ở đầu lượt \d+ \(.*?\); lần rà 32 gần nhất ở đầu lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} \(lần thứ \w+\), lần kế ở đầu lượt \d+ \(.*?\)")
span("Lịch @ gapstale", lich, r"đi qua lần dừng của vòng lặp \(bản thân lần dừng: từ 14:27 ngày 16/12/2026 đến 13:41 ngày 17/12/2026; ghi ở «Lượt trước»\)")
span("Lịch @ nokey", lich, r"[\w ]+ lượt không có khóa")
lp = row("| Lượt trước |")
k = lp.index("Chỉ báo, chưa sửa")
W.append(f"## Lượt trước ({len(lp)} chars): from «Mới báo ở lượt này» to the end ({len(lp) - lp.index('Mới báo ở lượt này, chưa sửa: ')} chars)")
W.append(lp[lp.index("Mới báo ở lượt này, chưa sửa: "):])
for p in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |",
          "| Lượt BUSY hoặc BLOCKED: không có khóa |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |"):
    W.append("## counter " + row(p)[:260])
W.append("## rows with «Đang làm» or IN_PROGRESS in the last cell of section 7")
for i, ln in enumerate(lines, 1):
    if ln.startswith("| ") and ln.rstrip().endswith("| IN_PROGRESS |"):
        W.append(f"L{i}: {ln[:160]}")
out.write_text("\n".join(W) + "\n", encoding="utf-8", newline="\n")
print(f"{out.name}: {len(W)} lines, {sum(len(w) for w in W)} chars")
