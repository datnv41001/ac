"""Run 79: phrases the closing preview must and must not contain (counted, not read by eye).
Usage: r79_check.py <preview file>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
MUST = {
    "schedule row: seventy-eight runs with progress": "trong đó bảy mươi tám lượt có tiến triển",
    "schedule row: seventy-nine runs with the lock": "Bảy mươi chín lượt định kỳ có khóa",
    "six runs paused (schedule row and checkpoint)": "ở đầu sáu lượt 74, 75, 76, 77, 78 và 79 liên tiếp",
    "sixth paused run in the row of the previous run": "lượt thứ sáu liên tiếp",
    "no item in progress": "IN_PROGRESS 0",
    "the previous run closed the item": "`AD-56` (đóng), không gọi mô hình.",
    "the schedule check of this run": "(lần kiểm gần nhất 13/12/2026 lúc 23:58)",
    "the gap to the release of run 78": "(lượt này mở lúc 23:58, 6 phút sau khi lượt 78 nhả khóa lúc 23:51:53)",
    "the next run opens AD-58": "lượt 80 lấy khóa bằng mã `AD-58`",
    "row 5 of the matrix has its test": "dòng 5 có phép thử từ lượt 79 ngày 14/12/2026",
    "the decision cell of the risk row": "| Chủ dự án quyết AD-52; phần dòng 5 đã có phép thử (AD-56 đóng) |",
    "the sandbox part of the receiver risk row": "Phần sandbox đóng ở mức L3 trong lab",
    "the floor of the default suite": "1145 phép thử thu thập, 716 đạt, 429 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt",
    "the newest fingerprint": "fingerprint mới nhất `d7e34236fe71`",
    "the first fingerprint of this run": "`0c931a4d9456` ở lượt 00:15 cùng ngày",
    "the count of fingerprints": "197 fingerprint trong tệp khóa",
    "the closing line of the sheet": "Đóng ở lượt định kỳ ",
    "the result of the sheet": "**Kết quả.** Đóng ở mức L3 trong lab sau bốn lượt có kết quả",
    "the challenge of the sheet": "**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên viết mã, phép thử, hành trình và tài liệu",
}
MUST_NOT = {
    "the old count of runs with progress": "trong đó bảy mươi bảy lượt có tiến triển",
    "five runs paused": "năm lượt 74, 75, 76, 77 và 78 liên tiếp",
    "the fifth paused run": "lượt thứ năm liên tiếp",
    "the old item state": "| IN_PROGRESS |",
    "the item still in progress": "AD-56` đang làm (IN_PROGRESS)",
    "row 5 still waiting": "dòng 5 chờ bộ nhận webhook.",
    "the old decider cell": "| Vòng tự động (AD-56); chủ dự án quyết AD-52 |",
    "a leftover placeholder": "placeholder",
    "braces of a format string": "{provider}",
}
EXPECT = {"six runs paused (schedule row and checkpoint)": 2, "row 5 of the matrix has its test": 2, "the closing line of the sheet": 1, "the next run opens AD-58": 2}
bad = 0
for label, phrase in MUST.items():
    found = text.count(phrase)
    want = EXPECT.get(label, 1)
    print(f"{'ok ' if found == want else 'BAD'} {found} (want {want}) | {label}")
    bad += found != want
for label, phrase in MUST_NOT.items():
    found = text.count(phrase)
    print(f"{'ok ' if found == 0 else 'BAD'} {found} (want 0) | {label}")
    bad += found != 0
print("CHECK", "clean" if not bad else f"{bad} problem(s)")
