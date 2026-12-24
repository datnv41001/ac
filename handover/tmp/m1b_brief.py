"""Insert the brief of the eighth scheduled run (M1, second attempt, with AD-44) into ledger section 8.

Usage: m1b_brief.py <repo> <HEAD short>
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
assert text.count(anchor) == 1 and "### M1 · Chốt milestone M1 (lần hai)" not in text
brief = f"""### M1 · Chốt milestone M1 (lần hai): chạy lại bộ PostgreSQL đầy đủ, AD-44, báo cáo tám câu

Ưu tiên bậc 4, đóng milestone theo mục 9. Rủi ro: nới phép thử chạy mã lịch sử mà không nêu rõ; chạy bộ PostgreSQL đầy đủ trên một cây khác cây cuối; báo cáo tám câu nêu quá mức bằng chứng.

| Trường | Nội dung |
|---|---|
| 1. Task ID | M1 (lần hai) và AD-44. Khóa lượt lấy với mã `M1`. |
| 2. Background | Lượt 14:39 sửa hồi quy của AD-02 (AD-43) nhưng chưa chạy lại toàn bộ bộ PostgreSQL; ba phép thử chạy mã của revision lịch sử còn đỏ (AD-44); báo cáo tám câu của M1 chưa viết. |
| 3. Business objective | Chủ dự án đọc được một báo cáo chỉ bằng bằng chứng: sản phẩm đang tạo giá trị gì cho ai, còn thiếu gì, chi phí bao nhiêu; backlog phản ánh đúng khoảng trống so với điều lệ; bộ PostgreSQL đầy đủ có số đo trên cây cuối. |
| 4. Canonical references | Mục 9 (hai đoạn «Khi đóng một milestone» và «Báo cáo khi đóng một milestone»); `docs/AMC-MASTER-INSTRUCTIONS.md` phần B, F, G, H, K, M; `tests/check_c3_cutover.py` (`unpack`), `tests/intake_previous_api.py`, `tests/test_business_authority_paths.py`, `tests/test_production_studios.py`; `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`; lưu trữ phần A, D, E. |
| 5. Current baseline commit | `main` tại `{HEAD}` (mã bằng commit `00813faf`). |
| 6. Scope | (1) AD-44: thêm một helper chỉ nới cổng lược đồ trong bản sao giải nén của một revision lịch sử, gọi ở hai chỗ, để ba phép thử chạy được trên lược đồ 27, kèm ghi chú nêu rõ điều đó; (2) chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây cuối; (3) báo cáo tám câu ở lưu trữ phần A, mỗi câu có dẫn bằng chứng hoặc ghi «chưa đo»; (4) ghi hệ quả triển khai của lược đồ 27 thành hạng mục; (5) cập nhật mục 0, 7, 8, 9, 11, 12. |
| 7. Non-scope | Không đổi `app/`, không đổi cổng lược đồ của mã hiện tại; không gọi mô hình trực tiếp; không mở AD-25 trong lượt này; không sửa `tests/check_*.py`; không sửa tiêu chí nghiệm thu. |
| 8. Functional requirements | Ba phép thử đạt trên PostgreSQL; helper không đổi gì khác trong bản sao giải nén; bộ đầy đủ hoặc không lỗi, hoặc mọi lỗi còn lại đều có hạng mục kèm nguyên nhân; mỗi câu trả lời có dẫn hoặc «chưa đo». |
| 9. Technical constraints | Chỉ sửa dưới `tests/`, không thuộc fingerprint. Token của khóa không ghi vào sổ. Ngân sách mô hình: 0 lần gọi trực tiếp; trần 30 lần cho gọi gián tiếp của bộ test (lượt trước đo được 0), đo bằng số khối `prompt eval time` trong nhật ký container mô hình. |
| 10. Acceptance criteria | Như hai đoạn ở mục 9: báo cáo tám câu ở lưu trữ phần A; việc còn thiếu so với điều lệ có hạng mục ở mục 7. AD-44: mỗi phép thử đạt trên PostgreSQL và nêu rõ cách xử lý cổng lược đồ của mã lịch sử. |
| 11. Test requirements | Ba phép thử chạy trên PostgreSQL trước khi sửa (đỏ) và sau khi sửa (xanh); `ruff`; bộ mặc định (SQLite) trên cây cuối; bộ có nhánh PostgreSQL đầy đủ trên cây cuối. |
| 12. Security requirements | Không in ENVFILE, DSN, token; chứng cứ trong repo chỉ có id, digest, số đo. Bộ test chỉ chạy trên cơ sở dữ liệu lab của container `amc-auto-pg`. |
| 13. Documentation requirements | Lưu trữ phần A (báo cáo và dòng lượt), phần B (quyết định về cổng lược đồ của mã lịch sử), phần D; mục 0, 7, 8, 9, 11, 12 của sổ; một dòng «M1 đã chốt ở L3» ở Roadmap và Handoff nếu chốt được. |
| 14. Required evidence | `$W/logs/M1b-*.log` và `M1b-pg-full.xml`; `$W/evidence/M1/chain-*.json`; `close-receipt.txt`. |
| 15. Stop, rollback, handoff | Dừng phần chốt M1 khi bộ đầy đủ lộ lỗi mới ngoài ba phép thử đã biết: ghi hồi quy ở mục 11, không chốt. Hoàn nguyên bằng `git checkout`. Bàn giao cho AD-25. |

"""
text = text.replace(anchor, brief.replace("\n", eol) + anchor)
with open(path, "w", newline="") as handle:
    handle.write(text)
print("brief inserted; HEAD", HEAD)
