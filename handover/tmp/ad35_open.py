"""Open AD-35 in the ledger: status, current-item row and its brief next to the open AD-46 brief. Usage: ad35_open.py <repo> <AT>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import edit_cells, eol_of, git, insert_before, load, one, save  # noqa: E402

REPO, AT = Path(sys.argv[1]), Path(sys.argv[2])
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"

text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Hạng mục đang làm |")
rows[i] = (f"| Hạng mục đang làm | `AD-35` (IN_PROGRESS, mở lúc {AT}): benchmark WF-03 trên 10 brief (5 brief đóng băng, 5 brief holdout), mỗi brief ba lần; bước đầu là cổng còn nợ của `AD-46` "
           "(vẫn `IN_PROGRESS`): đo lại trên ba brief WF-03 của bộ holdout |")
edit_cells(rows, "| AD-35 |", 4, c3="IN_PROGRESS")
brief = [
    "### AD-35 · Benchmark WF-03 với model trình diễn trên 10 brief, sau cổng đo của AD-46",
    "",
    "Ưu tiên bậc 4, milestone M2. Phụ thuộc AD-34 (đã xong) và AD-46 (còn cổng đo trên bộ holdout). Rủi ro: đường chạy có mô hình dựng brief theo quy ước fixture nên brief holdout bị đổi nội dung; hoặc phép đo lỗi công cụ mà bị đọc thành lỗi của model.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-35. Khóa lượt lấy với mã `AD-35`. |",
    "| 2. Background | AD-34 lập bảng 21 tiêu chí: bốn tiêu chí đo bằng máy ngay (5, 19, 20, 21). AD-46 sửa cách đánh số dữ kiện và đo trên fixture Hà Nội (mỗi vai một phiên bản đầu vào) nhưng còn nợ đo trên bộ holdout. "
    "Đường chạy có mô hình hiện có (`tests/browser_strategy_stability.py`) dựng brief từ một case qua API nghiệp vụ (`tests/campaign_planner_fixtures.py`), nên brief của bộ holdout và bộ đóng băng chuyển sang dạng case đó được. "
    "Bộ đóng băng `tests/evaluation/c3/qualification-v2.json` có 5 brief WF-03 và 5 brief WF-13; tài liệu thiết kế ghi sai là 10 brief WF-03. |",
    "| 3. Business objective | Chủ dự án có số đo thật của model trình diễn trên 10 brief WF-03 (5 brief đóng băng, 5 brief holdout, đủ năm nhóm người): model làm được gì, lỗi điển hình là gì, tốn bao nhiêu; "
    "và biết chắc đầu vào tái lập được trên chính bộ holdout. |",
    "| 4. Canonical references | `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md` (mục 3, 4, 6); `tests/evaluation/c3/qualification-v2.json`; `tests/evaluation/c3/holdout-v1.json`; `scripts/strategy_stability.py`; "
    "`tests/browser_strategy_stability.py`; Master Instructions phần H và phần K. |",
    f"| 5. Current baseline commit | `main` tại `{git(REPO, 'rev-parse', 'HEAD').strip()}` (đầu lượt 20:56 ngày 11/12/2026). |",
    "| 6. Scope | (a) Cổng của AD-46: ba brief WF-03 của bộ holdout, mỗi brief ba lần; kiểm mỗi vai một phiên bản đầu vào và nhãn F theo thứ tự brief. (b) Benchmark: 10 brief WF-03, mỗi brief ba lần, giữ mọi lần trả về đầu; "
    "ghi tỉ lệ hoàn thành, lượt gọi lỗi, token, độ trễ, tỉ lệ bản đầu phải sửa, kết quả rà soát dẫn chứng, số trường trùng đề xuất tất định của Studio, chữ của mô hình lọt vào bản cho khách; trích dẫn lỗi điển hình. "
    "Công cụ: mở rộng fixture `prepare_inputs` để nhận dữ kiện, kênh, địa bàn, ngôn ngữ của case; bộ chuyển brief sang dạng case `tests/holdout_brief.py`; hành trình đo `tests/browser_strategy_benchmark.py`; "
    "hàm gộp `aggregate()` trong `scripts/strategy_stability.py`; báo cáo `docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md`; sửa một câu sai ở mục 4 của tài liệu thiết kế. |",
    "| 7. Non-scope | Không chạy WF-13; không chấm điểm các tiêu chí cần người; không có điểm tổng hợp; không đổi mã dưới `app/`; không sửa rubric, bộ đề, kết quả đã khóa; không đụng tệp đóng băng; không tạo brief mới. |",
    "| 8. Functional requirements | Mỗi lần chạy lưu `run-<mã brief>-<số>.json` (cùng hình dạng với hành trình ổn định) kể cả khi lỗi; mỗi brief một `summary-<mã>.json`; một `benchmark.json` gộp; nhãn F của manifest được lưu để đối chiếu với brief. "
    "Cổng AD-46 đạt khi ba brief holdout đều cho một phiên bản đầu vào ở cả ba vai và F1 là dữ kiện mô tả, F2 là dữ kiện giá. |",
    "| 9. Technical constraints | Ngân sách mô hình: tối đa 96 lượt gọi (30 lần chạy × 3 lượt = 90, cộng tối đa 6 lượt cho lần dựng lại khi phép đo lỗi công cụ; không chạy lại để lấy kết quả đẹp hơn). "
    "Chỉ dùng trọng số đã ghim qua loopback. Hành trình đo không vào bộ mặc định (tên `browser_*.py`, như AD-38); phép thử của bộ chuyển brief và của `aggregate()` vào bộ mặc định. |",
    "| 10. Acceptance criteria | Cổng AD-46 đạt; 10 brief đủ ba lần chạy đầu được lưu; `benchmark.json` có đủ các số; báo cáo có trích dẫn lỗi điển hình và so với baseline tất định; bộ mặc định không dưới sàn; không gọi vượt ngân sách. |",
    "| 11. Test requirements | ruff; phép thử mới trên SQLite và PostgreSQL lab; bộ mặc định (có đổi mã công cụ đo và fixture). |",
    "| 12. Security requirements | Toàn bộ brief là dữ liệu tổng hợp; không in ENVFILE; token không ghi vào sổ, tài liệu hay commit. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 9, 11, 12 của sổ; một dòng lưu trữ phần A; quyết định phần B; số đo phần D; đóng AD-46 (phiếu sang phần E) nếu cổng đạt; báo cáo benchmark. |",
    "| 14. Required evidence | `$W/evidence/AD-35/` (`run-*.json`, `summary-*.json`, `benchmark.json`); `$W/logs/AD-35-*`. |",
    "| 15. Stop, rollback, handoff | Dừng khi sắp vượt ngân sách hoặc phép đo lỗi; hoàn nguyên bằng `git checkout`. Nếu cổng không đạt thì AD-46 giữ `IN_PROGRESS` và ghi nguyên nhân. Xong thì chuyển sang AD-36. |",
    "",
]
insert_before(rows, "## 9. Milestone hiện tại và tiêu chí", brief)
for line in brief:
    assert not line.startswith("|") or line.endswith("|"), line[:90]
save(REPO, LEDGER, eol.join(rows))
print("AD-35 opened")
