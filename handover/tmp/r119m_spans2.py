"""Run 119: print the spans of the REAL preview that this run changed or that carry values the rehearsal could only placehold
(read before the real write). Usage: r119m_spans2.py <preview>"""
import sys
from pathlib import Path

p = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
for line in p:
    if line.startswith("| Hạng mục đang làm |"):
        i = line.index("phần hai có mã ở")
        print("HẠNG MỤC:", line[i:i+640])
    elif line.startswith("| Việc kế |"):
        i = line.index("`AD-59` (phần ngoài")
        print("\nVIỆC KẾ (mở):", line[i:i+300])
        i = line.index("Việc kế: lượt 120")
        print("\nVIỆC KẾ (kế hoạch):", line[i:i+620])
    elif line.startswith("| Lượt trước |"):
        print("\nLƯỢT TRƯỚC:", line[:1500])
        i = line.index("Sổ đọc trọn bởi")
        print("\nLƯỢT TRƯỚC (tác tử):", line[i:i+700])
    elif line.startswith("| Lịch |"):
        print("\nLỊCH:", line[:420])
    elif line.startswith("| Sàn test |"):
        print("\nSÀN TEST:", line[:900])
    elif line.startswith("| Fingerprint runtime |"):
        print("\nFINGERPRINT:", line[:560])
    elif line.startswith("**Checkpoint cho lượt kế"):
        print("\nCHECKPOINT (đầu):", line[:900])
        i = line.index("Lượt 119 bổ sung")
        print("\nCHECKPOINT (chạy 119):", line[i:i+330])
        i = line.index("Bắt đầu bằng:")
        print("\nCHECKPOINT (bắt đầu):", line[i:i+720])
    elif line.startswith("| Kiểm thử |"):
        print("\nKIỂM THỬ:", line[:260])
    elif line.startswith("| Kế tiếp |"):
        print("\nKẾ TIẾP (cuối):", line[-420:])
    elif line.startswith("| AD-59 |"):
        i = line.index("phần hai có mã ở")
        print("\nMỤC 7:", line[i:i+420])
    elif line.startswith("| 5. Current baseline commit |"):
        i = line.index("Cập nhật ở lượt 119")
        print("\nTRƯỜNG 5:", line[i:i+520])
    elif line.startswith("| 10. Acceptance criteria |"):
        i = line.index("Tiến độ lượt 119")
        print("\nTRƯỜNG 10:", line[i:i+520])
    elif line.startswith("| 11. Test requirements |"):
        i = line.index("Bổ sung ở lượt 119")
        print("\nTRƯỜNG 11:", line[i:i+520])
    elif line.startswith("| 14. Required evidence |"):
        i = line.index("Thêm lượt 119")
        print("\nTRƯỜNG 14:", line[i:i+300])
    elif line.startswith("| 15. Stop, rollback, handoff |"):
        i = line.index("Lượt 119 bổ sung")
        print("\nTRƯỜNG 15:", line[i:i+640])
    elif line.startswith("| 2026-12-16, ") and "| AD-59 |" in line:
        print("\nNHẬT KÝ:", line[:1900])
    elif line.startswith("| 16/12/2026 | Thiết kế của phần hai"):
        print("\nQUYẾT ĐỊNH:", line[:1700])
    elif line.startswith(f"| 220 |"):
        print("\nBẢNG FINGERPRINT:", line[:520])
    elif line.startswith("| Bộ mặc định trên SQLite, cây sạch") or line.startswith("| Mục tiêu AD-59 phần hai"):
        print("\nSỐ ĐO:", line[:800])
    elif line.startswith("167. "):
        print("\nBAI HOC:", line[:600])
