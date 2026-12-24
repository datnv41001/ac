"""Record the start of the sixteenth run in the ledger: AD-35 measures the five frozen briefs with the server's prompt cache off.

Usage: ad35c_open.py <repo> <AT> [--dry]
The budget (at most 48 calls) is already in field 9 of the brief; this adds what the run plans to spend and what the journey will do.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import eol_of, git, load, one, replace_row, save  # noqa: E402

REPO, AT = Path(sys.argv[1]), sys.argv[2]
DRY = "--dry" in sys.argv[3:]
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"

assert not git(REPO, "status", "--short").strip()
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Hạng mục đang làm |")
old = ("`AD-35` (IN_PROGRESS, mở lúc 20:56; lượt 22:15 đo cổng ở trạng thái tắt bộ nhớ đệm prompt):", "Việc còn lại của AD-35 không phụ thuộc chủ dự án: đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm (tối đa 48 lượt gọi, đã ghi ở trường 9 của phiếu).")
assert all(part in rows[i] for part in old), rows[i][:200]
rows[i] = rows[i].replace(old[0], "`AD-35` (IN_PROGRESS, mở lúc 20:56; lượt 23:01 đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm prompt):").replace(
    old[1], f"Việc của lượt {AT}: đo năm brief đóng băng ở trạng thái đó, mỗi brief ba lần (ngân sách tối đa 48 lượt gọi, đã ghi ở trường 9 của phiếu).")
start = one(rows, "### AD-35 · Benchmark WF-03 với model trình diễn")
end = one(rows, "## 9. Milestone hiện tại và tiêu chí")
touched = set()
for index in range(start, end):
    line = rows[index]
    if line.startswith("| 6. Scope |"):
        assert line.endswith("Bước kế: đo năm brief đóng băng ở trạng thái đó. |"), line[-80:]
        rows[index] = line[:-len(" |")] + (f" Lượt {AT}: chạy năm brief đóng băng ở trạng thái đó vào cùng thư mục `$W/evidence/AD-35/cold/`, không đặt `AMC_BENCHMARK_GATE` "
                                          "để `gate.json` của ba brief holdout còn nguyên; hành trình tự kiểm mỗi lượt có `cached_tokens` bằng 0. |")
        touched.add(6)
    elif line.startswith("| 9. Technical constraints |"):
        assert line.endswith("Đã dùng của hạn mức này: 0. |"), line[-80:]
        rows[index] = line[:-len(" |")] + (f" Lượt {AT} dự kiến dùng 45 lượt gọi của hạn mức này: năm brief × ba lần × ba lượt, tất cả ở trạng thái tắt bộ nhớ đệm prompt. |")
        touched.add(9)
assert touched == {6, 9}, touched
for line in rows:
    assert not line.startswith("|") or line.endswith("|"), line[:90]
preview = [line for line in rows if line not in set(text.split(eol))]
if not DRY:
    save(REPO, LEDGER, eol.join(rows))
print("dry run complete" if DRY else "written", "| changed lines:", len(preview))
for line in preview:
    print(line[:60], "…", line[-330:])
