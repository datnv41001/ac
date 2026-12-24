"""Open AD-34 in the ledger: status, brief and the current-item row. Usage: ad34_open.py <repo> <AT>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import edit_cells, eol_of, git, insert_before, load, one, save  # noqa: E402

REPO, AT = Path(sys.argv[1]), sys.argv[2]
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"

text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Hạng mục đang làm |")
rows[i] = (f"| Hạng mục đang làm | `AD-34` (IN_PROGRESS, mở lúc {AT}): kiểm kê tài sản đánh giá AI có sẵn trong repo rồi lập bảng 21 tiêu chí của AMC AI Capability Benchmark ↔ dụng cụ có sẵn ↔ phần phải xây. "
           "Hạng mục nghiên cứu, dành trọn lượt; không gọi mô hình |")
edit_cells(rows, "| AD-34 |", 4, c3="IN_PROGRESS")
brief = [
    "### AD-34 · Kiểm kê tài sản đánh giá AI có sẵn và thiết kế AMC AI Capability Benchmark theo 21 tiêu chí",
    "",
    "Ưu tiên bậc 4, milestone M2. Không phụ thuộc hạng mục khác (dùng số đo của AD-25). Rủi ro: kiểm kê chỉ ghép tên tệp mà không đọc nội dung, hoặc dựng lại công cụ đã có.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-34. Khóa lượt lấy với mã `AD-34`. |",
    "| 2. Background | Phần H của Master Instructions nêu 21 tiêu chí và yêu cầu «kiểm kê dụng cụ đo đã có trong repository trước khi tạo mới». Repo có `docs/evaluation` (53 mục ở gốc), `tests/evaluation` (11 mục ở gốc), "
    "sổ năng lực `docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`; sổ ghi bộ holdout 50 brief và rubric pilot là đã có. AD-25 vừa thêm một dụng cụ đo độ ổn định cho WF-03. Chưa có bảng nào đối chiếu tiêu chí với dụng cụ. |",
    "| 3. Business objective | Chủ dự án thấy ngay, cho từng tiêu chí trong 21 tiêu chí: hôm nay đo được gì bằng công cụ đã có, thiếu gì, phải xây gì; để lượt benchmark (AD-35) và gói chọn model (AD-36) không dựng trùng và không bỏ sót. |",
    "| 4. Canonical references | Master Instructions phần H và phần K; `docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`; `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`; `docs/evaluation/C3-QUALITY-RESULTS.md`; `tests/evaluation/`; mục 9 của sổ. |",
    f"| 5. Current baseline commit | `main` tại `{git(REPO, 'rev-parse', 'HEAD').strip()}` (đầu lượt 19:58 ngày 11/12/2026). |",
    "| 6. Scope | Đọc và đếm tài sản đánh giá (văn bản, bộ dữ liệu, công cụ, job CI). Viết `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`: bảng 21 dòng (tiêu chí; dụng cụ và dữ liệu đã có, kèm đường dẫn; đo được gì hôm nay; "
    "phần phải xây; cách tính điểm đề xuất) và đề xuất cho AD-35 (tiêu chí đo bằng máy được ngay, bộ dữ liệu dùng lại, ngân sách mô hình). Nguồn ghi vào lưu trữ phần C, quyết định vào phần B. |",
    "| 7. Non-scope | Không chạy benchmark (AD-35); không gọi mô hình; không viết công cụ chấm điểm mới vào repo; không sửa kết quả đã khóa; không đổi nội dung rubric đã có (chỉ đề xuất); không đụng gói XD-02 (AD-36). |",
    "| 8. Functional requirements | Mỗi tiêu chí trong 21 tiêu chí ở phần H xuất hiện đúng một lần, nguyên văn; mỗi đường dẫn dẫn đến tệp thật (một script kiểm lại); mỗi dòng phân biệt «có», «có một phần», «chưa có»; "
    "số đếm lấy từ tệp, ghi nơi đếm. |",
    "| 9. Technical constraints | Chỉ tài liệu trong repo; script kiểm tra đặt ngoài repo (`$W/tmp`). Không gọi mô hình. Không đổi mã nên không cần chạy lại bộ mặc định. |",
    "| 10. Acceptance criteria | Bảng 21 dòng có đủ ba cột (dụng cụ có sẵn, phần phải xây, cách đo) nằm trong repo; script kiểm tra xác nhận 21 tên tiêu chí khớp phần H và mọi đường dẫn dẫn tới tệp tồn tại; "
    "có quyết định viết rõ AD-35 sẽ đo những tiêu chí nào trước và vì sao. |",
    "| 11. Test requirements | Script kiểm tên tiêu chí và đường dẫn; kiểm hình dạng bảng và cuối dòng của tài liệu; `git diff --stat` chỉ có tài liệu. |",
    "| 12. Security requirements | Tài liệu đánh giá trong repo là dữ liệu tổng hợp; không ghi bí mật; không in ENVFILE. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 9, 12 của sổ; một dòng lưu trữ phần A; quyết định phần B; nguồn phần C; phiếu sang phần E khi đóng. |",
    "| 14. Required evidence | `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`; `$W/evidence/AD-34/inventory.txt` (danh mục và số đếm); `$W/logs/AD-34-*`. |",
    "| 15. Stop, rollback, handoff | Dừng khi cần chạy mô hình hay công cụ mới để kiểm kê. Hoàn nguyên bằng `git checkout`. Bàn giao cho AD-35 và AD-46. |",
    "",
]
at = one(rows, "### Chưa có phiếu đang mở")
del rows[at:at + 3]
rows[at:at] = brief
save(REPO, LEDGER, eol.join(rows))
print("AD-34 opened")
