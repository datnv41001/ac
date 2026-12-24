"""Run 21, opening: the brief of AD-05 in ledger section 8, IN_PROGRESS in its section 7 row, the state rows of section 0.
Usage: r21a.py <repo> <W> [--dry]"""
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r21a")
app = c.automation("AD-05-automation-check.log")["app"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-05-lock.txt")).group(1))["started"]
assert head == "078a5fd", head
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"))
flat = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")

matrix = flat("docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
table = [line for line in matrix.splitlines() if re.match(r"^\| \d \| ", line)]
cover = lambda word: sum(1 for line in table if line.split(" | ")[3] == word)
block = matrix[matrix.index("## Dòng thiếu, xếp cho AD-05"):matrix.index("## Kiểm lại")]
agents = next(n for n, line in enumerate(flat("AGENTS.md").splitlines(), 1) if "negative tests" in line.lower())
N = c.fact(rows=len(table), full=cover("có"), part=cover("một phần"), none=cover("chưa có"), missing=sum(1 for line in block.splitlines() if re.match(r"^\d+\. ", line)), numbers=list(range(0, 17)), budget=15, agents=agents)
assert N["rows"] == 8 and N["missing"] == 9 and N["full"] == 2 and N["part"] == 4 and N["none"] == 2, N

brief = [
    "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra",
    "",
    "Ưu tiên bậc 4, milestone M3 «bảo mật bắt buộc». Phụ thuộc AD-04 (đã xong ở mức L2). Rủi ro: phép thử chỉ chứng minh fixture, nghĩa là lỗi giả không đi qua đường lỗi thật của ứng dụng; hoặc một dòng thiếu hóa ra là thiếu chức năng, khi đó ghi thành hạng mục thay vì viết phép thử giả.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-05. Khóa lượt lấy với mã `AD-05`. |",
    f"| 2. Background | AD-04 lập `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`: trong {N['rows']} yêu cầu phép thử âm bắt buộc, «có» {N['full']} dòng, «một phần» {N['part']}, «chưa có» {N['none']}; {N['missing']} dòng thiếu xếp cho hạng mục này. Dòng 6 (tenant tạm ngưng) chờ AD-52; dòng 5 (webhook) chờ bộ nhận webhook đầu tiên. |",
    "| 3. Business objective | Chủ dự án biết rằng tám dạng tấn công hoặc sự cố mà cổng phát hành bắt buộc phải có phép thử âm đều được bộ test giữ chân trên cả SQLite và PostgreSQL; một hồi quy cô lập hoặc rò bí mật thuộc các dạng này làm bộ test đỏ. |",
    f"| 4. Canonical references | `docs/SECURITY_AND_GA_BLOCKERS.md` (danh sách tám phép thử âm bắt buộc); `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`; `AGENTS.md` (dòng {N['agents']}: yêu cầu phép thử âm cho truy cập chéo tenant và chéo nhãn hiệu); tiêu chí M3 ở mục 9 của sổ; `tests/agency_fixtures.py` (fixture `api` chạy trên SQLite và PostgreSQL). |",
    f"| 5. Current baseline commit | `main` tại `{head}` (đầu lượt {started} ngày {T['today']}). |",
    f"| 6. Scope | Theo thứ tự dòng thiếu trong ma trận, mỗi lượt một nhóm: (a) dòng 8: phản hồi lỗi, vết và nhật ký không chứa bí mật hay dữ liệu của tenant khác; (b) dòng 3: quét điểm cuối nhận mã định danh từ thân yêu cầu; (c) các trường hợp còn thiếu của dòng 1, 2, 4, 7; (d) phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context`. Lỗi lộ ra thì sửa tối thiểu hoặc ghi ở mục 11 kèm mức độ. Nhóm của lượt {started}: dòng 8, thời gian dự kiến {N['budget']} phút. |",
    "| 7. Non-scope | Không thêm chức năng mới: trạng thái tenant tạm ngưng là AD-52, bộ nhận webhook là hạng mục riêng; không đổi tệp đóng băng ở mục 6 của sổ; không xóa hay nới phép thử âm; không gọi mô hình. |",
    "| 8. Functional requirements | Mỗi phép thử mới chạy trên SQLite và PostgreSQL lab qua fixture `api`; chứng minh điều tiêu cực kèm một phép đối chứng dương (điều bị cấm đã xảy ra ở nơi được phép); ở nơi có lỗi thật thì ghi log phép thử đỏ trước khi sửa; ghi vào ma trận bằng dòng mới kèm lượt và commit. |",
    "| 9. Technical constraints | ruff; khi có thay đổi mã chạy bộ mặc định với `AMC_TEST_PG` không được đặt: 0 lỗi, số đạt không dưới sàn ở mục 0. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py append` trước phép thử phụ thuộc adapter. Ngân sách mô hình: 0 lượt gọi. |",
    "| 10. Acceptance criteria | Mọi dòng thiếu trong ma trận có phép thử đạt trên SQLite và PostgreSQL, hoặc lý do ghi rõ vì sao một nhánh không áp dụng (tiêu chí M3 ở mục 9); lỗi lộ ra được sửa hoặc ghi ở mục 11 kèm mức độ; bộ mặc định không dưới sàn; không phép thử âm nào bị xóa hay nới. |",
    "| 11. Test requirements | ruff; phép thử nhắm tới trên SQLite, rồi trên PostgreSQL lab; bộ mặc định khi có thay đổi mã. Log phép thử đỏ (nếu có) để ở `$W/logs/AD-05-red.log`. |",
    "| 12. Security requirements | Dữ liệu thử là dữ liệu tổng hợp; bí mật thử là chuỗi tổng hợp có đánh dấu, không dùng bí mật thật; không in ENVFILE; token không ghi vào sổ, tài liệu hay commit. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ; dòng mới trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`; một dòng lưu trữ phần A; quyết định phần B khi có. |",
    "| 14. Required evidence | `$W/evidence/AD-05/`; `$W/logs/AD-05-*` (không kể tệp chứa token của lượt). |",
    "| 15. Stop, rollback, handoff | Sắp hết thời gian của lượt thì dừng nhóm đang làm ở trạng thái đã commit, hạng mục để `IN_PROGRESS` và ghi việc dang ở trường 6; hoàn nguyên bằng `git checkout`. Xong khi mọi dòng thiếu đã có phép thử hoặc lý do; khi đó chuyển phiếu sang lưu trữ phần E. |",
    "",
    "",
]
c.add_brief(brief)
c.tail("| AD-05 |", "| OPEN", "| IN_PROGRESS")
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | `AD-05` đang làm từ lượt {started} ngày {T['today']}: nhóm dòng 8 (phản hồi lỗi, vết và nhật ký không chứa bí mật hay dữ liệu của tenant khác); phiếu ở mục 8. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.swap("| Milestone |", "`AD-36` đang làm: hoàn tất gói XD-02 với số đo của AD-25 và AD-35. Sau AD-36: M3 (mục 9)",
       f"`AD-36` đóng ở mức L2 ở lượt 00:11 ngày {T['today']} (gói XD-02 có số đo nền và giá). M3 · bảo mật bắt buộc đang làm: `AD-04` đóng ở mức L2 ở lượt 00:22 (ma trận tám phép thử âm bắt buộc), `AD-05` đang làm (mục 9)")
assert c.write() == "written"
