"""Record in the AD-35 brief what the run of 22:15 will do, before any model call. Usage: ad35b_open.py <repo> <AT>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import eol_of, load, one, replace_row, save  # noqa: E402

REPO, AT = Path(sys.argv[1]), sys.argv[2]
DRY = "--dry" in sys.argv[3:]
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"

text = load(REPO, LEDGER)
rows = text.split(eol_of(text))
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-35` (IN_PROGRESS, mở lúc 20:56; lượt {AT} tiếp tục): benchmark WF-03 trên 10 brief, mỗi brief ba lần. Đã đo 8 brief ở trạng thái mặc định của máy chủ. "
    "Việc của lượt này: đo lại cổng trên ba brief holdout ở trạng thái tắt bộ nhớ đệm prompt (tối đa 30 lượt gọi, đã ghi ở trường 9 của phiếu), hành trình đo ghi trạng thái máy chủ của mỗi lượt. "
    "Chờ chủ dự án: AD-49 (hai brief bị từ chối ở bước nhập) và AD-50 |")
start, end = one(rows, "### AD-35 · Benchmark WF-03 với model trình diễn"), one(rows, "## 9. Milestone hiện tại và tiêu chí")
touched = []
for index in range(start, end):
    line = rows[index]
    if line.startswith("| 6. Scope |"):
        rows[index] = line.rstrip(" |") + (" Lượt 22:15: hành trình đo nhận biến thể gửi yêu cầu do chính hành trình thực hiện cho nhà cung cấp địa phương (cùng thân yêu cầu, thêm `seed: 42` như cổng nối; "
                                            "thêm `cache_prompt: false` khi chọn trạng thái tắt bộ nhớ đệm) và ghi trạng thái máy chủ của mỗi lượt; chạy ba brief của cổng ở trạng thái đó vào `$W/evidence/AD-35/cold/`. |")
        touched.append(6)
    elif line.startswith("| 8. Functional requirements |"):
        rows[index] = line.rstrip(" |") + " Ở biến thể mới, mỗi lượt gọi lưu thêm `server`: số token máy chủ phải tính lại (`prompt_n`), số token dùng lại (`cached_tokens`), thời gian tính prompt và thời gian sinh. |"
        touched.append(8)
    elif line.startswith("| 9. Technical constraints |"):
        rows[index] = line.rstrip(" |") + " Lượt 22:15 dự kiến dùng 27 lượt gọi của hạn mức này: ba brief × ba lần × ba lượt, tất cả ở trạng thái tắt bộ nhớ đệm. |"
        touched.append(9)
    elif line.startswith("| 11. Test requirements |"):
        rows[index] = line.rstrip(" |") + " Phép thử thuần cho `server_state` và `gateway_payload` của `scripts/model_replay.py` thuộc bộ mặc định. |"
        touched.append(11)
    elif line.startswith("| 14. Required evidence |"):
        rows[index] = line.rstrip(" |") + " `$W/evidence/AD-35/cold/` (`run-*.json`, `summary-*.json`, `benchmark.json`, `gate.json` của trạng thái tắt bộ nhớ đệm); `$W/logs/AD-35b-*` (không kể tệp chứa token của lượt). |"
        touched.append(14)
assert touched == [6, 8, 9, 11, 14], touched
for line in rows:
    assert not line.startswith("|") or line.endswith("|"), line[:90]
if not DRY:
    save(REPO, LEDGER, eol_of(text).join(rows))
print("dry run complete" if DRY else "AD-35 brief updated", "| fields", touched)
