"""Run 80: count the phrases of the preview by script (a lint of zero problems is not proof) and probe one number of a decision row.
Usage: r80_check.py <W>"""
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
sys.path.insert(0, str(W / "tmp"))
from run_close import NUMBER, SHAPES  # noqa: E402

print("NUMBER on a sample:", [m.group(0) for m in NUMBER.finditer("a (0,5 gi\u1edd) b")])
text = (W / "tmp" / "r80_preview.txt").read_text(encoding="utf-8")
first = text.index("\nLEDGER\n")
last = text.index("\nPROBLEMS\n")
body = text[first:last]
ledger, archive = body.split("\nARCHIVE\n")
_, lessons = archive.split("\nLESSONS\n")
lines = ledger.split("\n")
row58 = [line for line in lines if line.startswith("| AD-58 |")]
sheet = [line for line in lines if line.startswith("| ") and re.match(r"^\| \d+\. ", line)]
print("ledger lines:", len([line for line in lines if line.strip()]), "| sheet field rows:", len(sheet), "| decisions:", len([line for line in archive.split("\n") if line.startswith("| 14/12/2026 |") and line.count(" | ") == 5]),
      "| sources:", len([line for line in archive.split("\n") if line.startswith("| 14/12/2026 |") and line.count(" | ") == 6]), "| lessons:", len([line for line in lessons.split("\n") if line.strip()]))
MUST = {
    "`AD-58`": 11, "(IN_PROGRESS)": 2, "IN_PROGRESS": 6, "bảy quyết định": 4, "Bảy quyết định": 2, "hai bài học": 3, "ba bài học": 2, "`9fa285f`": 5,
    "lượt thứ bảy liên tiếp": 2, "cả bảy lượt": 2, "ở đầu bảy lượt 74, 75, 76, 77, 78, 79 và 80 liên tiếp": 2, "Tám mươi lượt định kỳ có khóa": 1,
    "bảy mươi chín lượt có tiến triển": 1, "trước khi viết mã": 8, "biểu giá dịch vụ, báo giá, đơn hàng của khách thành SOW": 4,
    "số 128, 129 và 130": 1, "128. ": 1, "129. ": 1, "130. ": 1, "aproblems": 0, "run_close-r79.py": 2, "không đổi số. Trước đó, lượt 23:08 ngày 13/12/2026 trên cây `6818319`": 1,
    "(giao diện của AD-56; lượt đó không đổi tệp mã Python dưới `app/` hay `migrations/`): 1141 thu thập, 715 đạt, 426 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (364,44 s)": 1,
}
GONE = ["sáu lượt 74", "cả sáu lượt", "Bảy mươi chín lượt định kỳ", "bảy mươi tám lượt có tiến triển", "Không còn hạng mục IN_PROGRESS",
        "Việc kế: mở `AD-58` bằng phiếu", "`AD-58`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của bốn module) còn mở", "Đầu lượt 80 nếu vẫn báo",
        "lượt 79 nhả khóa lúc 23:51:53", "chưa viết mã. |", "OPEN 38", "IN_PROGRESS 0", "viết mã phần một theo phiếu (phép thử cháy trước, rồi migration và API), rồi AD-57"]
bad = 0
for phrase, want in MUST.items():
    got = body.count(phrase)
    print(f"{'ok ' if got == want else 'BAD'} {got} (want {want}): {phrase[:90]}")
    bad += got != want
for phrase in GONE[:9]:
    got = body.count(phrase)
    print(f"{'ok ' if got == 0 else 'BAD'} {got} (want 0): {phrase[:90]}")
    bad += got != 0
print("sheet rows numbered 1..15 in order:", [line[2:line.index(".")].strip() for line in sheet] == [str(n) for n in range(1, 16)])
print("AD-58 row ends IN_PROGRESS:", len(row58) == 1 and row58[0].endswith("| IN_PROGRESS |") and "| OPEN |" not in row58[0])
print("lessons numbered 128, 129 and 130:", [line[:4] for line in lessons.split("\n") if re.match(r"^\d+\. ", line)] == ["128.", "129.", "130."])
probe = next((line for line in archive.split("\n") if "(0,5 giờ)" in line), "")
for m in NUMBER.finditer(probe):
    if m.group(0).startswith("0,"):
        around = probe[max(0, m.start() - 24):m.end() + 12]
        print("probe", repr(m.group(0)), "shapes hit:", [s for s in SHAPES if re.search(s, around)], "around:", repr(around))
print("BAD phrases:", bad)
if "--where" in sys.argv:
    for phrase in MUST:
        places = []
        offset = 0
        while True:
            at = body.find(phrase, offset)
            if at < 0:
                break
            line_no = body.count("\n", 0, at) + 1
            places.append(f"L{line_no}: …{body[max(0, at - 38):at + len(phrase) + 26]}…".replace("\n", " "))
            offset = at + len(phrase)
        print(f"== {phrase[:50]}: {len(places)}")
        for place in places:
            print("   ", place)
