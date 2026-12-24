"""Wording fixes on the documents written by m1_docs.py for the 14:39 run. EOL is preserved; every replacement must match exactly once.

Usage: m1_patch.py <repo>
"""

import sys
from pathlib import Path

REPO = Path(sys.argv[1])
EDITS = {
    "docs/AMC-AUTO-DEV-LEDGER.md": [
        ("tồn tại trên `main` từ commit `5956cab4` (13:44) tới commit `00813faf`", "tồn tại trên `main` từ commit `5956cab4` (14:04) tới commit `00813faf` (15:47)"),
        ("| AD-44 | 5 · Ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27, vì cổng lược đồ của revision đó chỉ nhận 25 hoặc 26: ",
         "| AD-44 | 5 · Ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27 (tiến trình của mã cũ báo `Apply the PostgreSQL schema migrations before "
         "starting the API`; với revision `0498949e` thì cổng lược đồ chỉ nhận 25 hoặc 26): "),
        ("| Ba phép thử chạy mã của một revision lịch sử không khởi động được trên lược đồ 27, vì cổng lược đồ của revision đó chỉ nhận 25 hoặc 26 | ",
         "| Ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27 (tiến trình của mã cũ báo `Apply the PostgreSQL schema migrations before starting the "
         "API`; với revision `0498949e` thì cổng lược đồ chỉ nhận 25 hoặc 26) | "),
    ],
    "docs/AMC-AUTO-DEV-ARCHIVE.md": [
        ("3 do phép thử chạy mã của revision lịch sử từ chối lược đồ 27. Sửa trong lượt",
         "3 do phép thử chạy mã của revision lịch sử, ở đó tiến trình của mã cũ báo `Apply the PostgreSQL schema migrations before starting the API` khi gặp lược đồ 27. Sửa trong lượt"),
        ("3 lỗi do phép thử chạy mã của một revision lịch sử, revision đó chỉ nhận lược đồ 25 hoặc 26 nên không khởi động được trên lược đồ 27.",
         "3 lỗi do phép thử chạy mã của revision lịch sử: tiến trình của mã cũ báo `Apply the PostgreSQL schema migrations before starting the API`; với revision `0498949e` thì cổng lược đồ chỉ nhận 25 hoặc 26."),
        ("| 13. Documentation requirements | Lưu trữ phần A (báo cáo và dòng lượt), phần B (quyết định chọn việc kế), phần D (số đo bộ PostgreSQL); mục 0, 7, 9, 11, 12 của sổ; một dòng «M1 đã chốt ở L3» ở Roadmap và Handoff nếu chỗ phù hợp. |",
         "| 13. Documentation requirements | Lưu trữ phần A (báo cáo và dòng lượt), phần B (quyết định chọn việc kế), phần D (số đo bộ PostgreSQL và fingerprint); mục 0, 7, 8, 9, 11, 12 của sổ. Chưa làm vì M1 chưa chốt: báo cáo tám câu và dòng «M1 đã chốt» ở Roadmap, Handoff. |"),
        ("Đóng ở lượt định kỳ 14:39 ngày 11/12/2026. Mức đạt của phần đã làm: L3 trong phòng lab; không phải nghiệm thu nghiệp vụ. Hạng mục của lượt: M1 (chưa chốt) và AD-43 (DONE). Commit `00813faf`.",
         "Lượt đóng ở 14:39 ngày 11/12/2026. Mức đạt của phần đã làm: L3 trong phòng lab; không phải nghiệm thu nghiệp vụ. Kết quả hạng mục: M1 chưa chốt; AD-43 DONE. Commit `00813faf`."),
    ],
}
for name, pairs in EDITS.items():
    path = REPO / name
    with open(path, newline="") as handle:
        text = handle.read()
    for old, new in pairs:
        assert text.count(old) == 1, (name, old[:60], text.count(old))
        text = text.replace(old, new)
    with open(path, "w", newline="") as handle:
        handle.write(text)
    print("patched", name, len(pairs))
