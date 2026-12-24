"""Close AD-34 in the ledger and archive: record the eleventh scheduled run.

Usage: ad34_close.py <repo> <W> <head doc commit short> <first doc commit short> <opening commit short> <AT> [--dry]
Run after the two design document commits; the tree is then clean.
"""

import ast
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import append_to_row, eol_of, git, insert_after, insert_before, load, num, one, replace_row, save  # noqa: E402

REPO, W, CODE, FIRST, OPENING, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]
DRY = "--dry" in sys.argv[7:]
LOGS, EVIDENCE = W / "logs", W / "evidence" / "AD-34"
LEDGER, ARCHIVE, DESIGN = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md"


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


# --- facts ------------------------------------------------------------------------------------
assert git(REPO, "rev-parse", "HEAD").strip().startswith(CODE)
assert git(REPO, "rev-parse", "HEAD~1").strip().startswith(FIRST) and git(REPO, "rev-parse", "HEAD~2").strip().startswith(OPENING)
assert git(REPO, "diff", "--name-only", OPENING, "HEAD").split() == [DESIGN]
assert not git(REPO, "status", "--short").strip()
doc = git(REPO, "show", f"HEAD:{DESIGN}")
table_rows = sum(1 for line in doc.splitlines() if line.startswith("|"))
design_check = log("AD-34-design-check.log")
assert design_check.count("AD-34 design document: OK") == 1 and "status summary matches the table" in design_check and "missing: []" in design_check
paths_checked = int(re.search(r"backticked paths checked: (\d+)", design_check).group(1))
assert paths_checked >= 89


def bullets(start, end):
    return sum(1 for line in doc.split(start, 1)[1].split(end, 1)[0].splitlines() if line.startswith("- "))


datasets = bullets("### 2.2 Dữ liệu", "### 2.3 Thang chấm")
rubrics = bullets("### 2.3 Thang chấm", "### 2.4 Công cụ không gọi mô hình")
section = doc.split("### 2.4 Công cụ không gọi mô hình", 1)[1].split("### 2.5 Công cụ có gọi mô hình", 1)[0]
assert bullets("### 2.4 Công cụ không gọi mô hình", "### 2.5 Công cụ có gọi mô hình") == 10  # one bullet lists two tools
offline = sorted(set(token for token in re.findall(r"`([^`]+\.py)`", section) if not token.startswith("tests/test_")))
locked = bullets("### 2.6 Kết quả đã khóa", "### 2.7 Sổ năng lực và CI")
assert (datasets, rubrics, len(offline), locked) == (5, 4, 11, 7), (datasets, rubrics, len(offline), locked)
status = ast.literal_eval(re.search(r"(\{[^}]*\})", design_check).group(1))
assert status == {"có": 4, "có một phần": 14, "chưa có": 3}
have, part, none = status["có"], status["có một phần"], status["chưa có"]
challenges = [re.sub(r"^\d+\. ", "", line) for line in doc.split("## 6. Thách thức dành cho người phản biện", 1)[1].splitlines()
              if re.match(r"^\d+\. ", line)]
assert len(challenges) == 6
facts = (EVIDENCE / "verified-facts.txt").read_text(encoding="utf-8")
assert "paths checked: 52; missing: []" in facts and "key cases = 50" in facts
inventory = (EVIDENCE / "inventory.txt").read_text(encoding="utf-8")
docs_eval = int(re.search(r"== docs/evaluation: (\d+) tracked files", inventory).group(1))
tests_eval = int(re.search(r"== tests/evaluation: (\d+) tracked files", inventory).group(1))
assert (docs_eval, tests_eval) == (849, 94)
for name in ("verified-facts-2.txt", "verified-facts-3.txt", "verified-facts-4.txt", "verified-facts-5.txt"):
    assert (EVIDENCE / name).stat().st_size > 0, name
