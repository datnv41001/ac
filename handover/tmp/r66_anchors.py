"""Run 66, read-only: the anchors the closing script will edit, printed from the real files (never typed from a summary), the
keys of the three fact files and the lengths of the five long fields of the open sheet.
Usage: r66_anchors.py <repo> <W> <out>"""
import json
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")


def row(prefix):
    hits = [line for line in rows if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


out.write_text("\n".join([
    "LAB: " + row("| Lab |"),
    "FP: " + row("| Fingerprint runtime |"),
    "PG: " + row("| Bộ đầy đủ có PostgreSQL |")[-700:],
    "FLOOR: " + row("| Sàn test |"),
    "VIEC-KE-MODELS: " + re.search(r"\(mẫu: `\$W/tmp/r64\.py.*?lần rà 32\)", row("| Việc kế |")).group(0),
    "VIEC-KE-REVIEW8 count: " + str(row("| Việc kế |").count("Review quản trị lần thứ 8 mở ở lượt 66, lần rà 32 kế tiếp ở đầu lượt 97.")),
    "VIEC-KE-OPEN count: " + str(row("| Việc kế |").count("`AD-07` (AGY-03 Commercial, sandbox; mở ở lượt 66 sau review 8 lần thứ 8, lập phiếu trước khi làm),")),
    "VIEC-KE tail: " + row("| Việc kế |")[-420:],
    "LICH: " + row("| Lịch |"),
    "MILESTONE-PARA: " + row("**M3 chốt lúc 01:00 ngày")[-330:],
    "KIEM-THU count: " + str(row("| Kiểm thử |").count("Mặc định 1105 phép thử trên SQLite: 698 đạt, 407 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 08:27 ngày 13/12/2026, cây `33915f9`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05 và AD-06, nay ở lưu trữ phần E).")),
    "GIAI-DOAN count: " + str(row("| Giai đoạn |").count("hiện tại ba module còn lại trong sandbox (AD-07 đến AD-09);")),
    "KE-TIEP 8 count: " + str(row("| Kế tiếp |").count("lần thứ 8 mở ở lượt 66.")),
    "KE-TIEP tail count: " + str(row("| Kế tiếp |").rstrip().endswith("và đóng AD-06 ở mức L3 trong lab |")),
    "RISK head: " + row("| SAA-09 ở sandbox (AD-06):")[:200],
    "RISK next: " + (rows[rows.index(row("| SAA-09 ở sandbox (AD-06):")) + 1])[:120],
    "ITEMS: " + row("| Hạng mục của vòng tự động |"),
] + ["", "--- COUNTERS"] + [row(p) for p in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |",
                                                "| Lượt BUSY hoặc BLOCKED: không có khóa |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |")]
  + ["", "--- CHECKPOINT"] + [row("**Checkpoint cho lượt kế (ghi lúc")]
  + ["", "--- SHEET"] + [line for line in rows if re.match(r"^\| (1|5|6|10|11|14|15)\. ", line)]
  + ["", "--- FACT KEYS"]
  + [name + ": " + json.dumps({k: (v if not isinstance(v, (list, dict)) or len(json.dumps(v)) < 400 else f"<{type(v).__name__} len {len(v)}>") for k, v in json.loads((W / "evidence" / "AD-07" / name).read_text(encoding="utf-8")).items()}, ensure_ascii=False)
     for name in ("review8-8-facts.json", "review8-8-facts2.json", "lab-facts.json")]) + "\n", encoding="utf-8")
print("written", out, len(rows), "ledger rows")
