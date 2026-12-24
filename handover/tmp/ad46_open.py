"""Open AD-46 in the ledger: status, brief and the current-item row. Usage: ad46_open.py <repo> <AT>"""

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
rows[i] = (f"| Hạng mục đang làm | `AD-46` (IN_PROGRESS, mở lúc {AT}): quyết định thứ tự dữ kiện trong snapshot đã duyệt (theo thứ tự liệt kê hay theo mã hiệu revision), kèm phép thử; "
           "nếu đổi thứ tự thì đo lại trước khi ghi nhận |")
edit_cells(rows, "| AD-46 |", 4, c3="IN_PROGRESS")
brief = [
    "### AD-46 · Thứ tự dữ kiện trong snapshot đã duyệt: theo thứ tự liệt kê hay theo mã hiệu revision",
    "",
    "Ưu tiên bậc 5, milestone M2; quyết trước AD-35. Không phụ thuộc hạng mục khác. Rủi ro: đổi cách đánh số làm manifest đã lưu không qua được bước kiểm lại, hoặc ghép sai dữ kiện với nhãn F ở bước rà bằng chứng.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-46. Khóa lượt lấy với mã `AD-46`. |",
    "| 2. Background | Đo ở AD-25: cùng một nội dung brief, đầu vào của hai vai research và strategy có hai phiên bản trên năm lần chạy. Truy về: `resolved()` của `app/business_knowledge.py` sắp dữ kiện theo mã hiệu revision (UUID), "
    "không theo thứ tự người gọi liệt kê; `materialize()` của `app/c3_projection.py` đánh số F1, F2 theo thứ tự đó; `chain()` của `app/c3_evidence_review.py` và `provenance()` của `app/c3_projection.py` cũng ghép dữ kiện với nhãn F theo mã hiệu. |",
    "| 3. Business objective | Cùng một nội dung brief đã duyệt cho cùng cách đánh số dữ kiện và cùng đầu vào mô hình ở mọi lần chạy. Benchmark (AD-35) và so sánh model (AD-36) không bị nhiễu bởi một thứ tự không có nghĩa nghiệp vụ. "
    "Người đọc thấy F1 là dữ kiện đầu tiên họ liệt kê. |",
    "| 4. Canonical references | Master Instructions phần H và phần K (tính tái lập, giữ first return); `app/business_knowledge.py` (`resolved`, `preview`, `check_snapshot`); `app/c3_projection.py` (`materialize`, `build`, `recheck`, `provenance`); "
    "`app/c3_evidence_review.py` (`chain`); số đo AD-25 ở lưu trữ phần D và phần E. |",
    f"| 5. Current baseline commit | `main` tại `{git(REPO, 'rev-parse', 'HEAD').strip()}` (đầu lượt 20:26 ngày 11/12/2026). |",
    "| 6. Scope | Quyết định đề xuất: dữ kiện được đánh số theo thứ tự người gọi liệt kê trong `claims` (thứ tự brief), không theo mã hiệu. Sửa `resolved()` giữ nguyên thứ tự được truyền. Manifest mới ghi khóa `claim_order` bằng `listed`; "
    "manifest cũ không có khóa được kiểm lại bằng thứ tự mã hiệu như lúc tạo. `chain()` và `provenance()` ghép theo khóa đó. Bản xem trước kiến thức (`previews`) giữ cách sắp cũ để digest không đổi. Thêm phép thử vào bộ mặc định. |",
    "| 7. Non-scope | Không sửa tệp đóng băng (`app/c3_skill_library.py`, `app/registry_adapters.py`); không đổi dữ liệu đã lưu; không đổi rubric hay kết quả đã khóa; không chạy benchmark (AD-35); không đổi giao diện; không đổi cách chọn dữ kiện. |",
    "| 8. Functional requirements | (a) Manifest dựng với `claims` theo thứ tự bất kỳ thì F1 đến Fn theo đúng thứ tự liệt kê. (b) Hai manifest cùng nội dung, khác mã revision, cùng thứ tự liệt kê thì `projection.facts` và `roles` như nhau. "
    "(c) Manifest cũ không có `claim_order` vẫn qua `recheck` và được `chain()`, `provenance()` ghép đúng dữ kiện. (d) Digest của bản xem trước kiến thức không phụ thuộc thứ tự liệt kê, như trước. |",
    "| 9. Technical constraints | Ba tệp `app/` liên quan không nằm trong danh sách đóng băng ở mục 6; sau khi sửa chạy `auto_runtime_lock.py check`, `APPROVABLE` thì `append`. Ngân sách mô hình: tối đa 9 lượt gọi (ba lần chạy của hành trình ổn định, "
    "mỗi lần ba lượt); ước theo số đo AD-25 khoảng 6 900 token vào, 800 token ra, dưới một phút mô hình. Chỉ dùng trọng số đã ghim qua loopback. Giữ lại mọi lần trả về đầu. |",
    "| 10. Acceptance criteria | Phép thử mới đỏ với mã cũ, xanh với mã mới, trên SQLite và PostgreSQL lab. Sau khi sửa, hành trình ổn định chạy ba lần: mỗi vai chỉ còn một phiên bản đầu vào (trước: research 2 và strategy 2 trên năm lần). "
    "Manifest cũ vẫn qua kiểm lại. Bộ mặc định không dưới sàn. |",
    "| 11. Test requirements | ruff; phép thử nhắm tới trên SQLite và PostgreSQL lab; bộ mặc định; `tests/browser_strategy_stability.py` với `AMC_STRATEGY_STABILITY_RUNS=1-3`, tóm tắt bằng `scripts/strategy_stability.py`. |",
    "| 12. Security requirements | Không thêm quyền. Thứ tự không đổi kết quả kiểm quyền: `eligible()` duyệt từng dữ kiện độc lập. Không in ENVFILE; token không ghi vào sổ. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 9, 11, 12 của sổ; một dòng lưu trữ phần A; quyết định phần B; số đo phần D; phiếu sang phần E khi đóng. |",
    "| 14. Required evidence | `$W/logs/AD-46-*`; `$W/evidence/AD-46/` (`run-1.json` đến `run-3.json`, `summary-1-3.json`). |",
    "| 15. Stop, rollback, handoff | Dừng nếu phải sửa tệp đóng băng hoặc đổi migration. Hoàn nguyên bằng `git checkout`. Nếu phép đo lại vẫn cho nhiều hơn một phiên bản đầu vào thì để `IN_PROGRESS` và ghi nguyên nhân. Xong thì chuyển sang AD-35. |",
    "",
]
at = one(rows, "### Chưa có phiếu đang mở")
del rows[at:at + 3]
rows[at:at] = brief
save(REPO, LEDGER, eol.join(rows))
print("AD-46 opened")