auto = log("AD-34-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
app_state = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()
checked = datetime.fromtimestamp((LOGS / "AD-34-automation-check.log").stat().st_mtime).strftime("%H:%M")
before, after = log("AD-34-model-before.txt").strip(), log("AD-34-model-after.txt").strip()
assert before == after == "51"  # no model call in this run
tally = (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines()
folded = int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip())
assert len(tally) == folded, (len(tally), folded)  # no fire without a lock since the last run folded them

# --- ledger -----------------------------------------------------------------------------------
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
start, end = one(rows, "### AD-34 · Kiểm kê tài sản đánh giá AI có sẵn"), one(rows, "## 9. Milestone hiện tại và tiêu chí")
brief = [line for line in rows[start:end] if line.strip()]
assert brief[1].startswith("Ưu tiên bậc 4") and len([line for line in brief if line.startswith("| ")]) == 16
del rows[start:end]
insert_before(rows, "## 9. Milestone hiện tại và tiêu chí", [
    "### Chưa có phiếu đang mở", "",
    "Không có phiếu đang mở. AD-02, AD-03, AD-25, AD-34, AD-43, AD-47, phiếu của lượt 14:39 và phiếu chốt M1 đã đóng; phiếu của chúng ở lưu trữ phần E. "
    "Lượt kế lập phiếu 15 trường cho AD-46 trước khi làm; nếu phiếu đó cần đo lại bằng mô hình thì ghi ngân sách vào phiếu.", "",
])
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | Không có hạng mục `IN_PROGRESS`. AD-34 đóng ở lượt 19:58 (DONE, L3): tài liệu `{DESIGN}` đối chiếu 21 tiêu chí của phần H với dụng cụ và dữ liệu đánh giá đã có trong repo, "
    f"phần phải xây và cách tính điểm đề xuất («có» {have}, «có một phần» {part}, «chưa có» {none}). Lượt này không gọi mô hình, không đổi mã sản phẩm, không chạy benchmark |")
i = one(rows, "| Milestone |")
old_tail = "Kế tiếp `AD-34` → `AD-46` → `AD-35` → `AD-36` (mục 9)"
assert old_tail in rows[i]
rows[i] = rows[i].replace(old_tail, "`AD-34` đóng ở L3 ở lượt 19:58 (bảng 21 tiêu chí ↔ dụng cụ có sẵn ↔ phần phải xây). Kế tiếp `AD-46` → `AD-35` → `AD-36` (mục 9)")
i = one(rows, "| Việc kế |")
assert "Kế thừa:" in rows[i] and rows[i].startswith("| Việc kế | AD-34:")
rows[i] = ("| Việc kế | AD-46: quyết định thứ tự dữ kiện trong snapshot đã duyệt (`sorted(claims)` ở `app/business_knowledge.py` làm số thứ tự F1, F2 và đầu vào mô hình đổi giữa các lần chạy), kèm phép thử; "
           "nếu đổi thứ tự thì đo lại trên bộ holdout trước khi ghi nhận; lập phiếu 15 trường trước khi làm và ghi ngân sách mô hình nếu cần đo. "
           "Sau AD-46: AD-35 (lượt benchmark; phiếu ghi ngân sách mô hình trước khi gọi; "
           f"đề xuất ở mục 4 của `{DESIGN}`) rồi AD-36. " + rows[i][rows[i].index("Kế thừa:"):])
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 19:58 đến {AT}: đóng AD-34 (hạng mục nghiên cứu, dành trọn lượt). Viết `{DESIGN}`: bảng 21 tiêu chí của phần H ↔ dụng cụ và dữ liệu đã có ↔ đo được gì hôm nay ↔ "
    f"phần phải xây ↔ cách tính điểm đề xuất. Kiểm kê: `docs/evaluation` {docs_eval} tệp, `tests/evaluation` {tests_eval} tệp; bộ holdout 50 brief (năm nhóm người × WF-03 và WF-13, 23 trường mỗi brief), "
    f"10 brief đóng băng, {rubrics} thang chấm, {len(offline)} công cụ không gọi mô hình, {locked} kết quả đã khóa. Kết quả: «có» {have} tiêu chí (5, 19, 20, 21), «có một phần» {part}, «chưa có» {none} (9, 11, 14). "
    "Phát hiện: mọi điểm chất lượng đã khóa đều do AI chấm, chưa có phiếu của người làm Marketing; ba vai của WF-03 không có công cụ để đo tiêu chí 12; không brief nào trong holdout thiếu dữ kiện. "
    f"Kiểm: script đối chiếu 21 tên tiêu chí với phần H (khớp), {num(paths_checked)} đường dẫn trong tài liệu (đủ), hình dạng bảng; tổng kết mức khớp số đếm trong bảng. "
    "Không đổi mã nên không chạy lại bộ mặc định (sàn vẫn là số đo của lượt 19:40). "
    f"Không gọi mô hình (số khối `prompt eval time` trước và sau lượt đều là {before}). Lịch: ứng dụng vẫn báo tạm dừng nhưng lượt này vẫn được kích hoạt và làm việc tới nơi. "
    f"Commit tài liệu `{FIRST}` và `{CODE}`, cộng commit ghi sổ |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {checked}). Ứng dụng vẫn báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}` (từ 19:25), "
    "nhưng lượt định kỳ 19:58 vẫn được kích hoạt và làm việc tới nơi; vòng tự động không tự tạm dừng. Chủ dự án nên kiểm tra trên trang Automations vì trạng thái hiển thị chưa khớp với thực tế. "
    "Mười một lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 kế tiếp sau ba lượt có tiến triển nữa |")
