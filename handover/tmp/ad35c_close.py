"""Record the sixteenth scheduled run in the ledger and archive. AD-35 measured the five frozen briefs with the server's prompt cache off, so all eight
measured briefs have both server states; the part that needs no owner decision is complete and AD-35 becomes BLOCKED-OWNER (AD-49, reading of the gate).

Usage: ad35c_close.py <repo> <W> <HEAD short> <AT> [--dry]
Run after the last commit of the run; the tree is then clean.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import eol_of, git, load, num, one, replace_row, save, summary_of  # noqa: E402

REPO, W, CODE, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
DRY = "--dry" in sys.argv[5:]
LOGS, COLD = W / "logs", W / "evidence" / "AD-35" / "cold"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
OPENING, FLOOR_TREE, LAST = "45667ad", "b10ce4e", "0a714f6"
RESULTS = "docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md"
FROZEN = ("v2-01", "v2-03", "v2-05", "v2-07", "v2-09")


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def clock(values):
    """Lowest, mean and highest seconds with decimal commas."""
    return f"{values['min']:.2f}".replace(".", ","), f"{values['mean']:.2f}".replace(".", ","), f"{values['max']:.2f}".replace(".", ",")


def rng(values):
    low, _, high = clock(values)
    return f"{low} đến {high}"


def sec(value):
    return f"{value:.2f}".replace(".", ",")


# --- facts ------------------------------------------------------------------------------------
assert git(REPO, "rev-parse", "HEAD").strip().startswith(CODE) and not git(REPO, "status", "--short").strip()
history = git(REPO, "rev-list", "--reverse", f"{LAST}..HEAD").splitlines()
files = {line[:7]: sorted(git(REPO, "show", "--name-only", "--format=", line).split()) for line in history}
assert list(files) == [OPENING, CODE] and files[OPENING] == [LEDGER] and files[CODE] == [RESULTS], files
assert not git(REPO, "diff", "--name-only", FLOOR_TREE, "HEAD", "--", "app", "migrations", "catalog", "tests", "scripts").strip()  # no code changed: the floor stands
old_default = log("AD-35b-default.log")
assert f"tree {FLOOR_TREE} uncommitted=0" in old_default.split("\n")[0] and "pytest exit=0" in old_default
floor, floor_secs = summary_of(old_default)
d_passed, d_skipped, d_subtests = (int(re.search(pattern, floor).group(1)) for pattern in (r"(\d+) passed", r"(\d+) skipped", r"(\d+) subtests passed"))
assert (d_passed, d_skipped, d_subtests) == (635, 337, 43)
floor_result = f"{num(d_passed + d_skipped)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt ({floor_secs.replace('.', ',')} s)"
journey_log = log("AD-35c-cold-frozen.log")
assert f"tree {OPENING} uncommitted=0" in journey_log.split("\n")[0] and "pytest exit=0" in journey_log, journey_log.split("\n")[0]
journey, journey_secs = summary_of(journey_log)
assert journey.startswith("1 passed in 3"), journey
comparison = read_json(COLD / "comparison.json")
frozen, frozen_total, all_total = comparison["frozen_briefs"], comparison["frozen_totals"], comparison["all_totals"]
assert tuple(frozen) == FROZEN and frozen_total["cold"]["attempts"] == 45 == frozen_total["cold"]["completed"] * 3 == frozen_total["cold"]["runs"] * 3
cold_all, default_all = all_total["cold"], all_total["default"]
assert (cold_all["runs"], cold_all["attempts"], cold_all["failed_attempts"], cold_all["briefs_with_one_input_version"], cold_all["briefs_with_identical_returns"]) == (24, 72, 0, 8, 8)
assert (default_all["briefs_with_one_input_version"], default_all["briefs_with_identical_returns"], default_all["attempts"]) == (5, 2, 72)
assert all(part["cold_cached_tokens"] == [0] * 9 and part["cold_calls_with_server_account"] == 9 for part in frozen.values())
before = int(re.search(r"before: (\d+)", log("AD-35c-model-before.txt")).group(1))
after = int(re.search(r"after: (\d+)", log("AD-35c-model-after.txt")).group(1))
assert (before, after) == (192, 237) and after - before == frozen_total["cold"]["attempts"]  # the budget of this step is 48
first_run = comparison["cold_against_first_default_run"]
differs = [name for name, part in first_run.items() if part["same_return"] is False]
assert len(first_run) == 24 and differs == ["materials-01:strategy", "agency-01:strategy", "v2-03:strategy", "v2-07:strategy"]
assert comparison["field_order"]["journey_returns_checked"] == comparison["field_order"]["equal_to_the_application_property_order"] == 144
auto = log("AD-35c-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
app_state = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()
assert "b12648-44d50873" in log("AD-35c-server-props.log")
tally = (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines()
assert len(tally) == int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip()), (len(tally),)
report = (REPO / RESULTS).read_text(encoding="utf-8")
assert "**Năm brief đóng băng ở hai trạng thái, và cả tám brief cộng lại.**" in report
f_cold, f_default = frozen_total["cold"], frozen_total["default"]
cold_low, cold_mean, cold_high = clock(cold_all["seconds_per_call"])
default_low, default_mean, default_high = clock(default_all["seconds_per_call"])
outcome = lambda total, name: total["findings_by_outcome"].get(name, 0)  # noqa: E731
eight = (f"trạng thái tắt bộ nhớ đệm {cold_all['briefs_with_one_input_version']}/{len(frozen) + 3} brief một phiên bản đầu vào ở cả ba vai và "
         f"{cold_all['briefs_with_identical_returns']}/{len(frozen) + 3} brief mô hình trả về y hệt; trạng thái mặc định "
         f"{default_all['briefs_with_one_input_version']}/{len(frozen) + 3} và {default_all['briefs_with_identical_returns']}/{len(frozen) + 3}")

# --- ledger -----------------------------------------------------------------------------------
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Milestone |")
old_tail = (f"`AD-35` đang làm: đã đo 8 brief ở trạng thái mặc định và ba brief của cổng ở trạng thái tắt bộ nhớ đệm (mỗi vai một phiên bản đầu vào và mô hình trả về y hệt ở 3/3 brief (trạng thái mặc định: 1/3 brief có một phiên bản đầu vào ở cả ba vai)); "
            "còn năm brief đóng băng chưa đo ở trạng thái đó và hai brief chờ quyết định AD-49. Kế tiếp `AD-35` (đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm) → `AD-36` (mục 9)")
assert old_tail in rows[i], rows[i][-420:]
rows[i] = rows[i].replace(old_tail, f"`AD-35` đã đo đủ tám brief khả dụng ở cả hai trạng thái máy chủ ({eight}) và chờ chủ dự án (AD-49, cách đọc câu cổng). "
                                    "Kế tiếp review quản trị 8 lượt → `AD-36` (mục 9)")
replace_row(rows, "| Hạng mục đang làm |",
    "| Hạng mục đang làm | Không có hạng mục đang làm. `AD-35` chuyển sang `BLOCKED-OWNER` ở lượt 23:01 sau khi đo đủ tám brief ở cả hai trạng thái máy chủ; còn hai brief (AD-49) và cách đọc câu cổng. "
    f"Báo cáo `{RESULTS}` (commit `{CODE}`) có số của cả tám brief ở hai trạng thái (mục 4). Lượt kế: review quản trị 8 lượt, rồi `AD-36` (mở phiếu ở mục 8 trước khi làm) |")
i = one(rows, "| Việc kế |")
assert rows[i].startswith("| Việc kế | AD-35 tiếp tục:") and "Kế thừa:" in rows[i]
rows[i] = ("| Việc kế | (1) Đầu lượt: review quản trị sau 8 lượt có tiến triển (bộ đếm «từ review 8» đã bằng 8): việc đã tạo giá trị gì, thời gian đã dùng, vấn đề lặp lại, có đang quá phức tạp, "
           "chức năng quan trọng nào bị bỏ, test nào chỉ chứng minh fixture, có cần chuyển trọng tâm; ghi kết quả vào lưu trữ phần A rồi đặt lại đúng bộ đếm đó. "
           "(2) Sau review: `AD-36` (gói XD-02 «model mạnh hơn và phần cứng»): lập phiếu 15 trường ở mục 8 trước khi làm; dùng số đo của AD-25 và AD-35 (cả hai trạng thái máy chủ); tra giá hiện hành "
           "có nguồn, ghi nguồn vào lưu trữ phần C; nội dung gói 11 trường chỉ chuẩn bị, dòng ở mục 10 thuộc chủ dự án. Việc khả thi khác theo thứ tự bảng mục 7: phần đo của AD-51 (hành trình đo ghi thứ tự trường "
           "của mỗi đầu ra và so với thứ tự thuộc tính của yêu cầu; công cụ gửi lại gửi đúng thứ tự khóa của ứng dụng), AD-37, AD-38. AD-35 chờ chủ dự án: AD-49 (10/25 brief holdout không vào được quy trình), "
           "xác nhận cách đọc câu cổng; thêm AD-50, AD-51. " + rows[i][rows[i].index("Kế thừa:"):])
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 23:01 đến {AT}: AD-35 tiếp tục ở mức L3 trong lab: đo năm brief đóng băng (`v2-01`, `v2-03`, `v2-05`, `v2-07`, `v2-09`) ở trạng thái tắt bộ nhớ đệm prompt của máy chủ, mỗi brief ba lần. "
    f"Trước khi gọi: cập nhật phiếu (dự kiến 45 lượt trong hạn mức 48); kiểm máy chủ còn cùng bản build qua `/props` ở gốc máy chủ. Đo: {f_cold['runs']} lần chạy, {f_cold['attempts']} lượt gọi, 0 lỗi, máy chủ báo dùng lại 0 token ở mọi lượt "
    f"(`{journey}`); {num(f_cold['tokens_in'])} token vào, {num(f_cold['tokens_out'])} token ra. Kết quả: năm brief đều một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt ở cả ba lần (trạng thái mặc định: "
    f"{f_default['briefs_with_one_input_version']}/5 và {f_default['briefs_with_identical_returns']}/5). Gộp tám brief, mỗi trạng thái {cold_all['runs']} lần chạy và {cold_all['attempts']} lượt gọi: {eight}. "
    f"{cold_all['needs_edit']}/{cold_all['completed']} bản phải sửa ở cả hai trạng thái; lỗi lặp {cold_all['repeated_issues']} so với {default_all['repeated_issues']}; mâu thuẫn {outcome(cold_all, 'contradiction')} so với "
    f"{outcome(default_all, 'contradiction')}, chưa giải quyết {outcome(cold_all, 'unresolved')} so với {outcome(default_all, 'unresolved')}; {num(cold_all['tokens_in'])} token vào, {num(cold_all['tokens_out'])} token ra so với "
    f"{num(default_all['tokens_in'])} và {num(default_all['tokens_out'])}; mỗi lượt gọi trung bình {cold_mean} giây so với {default_mean}. Đầu ra ở trạng thái tắt bộ nhớ đệm trùng lần chạy 1 của trạng thái mặc định ở "
    f"{len(first_run) - len(differs)}/{len(first_run)} cặp brief × vai. Báo cáo (commit `{CODE}`) thêm bảng năm brief và tổng tám brief ở mục 4. AD-35 chuyển sang `BLOCKED-OWNER`: phần không phụ thuộc chủ dự án đã xong; "
    f"còn hai brief (AD-49) và xác nhận cách đọc câu cổng. Không đổi mã, không đổi `app/` hay `migrations/`; fingerprint vẫn `APPROVED`; bộ mặc định không chạy lại vì không có tệp mã nào khác cây đã đo sàn ở lượt 22:15 "
    f"(`{floor}` trên cây `{FLOOR_TREE}`). Lịch: ứng dụng báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}`. Phiếu `{OPENING}`, tài liệu `{CODE}`, cộng commit ghi sổ |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {datetime.fromtimestamp((LOGS / 'AD-35c-automation-check.log').stat().st_mtime).strftime('%H:%M')}). Ứng dụng báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}` "
    "(hai lượt kiểm gần nhất đều thế). Mười sáu lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 mở đầu lượt kế |")
i = one(rows, "| Chờ chủ dự án |")
assert rows[i].endswith("có ghim thứ tự này tường minh ở nơi dựng schema không |")
rows[i] = rows[i][:-len(" |")].rstrip() + ". Thêm từ lượt 23:01: AD-35 đã xong phần không phụ thuộc chủ dự án (tám brief đo được ở cả hai trạng thái máy chủ); còn hai brief bị từ chối ở bước nhập (AD-49) và xác nhận cách đọc câu cổng |"
i = one(rows, "| Sàn test |")
row = rows[i]
a, b = row.index("Cùng bộ có nhánh PostgreSQL"), row.index("Phép thử hành trình `browser_strategy_benchmark.py` chạy đích danh")
middle = row[a:b].rstrip()
assert "Bộ PostgreSQL đầy đủ chưa chạy lại" in middle and middle.endswith("với fixture đã đổi."), middle[-60:]
middle = middle.replace("từ đó đến lượt 22:15 không lượt nào đổi tệp", "từ đó đến lượt 23:01 không lượt nào đổi tệp")
assert "từ đó đến lượt 23:01 không lượt nào đổi tệp" in middle
rows[i] = ("| Sàn test | " + f"Mặc định (SQLite): lượt 23:01 không đổi mã nên không chạy lại; sàn vẫn là số đo ở lượt 22:15 trên cây `{FLOOR_TREE}` (các commit sau đó chỉ sửa tài liệu): {floor_result}. "
           "So với sàn trước đó (633 đạt, 337 bỏ qua): thêm hai phép thử của `tests/test_model_replay.py`; số bỏ qua không đổi. " + middle +
           " Phép thử hành trình `browser_strategy_benchmark.py` chạy đích danh ở trạng thái tắt bộ nhớ đệm: ba brief của cổng `1 passed in 221.72s (0:03:41)` (lượt 22:15, `$W/logs/AD-35b-cold-gate.log`); "
           f"năm brief đóng băng `{journey}` (lượt 23:01, `$W/logs/AD-35c-cold-frozen.log`) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 16 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 16 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 8 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 16 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
i = one(rows, "**Checkpoint cho lượt kế (ghi lúc ")
lessons = rows[i][rows[i].index("Bài học cần giữ:"):rows[i].index("Điều kiện cần kiểm đầu lượt:")]
assert lessons.startswith("Bài học cần giữ: (1)") and "(29) chạy script chốt ở chế độ xem trước" in lessons
rows[i] = (f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: lượt kế bắt đầu bằng review quản trị sau 8 lượt có tiến triển (bộ đếm «từ review 8» bằng 8); khóa lượt kế lấy bằng mã của hạng mục chọn sau review "
    f"dự kiến `AD-36`). Bắt đầu bằng: đọc dòng «Việc kế», bảng tám brief ở hai trạng thái ở mục 4 của `{RESULTS}`, phần A của lưu trữ từ review 8 lần trước (đầu lượt 18:57) tới đây, các dòng AD-35, AD-36, AD-49, AD-50, AD-51 ở mục 7. "
    f"Sau review: mở phiếu 15 trường cho AD-36 ở mục 8 rồi làm theo phiếu; không gọi mô hình nếu phiếu chưa ghi ngân sách. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; "
    "máy chủ mô hình giữ bộ nhớ đệm prompt, trạng thái mặc định của một lượt gọi phụ thuộc lịch sử máy chủ; máy chủ buộc đầu ra theo thứ tự thuộc tính của schema trong yêu cầu. Bằng chứng benchmark của AD-35: `$W/evidence/AD-35/` (trạng thái mặc định) và "
    "`$W/evidence/AD-35/cold/` (trạng thái tắt bộ nhớ đệm, `benchmark.json` gộp tám brief). " + lessons.rstrip(" .") + ". "
    "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
i = one(rows, "| AD-35 |")
old_tail = "Bước kế: đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm (tối đa 48 lượt gọi, đã ghi ở phiếu); hai brief còn lại chờ AD-49; cách đọc câu cổng chờ chủ dự án xác nhận | IN_PROGRESS |"
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)].rstrip() + (f" Lượt 23:01: đo năm brief đóng băng ở trạng thái đó ({f_cold['attempts']} lượt gọi): cả tám brief đo được một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt ở cả ba lần "
                                      "(trạng thái mặc định 5/8 và 2/8). Phần việc không phụ thuộc chủ dự án đã xong. Chờ chủ dự án: hai brief còn lại (AD-49) và xác nhận cách đọc câu cổng | BLOCKED-OWNER |")
i = one(rows, "**Phụ thuộc.**")
assert rows[i].endswith("AD-51 dùng số đo của AD-35; AD-35 không phụ thuộc AD-51.")
rows[i] = rows[i].rstrip() + " AD-36 dùng số đo của AD-35 đã có (tám brief, hai trạng thái máy chủ), không chờ AD-35 đóng."
# --- section 8: the AD-35 brief records this step
brief_start = one(rows, "### AD-35 · Benchmark WF-03 với model trình diễn")
brief_end = one(rows, "## 9. Milestone hiện tại và tiêu chí")
touched = set()
for index in range(brief_start, brief_end):
    line = rows[index]
    if line.startswith("| 6. Scope |"):
        rows[index] = line.rstrip(" |") + f" Kết quả của lượt 23:01: đã đo năm brief đóng băng ở trạng thái đó ({f_cold['attempts']} lượt gọi); `$W/evidence/AD-35/cold/benchmark.json` giờ gộp tám brief. |"
        touched.add(6)
    elif line.startswith("| 9. Technical constraints |"):
        assert line.endswith("tất cả ở trạng thái tắt bộ nhớ đệm prompt. |"), line[-120:]
        rows[index] = line[:-len(" |")] + f" Đã dùng: {f_cold['attempts']} lượt gọi (năm brief × ba lần × ba lượt), còn {48 - f_cold['attempts']} lượt không dùng. |"
        touched.add(9)
    elif line.startswith("| 10. Acceptance criteria |"):
        rows[index] = line.rstrip(" |") + (f" Lượt 23:01: cả tám brief đo được ở trạng thái tắt bộ nhớ đệm prompt: 8/8 brief một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt. "
                                          "Phần đo không phụ thuộc chủ dự án đã xong; còn chờ AD-49 (10 brief đủ ba lần chạy) và xác nhận cách đọc câu cổng, nên hạng mục chuyển sang `BLOCKED-OWNER`. |")
        touched.add(10)
    elif line.startswith("| 14. Required evidence |"):
        rows[index] = line.rstrip(" |") + " Thêm ở lượt 23:01: 15 tệp `run-v2-*.json` và 5 tệp `summary-v2-*.json` trong `$W/evidence/AD-35/cold/`; `benchmark.json` của thư mục này gộp tám brief (bản gộp ba brief giữ ở `benchmark-gate-three-briefs.json`); `$W/logs/AD-35c-*`. |"
        touched.add(14)
    elif line.startswith("| 15. Stop, rollback, handoff |"):
        rows[index] = line.rstrip(" |") + " Bàn giao từ lượt 23:01: hạng mục chờ chủ dự án (AD-49, cách đọc câu cổng); lượt kế bắt đầu bằng review quản trị 8 lượt rồi AD-36. |"
        touched.add(15)
assert touched == {6, 9, 10, 14, 15}, touched
i = one(rows, "- AD-35: điểm của model trình diễn")
assert rows[i].endswith("Còn: năm brief đóng băng chưa đo ở trạng thái tắt bộ nhớ đệm.")
rows[i] = rows[i][:-len("Còn: năm brief đóng băng chưa đo ở trạng thái tắt bộ nhớ đệm.")] + (f"Đo đủ ở lượt 23:01 (năm brief đóng băng, {f_cold['attempts']} lượt gọi), nên cả tám brief có số ở hai trạng thái, mỗi trạng thái 24 lần chạy và 72 lượt gọi: {eight}; "
    f"{cold_all['needs_edit']}/{cold_all['completed']} bản phải sửa; lỗi lặp {cold_all['repeated_issues']} so với {default_all['repeated_issues']}; {num(cold_all['tokens_in'])} token vào, {num(cold_all['tokens_out'])} token ra; "
    f"mỗi lượt gọi trung bình {cold_mean} giây so với {default_mean}. Phần đo không phụ thuộc chủ dự án đã xong; hạng mục chờ chủ dự án.")
i = one(rows, "**M2 · Năng lực AI: đo thật và quyết định model.**")
old_order = "`AD-35` (đang làm; `AD-48` đã đóng ở lượt 21:45; `AD-49` và `AD-50` chờ chủ dự án; `AD-51` mở) → `AD-36`."
assert old_order in rows[i]
rows[i] = rows[i].replace(old_order, "`AD-35` (đã đo đủ tám brief ở hai trạng thái máy chủ, chờ chủ dự án; `AD-48` đã đóng ở lượt 21:45; `AD-49` và `AD-50` chờ chủ dự án; `AD-51` mở) → `AD-36`.")
i = one(rows, "Đã có bằng chứng: plan v1 → brief → manifest")
old_tail = "Chưa có: số của hai nhóm người `service` và `inhouse` ở bộ holdout (AD-49); số của năm brief đóng băng ở trạng thái tắt bộ nhớ đệm (bước kế của AD-35); điểm của người làm Marketing."
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)] + (f"Benchmark ở trạng thái tắt bộ nhớ đệm prompt cho cả tám brief (AD-35, lượt 23:01, `$W/evidence/AD-35/cold/benchmark.json`): 8/8 brief trả về y hệt, {cold_all['needs_edit']}/{cold_all['completed']} bản phải sửa. "
                                      "Chưa có: số của hai nhóm người `service` và `inhouse` ở bộ holdout (AD-49); điểm của người làm Marketing.")
i = one(rows, "| Mô hình ghim không tất định:")
assert rows[i].endswith("Còn mở: ứng dụng chạy ở trạng thái mặc định (AD-50); năm brief đóng băng chưa đo ở trạng thái tắt bộ nhớ đệm; cơ chế số học chưa đo |")
rows[i] = rows[i][:-len("Còn mở: ứng dụng chạy ở trạng thái mặc định (AD-50); năm brief đóng băng chưa đo ở trạng thái tắt bộ nhớ đệm; cơ chế số học chưa đo |")] + (
    f"Đo đủ ở lượt 23:01: cả tám brief, trạng thái tắt bộ nhớ đệm cho một đầu ra mỗi vai ở 8/8 brief, trạng thái mặc định 2/8 brief trả về y hệt. "
    "Còn mở: ứng dụng chạy ở trạng thái mặc định nên một lần chạy cho một trong nhiều tài liệu khả thi (AD-50); cơ chế số học chưa đo |")
replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 52 hạng mục (AD-00 đến AD-51): DONE 11, OPEN 38, IN_PROGRESS 0, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |")
i = one(rows, "| Chất lượng đầu ra |")
body = rows[i].rstrip()
assert body.endswith("(trạng thái mặc định: contradiction 7, unresolved 41). Chưa có người chấm. |"), body[-90:]
rows[i] = body[:-len("Chưa có người chấm. |")].rstrip() + (f" Đủ tám brief ở trạng thái tắt bộ nhớ đệm (lượt 23:01, {cold_all['runs']} lần chạy): {cold_all['needs_edit']}/{cold_all['completed']} bản đầu phải sửa; "
                                           f"{cold_all['repeated_issues']} lỗi lặp ở ba trường ({default_all['repeated_issues']} ở trạng thái mặc định); kết quả rà dẫn chứng: verified {outcome(cold_all, 'verified')}, editorial {outcome(cold_all, 'editorial')}, "
                                           f"unresolved {outcome(cold_all, 'unresolved')}, needs_correction {outcome(cold_all, 'needs_correction')}, contradiction {outcome(cold_all, 'contradiction')} (trạng thái mặc định: verified {outcome(default_all, 'verified')}, "
                                           f"editorial {outcome(default_all, 'editorial')}, unresolved {outcome(default_all, 'unresolved')}, needs_correction {outcome(default_all, 'needs_correction')}, contradiction {outcome(default_all, 'contradiction')}). Chưa có người chấm. |")
i = one(rows, "| Chi phí AI |")
base = rows[i].rstrip()
assert base.endswith(f"số khối `prompt eval time` trước và sau lượt là 162 và 192. Phí nhà cung cấp 0 |"), base[-90:]
rows[i] = base[:-len("Phí nhà cung cấp 0 |")].rstrip() + (f" Lượt 23:01 (AD-35): {after - before} lượt gọi qua hành trình đo ở trạng thái tắt bộ nhớ đệm prompt, {num(f_cold['tokens_in'])} token vào, {num(f_cold['tokens_out'])} token ra; "
                                                         f"số khối `prompt eval time` trước và sau lượt là {before} và {after}. Phí nhà cung cấp 0 |")
replace_row(rows, "| Kế tiếp |",
            "| Kế tiếp | Review quản trị 8 lượt ở đầu lượt kế, rồi AD-36. Chờ chủ dự án: AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
for line in rows:  # the dry run does not reach save(), so the row shape is checked here
    assert not line.startswith("|") or line.endswith("|"), line[:90]
assert sum(1 for line in rows if re.match(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", line)) == 52
preview = [f"LEDGER new or changed lines ({sum(1 for line in rows if line not in set(text.split(eol)))})", ""]
preview += [line for line in rows if line not in set(text.split(eol))]
preview += ["", "ARCHIVE new lines", ""]
if not DRY:
    save(REPO, LEDGER, eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load(REPO, ARCHIVE)
eol = eol_of(archive)
rows = archive.split(eol)
header = one(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 23:01 đến {AT} | AD-35 | Tiếp tục AD-35 ở L3: đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm prompt của máy chủ, mỗi brief ba lần. Trước khi gọi, phiếu ghi dự kiến 45 lượt trong hạn mức 48; máy chủ còn cùng bản build. "
    f"{f_cold['attempts']} lượt gọi, 0 lỗi, máy chủ báo dùng lại 0 token ở mọi lượt: năm brief đều một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt. Gộp tám brief, mỗi trạng thái 24 lần chạy và 72 lượt gọi: {eight}. "
    f"{cold_all['needs_edit']}/{cold_all['completed']} bản phải sửa ở cả hai trạng thái; lỗi lặp {cold_all['repeated_issues']} so với {default_all['repeated_issues']}; token vào/ra {num(cold_all['tokens_in'])}/{num(cold_all['tokens_out'])} so với "
    f"{num(default_all['tokens_in'])}/{num(default_all['tokens_out'])}; mỗi lượt gọi trung bình {cold_mean} giây so với {default_mean}. Đầu ra tắt bộ nhớ đệm trùng lần chạy 1 của trạng thái mặc định ở {len(first_run) - len(differs)}/{len(first_run)} cặp brief × vai. "
    "Báo cáo thêm bảng năm brief và tổng tám brief ở mục 4. AD-35 chuyển sang `BLOCKED-OWNER`: phần không phụ thuộc chủ dự án đã xong; còn AD-49 và xác nhận cách đọc câu cổng. Không đổi mã, `app/`, `migrations/`, container, trọng số; fingerprint vẫn APPROVED. | "
    f"Phiếu `{OPENING}`; tài liệu `{CODE}`; phần ghi sổ ở commit của dòng này | "
    f"Bộ mặc định không chạy lại vì không có tệp mã nào khác cây đã đo sàn `{FLOOR_TREE}` (sàn `{floor}`, `$W/logs/AD-35b-default.log`). Hành trình đo ở trạng thái tắt bộ nhớ đệm cho năm brief đóng băng: `{journey}` (`$W/logs/AD-35c-cold-frozen.log`); "
    f"bằng chứng `$W/evidence/AD-35/cold/` (`run-v2-*.json`, `summary-v2-*.json`, `benchmark.json` gộp tám brief, `comparison.json`). So hai trạng thái: `$W/logs/AD-35c-compare.log` | Review quản trị 8 lượt ở đầu lượt kế, rồi AD-36; "
    "chờ chủ dự án: AD-49, AD-50, AD-51, AD-35 (hai brief, cách đọc câu cổng) |")]
header_b = one(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    "| 2026-12-11 | AD-35 chuyển sang `BLOCKED-OWNER`: phần đo không phụ thuộc chủ dự án đã xong (tám brief đo được ở cả hai trạng thái máy chủ, báo cáo có số của cả hai); còn hai brief (AD-49) và xác nhận cách đọc câu cổng. "
    "Lượt kế bắt đầu bằng review quản trị 8 lượt, rồi AD-36 dùng số đo đã có | "
    f"Đo đủ năm brief đóng băng ở trạng thái tắt bộ nhớ đệm: cả tám brief một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt (trạng thái mặc định 5/8 và 2/8). Hai tiêu chí còn lại của phiếu cần quyết định của chủ dự án | "
    "Giữ `IN_PROGRESS` (không còn việc nào của vòng tự động trong phạm vi phiếu); đánh `DONE` (hai tiêu chí chưa đạt); làm tiếp AD-36 trước review (quy tắc: sau 8 lượt có tiến triển thì lượt kế bắt đầu bằng review) | "
    "Ứng dụng chạy ở trạng thái mặc định, nên sản phẩm cho một trong nhiều tài liệu khả thi; hai nhóm người chưa có số; cách đọc câu cổng chưa được xác nhận | "
    "Vòng tự động, lượt 23:01; chủ dự án có thể bác |",
]
header_d = one(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
rows[header_d + 2:header_d + 2] = [
    f"| Năm brief đóng băng của benchmark ở trạng thái tắt bộ nhớ đệm prompt, ba lần mỗi brief (`$W/evidence/AD-35/cold/comparison.json`) | {f_cold['attempts']} lượt gọi, 0 lỗi, máy chủ báo dùng lại 0 token ở mọi lượt; 5/5 brief một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt "
    f"(trạng thái mặc định {f_default['briefs_with_one_input_version']}/5 và {f_default['briefs_with_identical_returns']}/5). Token vào/ra {num(f_cold['tokens_in'])}/{num(f_cold['tokens_out'])} so với {num(f_default['tokens_in'])}/{num(f_default['tokens_out'])} ở trạng thái mặc định; "
    f"mỗi lượt gọi {rng(f_cold['seconds_per_call'])} giây so với {rng(f_default['seconds_per_call'])} giây |",
    f"| Cả tám brief đo được của benchmark, hai trạng thái máy chủ (`$W/evidence/AD-35/cold/benchmark.json`) | Mỗi trạng thái 24 lần chạy, 72 lượt gọi, 0 lỗi. Trạng thái mặc định: {default_all['briefs_with_one_input_version']}/8 brief một phiên bản đầu vào ở cả ba vai, "
    f"{default_all['briefs_with_identical_returns']}/8 brief trả về y hệt. Trạng thái tắt bộ nhớ đệm: {cold_all['briefs_with_one_input_version']}/8 và {cold_all['briefs_with_identical_returns']}/8. Bản phải sửa {cold_all['needs_edit']}/{cold_all['completed']} ở cả hai; lỗi lặp "
    f"{default_all['repeated_issues']} so với {cold_all['repeated_issues']}; rà dẫn chứng: mâu thuẫn {outcome(default_all, 'contradiction')} so với {outcome(cold_all, 'contradiction')}, chưa giải quyết {outcome(default_all, 'unresolved')} so với {outcome(cold_all, 'unresolved')}. "
    f"Mỗi lượt gọi trung bình {default_mean} giây so với {cold_mean}; mỗi lần chạy trung bình {sec(default_all['seconds_per_run']['mean'])} so với {sec(cold_all['seconds_per_run']['mean'])} giây |",
    f"| Hành trình đo `browser_strategy_benchmark.py` với `AMC_BENCHMARK_CACHE=off`, năm brief đóng băng | `{journey}`; mã thoát 0. Log `$W/logs/AD-35c-cold-frozen.log`. Bộ mặc định không chạy lại ở lượt này: không có tệp mã nào khác cây đã đo sàn `{FLOOR_TREE}` |",
]
if not DRY:
    save(REPO, ARCHIVE, eol.join(rows))
preview += [line for line in rows if line not in set(archive.split(eol))]
(Path(__file__).resolve().parent / "ad35c_close_preview.txt").write_text("\n".join(preview), encoding="utf-8")
print("dry run complete" if DRY else "written", "| preview lines:", len(preview), "| journey:", journey, "| calls:", after - before, "| floor:", floor, "| app", app_state)
