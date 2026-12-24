import sys
from pathlib import Path
led = Path(sys.argv[1]).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
PH = "`$W/tmp/r117.py` cho lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có (mục mới của trang, sàn không đổi số, một fingerprint mới), `$W/tmp/r116.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới"
for n, r in enumerate(led):
    if r.startswith("| Việc kế |"):
        print("Việc kế row: line", n + 1, "chars", len(r), "| phrase count", r.count(PH), "| positions", [i for i in range(len(r)) if r.startswith(PH, i)])
        for i in [i for i in range(len(r)) if r.startswith(PH, i)]:
            print("   before:", r[max(0, i - 150):i].replace("\n", " ")[-150:])
            print("   after :", r[i + len(PH):i + len(PH) + 110])
    if r.startswith("**Checkpoint cho lượt kế"):
        print("checkpoint: r78 mentions", r.count("`$W/tmp/r78.py`"), "| positions", [i for i in range(len(r)) if r.startswith("`$W/tmp/r78.py`", i)])
print("sheet field 8 time phrases:", [s for s in led if s.startswith("| 8. ")][0].count("Bổ sung ở lượt"))