i = one(rows, "| Sàn test |")
head = "Mặc định (SQLite), đo ở lượt 19:40 trên cây đúng bằng commit mã `9c46e1f`:"
assert rows[i].startswith("| Sàn test | " + head)
rows[i] = rows[i].replace(head, "Mặc định (SQLite), số đo gần nhất đo ở lượt 19:40 trên cây đúng bằng commit mã `9c46e1f`:")
append_to_row(rows, "| Sàn test |", "Lượt 19:58 (AD-34) chỉ thêm một tài liệu trong `docs/`, không đổi mã nên không chạy lại bộ mặc định; sàn giữ nguyên số đo của lượt 19:40")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 11 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 11 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 3 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 11 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc ",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: AD-46 theo dòng «Việc kế». Bắt đầu bằng: đọc dòng AD-46 ở mục 7, số đo hai phiên bản đầu vào của AD-25 ở lưu trữ phần D và phần E, "
    "và hàm `resolved()` của `app/business_knowledge.py`; lập phiếu 15 trường; quyết định thứ tự dữ kiện (theo brief hay theo mã hiệu revision) kèm phép thử; nếu đổi thứ tự thì ghi ngân sách mô hình vào phiếu rồi đo lại "
    "trên bộ holdout trước khi ghi nhận. AD-35 đi sau AD-46 và cần phiếu có ngân sách mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. "
    "Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. Bài học cần giữ: (1) bộ mặc định không thấy chính sách PostgreSQL; (2) cột JSON của ORM nhận `None` thành JSON null; "
    "(3) một phép thử chạy mã cũ có thể đỏ vì nhiều lớp; (4) không kết thúc lượt khi còn việc nợ; (5) script ghi sổ dùng thư viện chung ở ngoài repo, hàm thay dòng tự từ chối khi mất ô đầu; "
    "(6) khi đo độ ổn định, băm cả phần đầu vào; (7) công cụ gọi PowerShell nên đọc byte rồi tự giải mã, không dùng `text=True`; (8) không dùng `stash` hay `reset` để kiểm lại RED; "
    "(9) khi kiểm kê, mô tả công cụ theo câu docstring và danh sách import, không theo tên tệp; số đếm ghi kèm quy tắc đếm; (10) số của trợ lý khảo sát phải kiểm lại bằng script trước khi đưa vào tài liệu; "
    "(11) hai công cụ kiểm hình dạng và cuối dòng so với HEAD, nên tệp mới chỉ kiểm được sau commit. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. "
    "Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
replace_row(rows, "| AD-34 |",
    f"| AD-34 | 4 · Kiểm kê tài sản đánh giá AI có sẵn (`docs/evaluation`, `tests/evaluation`, sổ năng lực) rồi thiết kế AMC AI Capability Benchmark theo 21 tiêu chí, dùng lại bộ holdout và công cụ đo có sẵn. "
    f"Đã làm ở lượt 19:58: `{DESIGN}` | Bảng 21 dòng, năm cột, mỗi tiêu chí đúng một lần và nguyên văn theo phần H; dụng cụ có sẵn kèm đường dẫn; phần phải xây; cách tính điểm đề xuất; "
    f"quyết định viết rõ AD-35 đo những tiêu chí nào trước. Kết quả: đạt (script đối chiếu {num(paths_checked)} đường dẫn, đủ; «có» {have}, «có một phần» {part}, «chưa có» {none}) | DONE |")
