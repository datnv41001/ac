import sys
from pathlib import Path
p = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
for line in p:
    if line.startswith("| Lượt trước |"):
        print("LƯỢT TRƯỚC:", line[:2300])
    if line.startswith("| Việc kế |"):
        i = line.index("`AD-59` (phần ngoài")
        print("\nVIỆC KẾ (câu mở AD-59):", line[i:i+330])
    if line.startswith("| Hạng mục đang làm |"):
        i = line.index("Phiếu bổ sung trước mã")
        print("\nHẠNG MỤC (phiếu):", line[i:i+330])
