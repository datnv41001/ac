"""Insert the brief of the milestone-closing run (M1) into ledger section 8, before the heading "Chưa có phiếu đang mở".

Usage: m1_brief.py <repo> <HEAD short>
"""

import subprocess
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
HEAD = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
assert HEAD == sys.argv[2], (HEAD, sys.argv[2])
path = REPO / "docs" / "AMC-AUTO-DEV-LEDGER.md"
with open(path, newline="") as handle:
    text = handle.read()
eol = "\r\n" if "\r\n" in text else "\n"
anchor = "### Chưa có phiếu đang mở"
assert text.count(anchor) == 1 and "### M1 · " not in text
brief = f"""### M1 · Chốt milestone M1: báo cáo tám câu hỏi, đối chiếu điều lệ, bộ PostgreSQL đầy đủ với lược đồ 27

Ưu tiên bậc 4, đóng milestone theo mục 9. Rủi ro: trả lời câu hỏi bằng nhận định thay vì bằng chứng; đọc «chưa đo» thành «đã đạt»; bộ PostgreSQL đầy đủ chạy trên cơ sở dữ liệu lab và làm hỏng các dòng bằng chứng của lần chạy 13:44.

| Trường | Nội dung |
|---|---|
| 1. Task ID | M1 (đóng milestone; không phải hạng mục AD). Khóa lượt lấy với mã `M1`. |
| 2. Background | AD-01, AD-02, AD-03 đã xong ở L3. Mục 9 đòi khi đóng milestone: báo cáo tám câu hỏi ở lưu trữ phần A, đối chiếu điều lệ, ghi việc còn thiếu thành hạng mục mới. Còn nợ từ AD-02: bộ PostgreSQL đầy đủ và `tests/check_*` chưa chạy lại với lược đồ 27. |
| 3. Business objective | Chủ dự án đọc được một báo cáo chỉ bằng bằng chứng: sản phẩm đang tạo giá trị gì cho ai, còn thiếu gì, chi phí bao nhiêu; backlog phản ánh đúng khoảng trống so với điều lệ. |
| 4. Canonical references | Mục 9 (hai đoạn «Khi đóng một milestone» và «Báo cáo khi đóng một milestone»); `docs/AMC-MASTER-INSTRUCTIONS.md` phần F, G, H, K; `docs/AMC-WORK-BREAKDOWN.md`; `docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`; `docs/SECURITY_AND_GA_BLOCKERS.md`; `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`; lưu trữ phần A, D, E. |
| 5. Current baseline commit | `main` tại `{HEAD}` (mã bằng commit của sàn test ở mục 0). |
| 6. Scope | (1) báo cáo tám câu hỏi vào lưu trữ phần A, mỗi câu có dẫn bằng chứng hoặc ghi «chưa đo»; (2) đối chiếu 49 module, 37 vai trò, 24 workflow, 18 nhóm nghiệp vụ, 10 hành trình, tiêu chí năng lực AI với bảng mục 7, ghi hạng mục mới cho chỗ chưa có ai làm; (3) chạy bộ mặc định có nhánh PostgreSQL (`AMC_TEST_PG=1`) trên lược đồ 27, đọc lại chuỗi truy nguồn trước và sau để biết bộ test có làm hỏng dòng bằng chứng không; (4) cập nhật mục 0, 7, 9, 11, 12. |
| 7. Non-scope | Không đổi mã dưới `app/` hay `migrations/`; không gọi mô hình; không mở AD-25 trong lượt này; không chạy `tests/check_*` (cần cơ sở dữ liệu tạm và `docker exec`, phải đọc kỹ phạm vi trước, ghi thành hạng mục riêng); không sửa tiêu chí nghiệm thu. |
| 8. Functional requirements | Mỗi câu trả lời nêu nguồn (tệp, log, commit) hoặc ghi «chưa đo». Hạng mục mới có mã, người nhận, tín hiệu xong, lý do. Kết quả bộ PostgreSQL ghi số đạt, lỗi, bỏ qua, thời gian và commit đo. |
| 9. Technical constraints | Chỉ đọc tài liệu và lab; bộ test chạy trên cây `{HEAD}` với môi trường lab; token của khóa không ghi vào sổ. Ngân sách mô hình: 0 lần gọi trực tiếp. Không tệp `tests/test_*.py` nào nêu địa chỉ mô hình (đã tra), nhưng tám tệp có nhắc `workforce_gateway` nên chưa loại được gọi gián tiếp qua loopback; trần cho trường hợp đó là 30 lần, đo bằng số khối `prompt eval time` trong nhật ký container mô hình trước và sau; vượt trần thì ghi lại là vượt ngân sách. |
| 10. Acceptance criteria | Như hai đoạn ở mục 9: báo cáo tám câu ở lưu trữ phần A; việc còn thiếu so với điều lệ có hạng mục ở mục 7. Tín hiệu: không câu nào trả lời mà không có dẫn hoặc «chưa đo». |
| 11. Test requirements | Không đổi mã nên không bắt buộc bộ mặc định; chạy bộ có nhánh PostgreSQL để trả lời câu 6 (điều chưa được chứng minh) bằng số đo. Đọc lại chuỗi truy nguồn trước và sau. |
| 12. Security requirements | Không in ENVFILE, DSN, token; chứng cứ trong repo chỉ có id, digest, số đo. Bộ test chỉ chạy trên cơ sở dữ liệu lab của container `amc-auto-pg`. |
| 13. Documentation requirements | Lưu trữ phần A (báo cáo và dòng lượt), phần B (quyết định chọn việc kế), phần D (số đo bộ PostgreSQL); mục 0, 7, 9, 11, 12 của sổ; một dòng «M1 đã chốt ở L3» ở Roadmap và Handoff nếu chỗ phù hợp. |
| 14. Required evidence | `$W/logs/M1-pg-full.log` và `M1-pg-full.xml`; `$W/evidence/M1/chain-before-pg.json` và `chain-after-pg.json`; `close-receipt.txt`. |
| 15. Stop, rollback, handoff | Dừng khi bộ PostgreSQL lộ lỗi bảo mật nghiêm trọng hoặc mất dữ liệu, hoặc khi lab không còn dùng được. Không có mã để hoàn nguyên; sổ hoàn nguyên bằng `git checkout`. Bàn giao cho AD-25. |

"""
text = text.replace(anchor, brief.replace("\n", eol) + anchor)
with open(path, "w", newline="") as handle:
    handle.write(text)
print("brief inserted before the empty-brief heading; HEAD", HEAD)