i = one(rows, "**M2 · Năng lực AI: đo thật và quyết định model.**")
chain = "`AD-25` → `AD-34` → `AD-35` → `AD-36`"
assert chain in rows[i]
rows[i] = rows[i].replace(chain, "`AD-25` → `AD-34` → `AD-46` → `AD-35` → `AD-36`")
i = one(rows, "- AD-34: bảng 21 tiêu chí")
rows[i] = rows[i].rstrip() + (f" Đạt ở lượt định kỳ 19:58 ngày 11/12/2026, mức L3 trong lab: `{DESIGN}`; «có» {have}, «có một phần» {part}, «chưa có» {none}; "
                              "đề xuất AD-35 đo trước các tiêu chí máy đo được trên 10 brief đóng băng của WF-03, mỗi brief ba lần (90 lượt gọi), sau khi làm AD-46.")
insert_after(rows, "- AD-34: bảng 21 tiêu chí", [
    "- AD-46: thứ tự dữ kiện trong snapshot đã duyệt theo mã hiệu revision thay vì theo brief làm đầu vào mô hình đổi giữa các lần chạy (đo ở AD-25). Cần quyết định kèm phép thử; "
    "nếu đổi thứ tự thì đo lại trên bộ holdout trước khi ghi nhận. Làm trước AD-35 để số đo ổn định giữa các lần không lẫn với thứ tự dữ kiện.",
])
replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 48 hạng mục (AD-00 đến AD-47): DONE 9, OPEN 39, IN_PROGRESS 0, BLOCKED 0 |")
i = one(rows, "| Kiểm thử |")
old_head = "| Kiểm thử | Mặc định 956 phép thử trên SQLite:"
assert rows[i].startswith(old_head)
rows[i] = rows[i].replace(old_head, "| Kiểm thử | Số đo gần nhất (lượt 19:40); lượt 19:58 (AD-34) chỉ thêm tài liệu nên không chạy lại. Mặc định 956 phép thử trên SQLite:")
append_to_row(rows, "| Chất lượng đầu ra |",
              f"Bảng 21 tiêu chí ↔ dụng cụ đo có sẵn ↔ phần phải xây: `{DESIGN}` (AD-34, lượt 19:58): «có» {have}, «có một phần» {part}, «chưa có» {none}; mọi điểm chất lượng đã khóa đều do AI chấm")
