"""The corrected sentences of the second dry-run preview, read back by key phrase."""
import sys
text = open(sys.argv[1], encoding="utf-8").read()
one = text.split("\nLESSONS")[0]
checks = {
    "closed by reason (cumulative)": "28 trên 39 thao tác nhận mã từ thân, 2 thao tác đóng bằng lý do",
    "matrix status": "28 thao tác có phép thử, 2 thao tác đóng bằng lý do, 1 không áp dụng",
    "brief 10": "dòng 3 có 28 thao tác có phép thử và 2 thao tác đóng bằng lý do",
    "no zero": "0 thao tác đóng bằng lý do",
    "brief 6 once": "4 trường có phép thử, 1 trường ghi lý do ở ma trận",
}
for name, phrase in checks.items():
    print(f"{name:32} occurrences: {one.count(phrase)}")
print("repeated clause in brief 6:", "1 trường ghi lý do — 4 trường mã có phép thử" in one)