replace_row(rows, "| Kế tiếp |",
            f"| Kế tiếp | AD-46: quyết định thứ tự dữ kiện kèm phép thử; lập phiếu trước khi làm. Rồi AD-35 (phiếu có ngân sách mô hình; đề xuất ở mục 4 của `{DESIGN}`) rồi AD-36. "
            "Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
if not DRY:
    save(REPO, LEDGER, eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load(REPO, ARCHIVE)
eol = eol_of(archive)
rows = archive.split(eol)
header = one(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 19:58 đến {AT} | AD-34 | Đóng AD-34 ở L3; hạng mục nghiên cứu, dành trọn lượt. Viết `{DESIGN}`: bảng 21 tiêu chí của phần H ↔ dụng cụ và dữ liệu đã có ↔ đo được gì hôm nay ↔ phần phải xây ↔ "
    f"cách tính điểm đề xuất. Kiểm kê: `docs/evaluation` {docs_eval} tệp, `tests/evaluation` {tests_eval} tệp; bộ holdout 50 brief (năm nhóm người × WF-03 và WF-13, 23 trường mỗi brief), 10 brief đóng băng, "
    f"{rubrics} thang chấm, {len(offline)} công cụ không gọi mô hình, {locked} kết quả đã khóa. Kết quả: «có» {have} tiêu chí (5, 19, 20, 21), «có một phần» {part}, «chưa có» {none} (9, 11, 14). "
    "Phát hiện: mọi điểm chất lượng đã khóa do AI chấm, chưa có phiếu của người làm Marketing; ba vai của WF-03 không có công cụ để đo tiêu chí 12; không brief nào trong holdout thiếu dữ kiện. "
    "Một trợ lý khảo sát (cùng phiên, cùng mô hình) liệt kê tài sản để định vị; mọi dẫn chứng đưa vào tài liệu được kiểm lại bằng script; hai số của báo cáo trợ lý không dùng được. "
    f"Đề xuất cho AD-35 ở mục 4 của tài liệu, chờ chủ dự án phản biện. Không gọi mô hình, không đổi mã sản phẩm, không đổi nguồn đóng băng, fingerprint vẫn APPROVED. | Tài liệu `{FIRST}` và `{CODE}` (commit sau thu hẹp phạm vi hai câu); "
    f"phiếu `{OPENING}`; phần ghi sổ ở commit của dòng này | Script kiểm tài liệu: 21 tên tiêu chí khớp phần H, {num(paths_checked)} đường dẫn trong ngoặc kép ngược đều tồn tại, "
    f"{table_rows} dòng bảng đủ vạch kết thúc, tổng kết mức khớp số đếm trong bảng (`$W/logs/AD-34-design-check.log`). Số đếm và câu trích dẫn: `$W/evidence/AD-34/inventory.txt`, `verified-facts.txt`, "
    "`verified-facts-2.txt`, `verified-facts-3.txt`, `verified-facts-4.txt`, `verified-facts-5.txt`. Bộ mặc định không chạy lại vì lượt này chỉ thêm tài liệu; sàn vẫn là số đo của lượt 19:40. "
    f"Không gọi mô hình (số khối `prompt eval time` trước và sau lượt đều là {before}) | "
    "AD-46 (quyết định thứ tự dữ kiện kèm phép thử; lập phiếu), rồi AD-35 (phiếu có ngân sách mô hình), rồi AD-36 |")]
header_b = one(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    "| 2026-12-11 | Đề xuất AD-35 đo trước các tiêu chí máy đo được ngay (hoàn thành, chi phí và độ trễ, dùng nguồn, câu vượt nguồn) trên WF-03 với 10 brief đóng băng, mỗi brief ba lần; AD-46 làm trước; WF-13 chưa vào AD-35 | "
    "Các tiêu chí đó đã có công cụ và số đo (5, 20, 21 và phần máy của 15, 17); 10 brief đóng băng có một brief cho mỗi ô; ba lần chạy để không kết luận từ một lần; "
    "đầu vào của hai vai WF-03 đang có hai phiên bản nên phải quyết định AD-46 trước | Chạy cả 25 brief WF-03 của holdout ngay (tốn ngân sách trước khi biết phép đo chạy được); "
    "chấm các tiêu chí cần người bằng một mô hình trong cùng lượt (không phải phản biện độc lập, không có ngân sách); gộp thành một điểm tổng hợp (chưa có trọng số do chủ dự án duyệt) | "
    "Ngân sách ước từ số đo của một brief; chưa kiểm có hành trình lặp được cho WF-13 không; đề xuất chờ chủ dự án phản biện | Vòng tự động, lượt 19:58; chủ dự án có thể bác |",
    "| 2026-12-11 | AD-34 không viết công cụ mới, không đổi rubric đã khóa; khi benchmark, hai tiêu chí 7 và 12 để trống kèm ghi chú, không ghi 0 | "
    "Các công cụ tóm tắt, chấm mù, kiểm dữ kiện đã có và chỉ nhập thư viện chuẩn; tiêu chí 7 đo hệ thống chứ không đo vai; tiêu chí 12 chưa có công cụ để đo ở ba vai của WF-03; "
    "ghi 0 sẽ làm điểm sụt vì thiếu phép đo chứ không vì vai làm sai | Viết một công cụ chấm tổng hợp mới (dùng trùng); điền 0 cho tiêu chí chưa đo (mất khả năng phân biệt «chưa đo» với «làm sai») | "
    "Mười bốn tiêu chí «có một phần»: muốn có điểm cho chúng thì cần người chấm hoặc giám khảo là mô hình | Vòng tự động, lượt 19:58; chủ dự án có thể bác |",
]
header_c = one(rows, "| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |")
assert rows[header_c + 1] == "|---|---|---|---|---|---|"
rows[header_c + 2:header_c + 2] = [
    "| 2026-12-11 | Tài sản đánh giá AI có sẵn trong repo, cho benchmark 21 tiêu chí | Nội dung repo, đọc bằng script ngày 11/12/2026: `tests/evaluation/c3/holdout-v1.json`, `tests/evaluation/c3/qualification-v2.json`, "
    "`tests/evaluation/c3/SCORING.md`, `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`, `docs/evaluation/C3-QUALITY-RESULTS.md`, `docs/evaluation/c3-product-v2/RESULTS.md`, `docs/evaluation/rs01/README.md`, "
    "`docs/evaluation/rs02/README.md`, `docs/evaluation/department-study/RESULTS.md`, `docs/evaluation/kpi-integrity/RESULTS.md`, `docs/evaluation/buyer-journey-v1/RESULTS.md`, "
    "`docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`, `.github/workflows/ci.yml` | Bằng chứng nội bộ: đường dẫn, số đếm và câu trích dẫn đã kiểm lại bằng script; chưa đọc toàn bộ logic của từng công cụ, "
    "chưa mở tệp nén và artifact của CI; số đo AD-25 lấy từ một brief | Đã có: bộ holdout 50 brief, 10 brief đóng băng, bốn thang chấm, các công cụ tóm tắt và chấm mù không gọi mô hình, kết quả đã khóa. "
    f"Thiếu: điểm của người làm Marketing, công cụ chia câu được nguồn hỗ trợ trên câu cần nguồn, ca thiếu dữ kiện cho WF-03 và WF-13, phép đo cho ba tiêu chí 9, 11, 14 | `{DESIGN}`; AD-46, AD-35, AD-36 |",
]
header_d = one(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
rows[header_d + 2:header_d + 2] = [
    f"| Bảng 21 tiêu chí của `{DESIGN}` tại commit `{CODE}`, đếm bằng script từ cột «đo được gì hôm nay» (`$W/logs/AD-34-design-check.log`) | "
    f"«có» {have} tiêu chí (5, 19, 20, 21); «có một phần» {part} (1, 2, 3, 4, 6, 7, 8, 10, 12, 13, 15, 16, 17, 18); «chưa có» {none} (9, 11, 14). Là kiểm kê, không phải điểm của mô hình |",
]
part_f = one(rows, "## F. Kiểm chứng lịch tự động")
brief_text = brief[:]
for index, line in enumerate(brief_text):
    if line.startswith("| 6. Scope |"):
        brief_text[index] = line.rstrip(" |") + " Đã xong đủ; không viết công cụ mới. |"
    elif line.startswith("| 10. Acceptance criteria |"):
        brief_text[index] = line.rstrip(" |") + " Kết quả: đạt. |"
    elif line.startswith("| 14. Required evidence |"):
        brief_text[index] = line.rstrip(" |") + (" Thêm: `$W/evidence/AD-34/verified-facts.txt`, `verified-facts-2.txt`, `verified-facts-3.txt`, `verified-facts-4.txt`, `verified-facts-5.txt`; "
                                                  "`$W/logs/AD-34-design-check.log`, `AD-34-automation-check.log`, `AD-34-model-before.txt`, `AD-34-model-after.txt`. |")
for line in brief_text:  # the dry run does not reach save(), so the row shape is checked here
    assert not line.startswith("|") or line.endswith("|"), line[:80]
challenge_text = " ".join(f"({number}) {item}" for number, item in enumerate(challenges, 1))
insert_before(rows, "## F. Kiểm chứng lịch tự động", [
    brief_text[0], "",
    f"Đóng ở lượt định kỳ 19:58 ngày 11/12/2026. Mức đạt: L3, là tài liệu thiết kế dựa trên đọc và đếm tệp trong repo bằng script; chưa chạy benchmark, chưa có điểm mới của mô hình.", "",
    *brief_text[1:], "",
    "**Kết quả.** Tài liệu đối chiếu 21 tiêu chí của phần H với dụng cụ và dữ liệu đã có, phần phải xây và cách tính điểm đề xuất; "
    f"commit `{FIRST}`, rồi `{CODE}` thu hẹp phạm vi hai câu về đúng chỗ đã kiểm. Bảng: «có» {have} tiêu chí (5, 19, 20, 21), «có một phần» {part}, «chưa có» {none} (9, 11, 14). "
    "Không viết công cụ mới, không gọi mô hình, không đổi rubric hay kết quả đã khóa.", "",
    "**Thách thức dành cho người phản biện.** " + challenge_text + " "
    "(7) Tài liệu mô tả công cụ theo câu docstring và danh sách import, chưa đọc logic; có thể có việc bảng ghi «phải xây» thì một công cụ đã làm rồi. "
    "(8) Hai số của báo cáo trợ lý khảo sát đã bị loại khi kiểm lại (số dòng sổ năng lực, số tệp phép thử liên quan); các số còn lại đều kiểm bằng script nhưng mới ở mức đường dẫn, số đếm và câu trích dẫn.", "",
])
if not DRY:
    save(REPO, ARCHIVE, eol.join(rows))
print("dry run complete" if DRY else "written", "| paths:", paths_checked, "| status:", status, "| bullets:", (datasets, rubrics, len(offline), locked), "| table rows:", table_rows,
      "| model blocks", before, after, "| app", app_state, "| checked", checked)
