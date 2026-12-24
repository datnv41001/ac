"""Record the twelfth scheduled run in the ledger and archive. AD-46 stays IN_PROGRESS: the holdout re-measurement is still owed.

Usage: ad46_close.py <repo> <W> <code commit short> <opening commit short> <AT> [--dry]
Run after the code commit and the default suite; the tree is then clean.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import append_to_row, edit_cells, eol_of, git, load, num, one, replace_row, save, summary_of  # noqa: E402

REPO, W, CODE, OPENING, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
DRY = "--dry" in sys.argv[6:]
LOGS, EVIDENCE = W / "logs", W / "evidence" / "AD-46"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
TEST = "tests/test_c3_fact_order.py"


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


# --- facts ------------------------------------------------------------------------------------
assert git(REPO, "rev-parse", "HEAD").strip().startswith(CODE) and git(REPO, "rev-parse", "HEAD~1").strip().startswith(OPENING)
assert sorted(git(REPO, "show", "--name-only", "--format=", "HEAD").split()) == sorted([
    "app/business_knowledge.py", "app/c3_evidence_review.py", "app/c3_projection.py", "migrations/registry-runtime.lock.json", TEST])
assert not git(REPO, "status", "--short").strip()
assert "All checks passed!" in log("AD-46-ruff.log")
red, red_secs = summary_of(log("AD-46-red.log"))
green, green_secs = summary_of(log("AD-46-green.log"))
pg, pg_secs = summary_of(log("AD-46-target-pg.log"))
assert red.startswith("3 failed, 1 passed") and green.startswith("4 passed") and pg.startswith("6 passed"), (red, green, pg)
journey = log("AD-46-journey.log")
journey_summary, journey_secs = summary_of(journey)
assert journey_summary.startswith("1 passed") and f"tree {CODE} uncommitted=0" in journey.split("\n")[0]
after_summary = json.loads((EVIDENCE / "summary-1-3.json").read_text(encoding="utf-8"))
before_summary = json.loads((W / "evidence" / "AD-25" / "summary.json").read_text(encoding="utf-8"))
new, old = after_summary["agreement"], before_summary["agreement"]
assert set(new["input_versions"].values()) == {1} and set(new["request_versions"].values()) == {1} and new["same_input_in_every_run"] and new["identical_returns"]
assert old["input_versions"] == {"c3_skills_director": 1, "c3_skills_research": 2, "c3_skills_strategy": 2} and not old["same_input_in_every_run"]
assert max(new["distinct_values"].values()) == 1 and len(new["distinct_values"]) == 14
assert after_summary["completed"] == 3 and after_summary["failed_attempts"] == 0
before, after = log("AD-46-model-before.txt").strip(), log("AD-46-model-after.txt").strip()
calls = int(after) - int(before)
assert calls == after_summary["attempts"] == 9 and int(before) == 51  # the budget of the brief is nine calls
legacy = json.loads((EVIDENCE / "legacy-manifests.json").read_text(encoding="utf-8"))
assert not legacy["problems"] and legacy["manifests"] == legacy["chain_pairs_fact_with_claim_of_same_wording"]
assert legacy["legacy"] == legacy["legacy_numbered_by_revision_id"] and legacy["current"] == legacy["current_numbered_as_listed"]
default = log("AD-46-default.log")
assert f"tree {CODE} uncommitted=0" in default.split("\n")[0], default.split("\n")[0]
floor, floor_secs = summary_of(default)
assert int(re.search(r"pytest exit=(\d+)", default).group(1)) == 0
d_passed, d_skipped = int(re.search(r"(\d+) passed", floor).group(1)), int(re.search(r"(\d+) skipped", floor).group(1))
found = re.search(r"(\d+) subtests passed", floor)
d_subtests = int(found.group(1)) if found else 0
assert (d_passed, d_skipped) == (625, 337) and " failed" not in floor and " xfail" not in floor, floor  # 621 + 4 new, 335 + the PostgreSQL arm of 2 new
floor_result = (f"{num(d_passed + d_skipped)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt "
                f"({floor_secs.replace('.', ',')} s)")
lock_now = json.loads((REPO / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
lock_before = json.loads(git(REPO, "show", f"{OPENING}:migrations/registry-runtime.lock.json"))["fingerprints"]
added = [key for key in lock_now if key not in lock_before]
assert len(added) == 1 and len(lock_now) == len(lock_before) + 1
fingerprint = added[0]
auto = log("AD-46-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
app_state = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()
checked = datetime.fromtimestamp((LOGS / "AD-46-automation-check.log").stat().st_mtime).strftime("%H:%M")
tally = (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines()
folded = int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip())
assert len(tally) == folded, (len(tally), folded)
tokens_in, tokens_out = after_summary["tokens"]["in"], after_summary["tokens"]["out"]
per_run = after_summary["tokens"]["per_run"]
per_call = after_summary["latency_s"]["per_call"]
review = after_summary["review"]
changed_fields = sorted(key for key, count in old["distinct_values"].items() if count > 1)
assert len(changed_fields) == 5, changed_fields

# --- ledger -----------------------------------------------------------------------------------
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-46` (IN_PROGRESS, quyết định và sửa xong ở lượt 20:26, còn một cổng): dữ kiện trong manifest được đánh số theo thứ tự người gọi liệt kê, không theo mã hiệu revision "
    f"(commit `{CODE}`). Đo lại ba lần chạy: mỗi vai chỉ còn một phiên bản đầu vào, mô hình trả về y hệt. Còn nợ: đo lại trên bộ holdout, làm ở bước đầu của AD-35 |")
i = one(rows, "| Milestone |")
old_tail = "Kế tiếp `AD-46` → `AD-35` → `AD-36` (mục 9)"
assert old_tail in rows[i]
rows[i] = rows[i].replace(old_tail, f"`AD-46` đã quyết và sửa ở lượt 20:26 (đánh số theo thứ tự liệt kê; còn cổng đo trên bộ holdout). Kế tiếp `AD-35` → `AD-36` (mục 9)")
i = one(rows, "| Việc kế |")
assert rows[i].startswith("| Việc kế | AD-46:") and "Kế thừa:" in rows[i]
rows[i] = ("| Việc kế | AD-35: lập phiếu 15 trường có ngân sách mô hình. Bước đầu của AD-35 là cổng còn nợ của AD-46: chạy ba brief WF-03 của bộ holdout qua đường chạy có mô hình, mỗi brief ba lần "
           "(tối đa 27 lượt gọi), kiểm mỗi vai chỉ một phiên bản đầu vào và nhãn F theo thứ tự brief; đạt thì đóng AD-46 rồi mới ghi số benchmark. Rồi benchmark theo đề xuất ở mục 4 của "
           "`docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`. Sau AD-35: AD-36. " + rows[i][rows[i].index("Kế thừa:"):])
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 20:26 đến {AT}: AD-46 tiếp tục, còn một cổng. Quyết định: dữ kiện được đánh số theo thứ tự người gọi liệt kê trong `claims` (thứ tự brief), không theo mã hiệu revision. "
    f"Sửa `resolved()` của `app/business_knowledge.py` giữ thứ tự được truyền; `app/c3_projection.py` ghi khóa `claim_order` bằng `listed` vào manifest mới và đọc manifest cũ (không có khóa) theo thứ tự mã hiệu như lúc tạo; "
    f"`chain()` của `app/c3_evidence_review.py` và `provenance()` ghép nhãn F với dữ kiện theo khóa đó; bản xem trước kiến thức vẫn sắp theo mã hiệu nên digest không đổi. Phép thử mới `{TEST}`: "
    f"`{red}` với mã cũ (`$W/logs/AD-46-red.log`), `{green}` với mã mới, `{pg}` trên PostgreSQL lab. Đo lại bằng hành trình ổn định, ba lần chạy trên cây đúng bằng commit mã `{CODE}`: "
    f"trước đây research và strategy có hai phiên bản đầu vào và năm trường đổi giá trị; nay cả ba vai một phiên bản, mô hình trả về y hệt ở cả 14 trường; {calls} lượt gọi, 0 lỗi; "
    f"{num(tokens_in)} token vào, {num(tokens_out)} token ra. Manifest trong lab: {legacy['legacy']} manifest tạo trước khi sửa đều được đọc đúng theo thứ tự mã hiệu, `chain()` ghép đúng "
    f"{legacy['chain_pairs_fact_with_claim_of_same_wording']}/{legacy['manifests']} manifest. Bộ mặc định trên cây đúng bằng commit mã: {floor_result}. Chất lượng đầu ra không đổi: 3/3 bản đầu vẫn phải sửa. "
    f"Còn nợ: chưa đo lại trên bộ holdout; `recheck` của manifest cũ mới kiểm ở mức hàm. Không đổi tệp đóng băng; fingerprint runtime ghi lại, `APPROVED`. "
    f"Lịch: ứng dụng vẫn báo tạm dừng nhưng lượt này vẫn được kích hoạt và làm việc tới nơi. Commit phiếu `{OPENING}`, commit mã `{CODE}`, cộng commit ghi sổ |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {checked}). Ứng dụng vẫn báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}` (từ 19:25), "
    "nhưng lượt định kỳ 20:26 vẫn được kích hoạt và làm việc tới nơi; vòng tự động không tự tạm dừng. Chủ dự án nên kiểm tra trên trang Automations vì trạng thái hiển thị chưa khớp với thực tế. "
    "Mười hai lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 kế tiếp sau bốn lượt có tiến triển nữa |")
i = one(rows, "| Sàn test |")
row = rows[i]
a, b = row.index("Cùng bộ có nhánh PostgreSQL"), row.index("Lượt 19:58 (AD-34) chỉ thêm")
middle = row[a:b].rstrip()
assert "AMC-TEST-SKIP-INVENTORY.md" in middle and "lược đồ 27" in middle, middle[-60:]
rows[i] = ("| Sàn test | " + f"Mặc định (SQLite), đo ở lượt 20:26 trên cây đúng bằng commit mã `{CODE}`: {floor_result}. So với sàn cũ (621 đạt, 335 bỏ qua): thêm sáu phép thử của `{TEST}`, "
           f"trong đó hai phép nhánh PostgreSQL bị bỏ qua trên SQLite (đã đạt trên lab: `{pg}`). " + middle +
           f". Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi ba tệp `app/` của AD-46, nên số đo của lượt 15:53 chưa phản ánh thay đổi này |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 12 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 12 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 4 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 12 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc ",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: AD-35 theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-35`. Bắt đầu bằng: đọc tài liệu "
    "`docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md` (mục 3 và mục 4), dòng AD-46 ở mục 7 và cách dựng fixture `c3_fixtures.prepared(case=...)` cùng công cụ có sẵn "
    "`tests/evaluation/c3/candidate_fixture.py`; lập phiếu 15 trường có ngân sách mô hình. Bước đầu là cổng còn nợ của AD-46: đưa ít nhất ba brief WF-03 của bộ holdout "
    "`tests/evaluation/c3/holdout-v1.json` vào đường chạy có mô hình (mỗi brief hai dữ kiện: một mô tả, một giá), mỗi brief ba lần, tối đa 27 lượt gọi; kiểm mỗi vai chỉ một phiên bản đầu vào "
    "và nhãn F theo thứ tự brief; đạt thì đóng AD-46 rồi mới ghi số benchmark. Đường chạy hiện có (hành trình ổn định) dùng fixture Hà Nội, chưa nhận brief holdout. AD-46 để `IN_PROGRESS` cho tới khi cổng đó đạt. "
    "Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. Bài học cần giữ: (1) bộ mặc định không thấy chính sách PostgreSQL; "
    "(2) cột JSON của ORM nhận `None` thành JSON null; (3) một phép thử chạy mã cũ có thể đỏ vì nhiều lớp; (4) không kết thúc lượt khi còn việc nợ; (5) script ghi sổ dùng thư viện chung ở ngoài repo; "
    "(6) khi đo độ ổn định, băm cả phần đầu vào; (7) công cụ gọi PowerShell nên đọc byte rồi tự giải mã; (8) không dùng `stash` hay `reset` để kiểm lại RED; (9) số của trợ lý khảo sát phải kiểm lại bằng script; "
    "(10) phép thử về thứ tự không được giả định thứ tự mã hiệu ngẫu nhiên: liệt kê ngược thứ tự sắp để mã cũ lỗi một cách chắc chắn; (11) nối câu vào dòng sổ phải chấm câu trước đó; "
    "(12) interpreter ghim không có `psycopg2`; kết nối PostgreSQL ngoài ứng dụng dùng `psycopg` như `scripts/provenance_chain.py`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. "
    "Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
replace_row(rows, "| AD-46 |",
    f"| AD-46 | 5 · Thứ tự dữ kiện trong snapshot đã duyệt theo mã hiệu revision (`sorted(claims)` ở `app/business_knowledge.py`), không theo thứ tự trong brief; cùng một nội dung brief cho hai cách đánh số F1, F2 và hai đầu vào mô hình khác nhau. "
    f"Đã quyết và sửa ở lượt 20:26 (commit `{CODE}`): manifest mới đánh số theo thứ tự liệt kê và ghi khóa `claim_order`; manifest cũ đọc theo thứ tự mã hiệu như lúc tạo; phép thử `{TEST}` thuộc bộ mặc định | "
    f"Có quyết định về thứ tự dữ kiện kèm phép thử; nếu đổi thứ tự thì đo lại trên bộ holdout trước khi ghi nhận. Tiến độ: quyết định và phép thử đã có (đỏ với mã cũ, xanh với mã mới, trên SQLite và PostgreSQL lab); "
    f"đo lại ba lần chạy: mỗi vai một phiên bản đầu vào, mô hình trả về y hệt. Còn: đo lại trên bộ holdout và phép thử đầu cuối cho `recheck` của manifest cũ | IN_PROGRESS |")
edit_cells(rows, "| Cùng một nội dung brief cho hai đầu vào mô hình:", 4,
           c4="Đã sửa cách đánh số ở AD-46 (lượt 20:26): manifest mới đánh số dữ kiện theo thứ tự liệt kê, manifest cũ đọc theo thứ tự lúc tạo. Đo lại ba lần chạy: mỗi vai một phiên bản đầu vào, mô hình trả về y hệt. "
              "Còn: đo lại trên bộ holdout (bước đầu của AD-35)")
# --- brief in section 8: the item is still open, so the brief stays and records the progress
brief_start = one(rows, "### AD-46 · Thứ tự dữ kiện trong snapshot đã duyệt")
brief_end = one(rows, "## 9. Milestone hiện tại và tiêu chí")
for index in range(brief_start, brief_end):
    line = rows[index]
    if line.startswith("| 6. Scope |"):
        rows[index] = line.rstrip(" |") + f" Phần mã đã xong ở commit `{CODE}`. |"
    elif line.startswith("| 9. Technical constraints |"):
        rows[index] = line.rstrip(" |") + f" Đã dùng {calls} lượt gọi, đúng hạn mức. |"
    elif line.startswith("| 10. Acceptance criteria |"):
        rows[index] = line.rstrip(" |") + (f" Tiến độ ở lượt 20:26: đạt ba tiêu chí (đỏ với mã cũ, xanh với mã mới trên SQLite và PostgreSQL; hành trình ba lần cho mỗi vai một phiên bản đầu vào; bộ mặc định không dưới sàn). "
                                            f"Chưa đạt: phép thử đầu cuối cho `recheck` của manifest cũ (mới có kiểm ở mức hàm và `{legacy['legacy']}` manifest cũ qua `chain()`); "
                                            "đo lại trên bộ holdout theo dòng hạng mục ở mục 7 chưa làm. |")
    elif line.startswith("| 14. Required evidence |"):
        rows[index] = line.rstrip(" |") + (" Thêm: `$W/evidence/AD-46/legacy-manifests.json`; `$W/logs/AD-46-red.log`, `AD-46-green.log`, `AD-46-target-pg.log`, `AD-46-journey.log`, `AD-46-default.log`, `AD-46-legacy.log`. |")
    elif line.startswith("| 15. Stop, rollback, handoff |"):
        rows[index] = line.rstrip(" |") + " Bàn giao: cổng đo trên bộ holdout làm ở bước đầu của AD-35. |"
i = one(rows, "- AD-46: thứ tự dữ kiện trong snapshot đã duyệt")
rows[i] = rows[i].rstrip() + (f" Đã quyết và sửa ở lượt định kỳ 20:26 ngày 11/12/2026, mức L3 trong lab: manifest mới đánh số theo thứ tự liệt kê; đo lại ba lần chạy, mỗi vai một phiên bản đầu vào và mô hình trả về y hệt. "
                              "Còn cổng: đo lại trên bộ holdout trước khi ghi số benchmark.")
replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 48 hạng mục (AD-00 đến AD-47): DONE 9, OPEN 38, IN_PROGRESS 1 (AD-46), BLOCKED 0 |")
replace_row(rows, "| Kiểm thử |",
    f"| Kiểm thử | Mặc định {num(d_passed + d_skipped)} phép thử trên SQLite: {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail. Cùng bộ có nhánh PostgreSQL, lược đồ 27 (lượt 15:53, cây mã `00813faf`): "
    f"944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua; bộ đầy đủ này chưa chạy lại sau khi AD-46 đổi ba tệp `app/`, chỉ phép thử nhắm tới chạy trên lab (`{pg}`). Cả {num(d_skipped)} phép bỏ qua cần PostgreSQL. "
    "Phân loại ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md). Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |")
i = one(rows, "| Chất lượng đầu ra |")
glued = "đề xuất tất định trước khi QA Bảng 21 tiêu chí"
assert glued in rows[i]
rows[i] = rows[i].replace(glued, "đề xuất tất định trước khi QA. Bảng 21 tiêu chí")
append_to_row(rows, "| Chất lượng đầu ra |",
              f"Đo lại sau khi sửa cách đánh số dữ kiện (AD-46, lượt 20:26, ba lần chạy): 3/3 bản đầu phải sửa, mỗi bản một lỗi lặp trường và sáu câu bằng chứng chờ giải quyết; sửa thứ tự làm đầu ra tái lập được chứ không làm đầu ra tốt hơn")
append_to_row(rows, "| Chi phí AI |",
              f"Lượt 20:26 (AD-46): ba run, {calls} lượt gọi trên mô hình ghim, {num(tokens_in)} token vào, {num(tokens_out)} token ra; số khối `prompt eval time` trước và sau lượt là {before} và {after}. "
              "Phí nhà cung cấp 0")
replace_row(rows, "| Kế tiếp |",
            "| Kế tiếp | AD-35 (phiếu có ngân sách mô hình; bước đầu là cổng đo trên bộ holdout còn nợ của AD-46), rồi benchmark theo đề xuất ở mục 4 của `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`, rồi AD-36. "
            "Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
for line in rows:  # the dry run does not reach save(), so the row shape is checked here
    assert not line.startswith("|") or line.endswith("|"), line[:90]
if not DRY:
    save(REPO, LEDGER, eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load(REPO, ARCHIVE)
eol = eol_of(archive)
rows = archive.split(eol)
header = one(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 20:26 đến {AT} | AD-46 | AD-46 tiếp tục, còn một cổng. Quyết định: dữ kiện được đánh số theo thứ tự người gọi liệt kê trong `claims`, không theo mã hiệu revision. Sửa `resolved()` giữ thứ tự được truyền; "
    f"manifest mới ghi khóa `claim_order` bằng `listed`; manifest cũ đọc theo thứ tự mã hiệu như lúc tạo; `chain()` và `provenance()` ghép nhãn F theo khóa đó; bản xem trước kiến thức vẫn sắp theo mã hiệu nên digest không đổi. "
    f"Đo lại: trước đây research và strategy có hai phiên bản đầu vào và năm trường đổi giá trị ({', '.join(key.split('.')[1] for key in changed_fields)}); sau sửa, ba lần chạy cho mỗi vai một phiên bản, mô hình trả về y hệt ở 14 trường. "
    f"{calls} lượt gọi (đúng ngân sách phiếu), {num(tokens_in)} token vào, {num(tokens_out)} token ra. Chất lượng đầu ra không đổi: 3/3 bản đầu phải sửa. Còn nợ: đo lại trên bộ holdout; phép thử đầu cuối cho `recheck` của manifest cũ. "
    f"Không đổi tệp đóng băng; fingerprint runtime ghi lại. Một sai sót của chính lượt: lần RED đầu, phép thử thứ tự vô tình đạt với mã cũ vì giả định thứ tự mã hiệu; đã sửa phép thử rồi ghi lại RED. | Mã `{CODE}` (ba tệp `app/`, khóa runtime, một tệp phép thử); "
    f"phiếu `{OPENING}`; phần ghi sổ ở commit của dòng này | ruff sạch (`$W/logs/AD-46-ruff.log`). Phép thử mới: `{red}` với mã cũ, `{green}` với mã mới, `{pg}` trên PostgreSQL lab. Hành trình ổn định `{journey_summary}` trên cây đúng bằng commit mã "
    f"(`$W/logs/AD-46-journey.log`; `$W/evidence/AD-46/summary-1-3.json`). Manifest trong lab: {legacy['manifests']} manifest có dữ kiện, {legacy['legacy']} manifest cũ đọc đúng, `chain()` ghép đúng "
    f"{legacy['chain_pairs_fact_with_claim_of_same_wording']}/{legacy['manifests']} (`$W/evidence/AD-46/legacy-manifests.json`). Bộ mặc định `{floor}`, mã thoát 0 (`$W/logs/AD-46-default.log`) | "
    "AD-35 (phiếu có ngân sách mô hình; bước đầu là cổng đo trên bộ holdout của AD-46), rồi AD-36 |")]
header_b = one(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    "| 2026-12-11 | Đánh số dữ kiện của manifest theo thứ tự người gọi liệt kê trong `claims`; manifest cũ (không có khóa `claim_order`) đọc theo thứ tự mã hiệu như lúc tạo; bản xem trước kiến thức giữ cách sắp cũ | "
    "Mã hiệu revision là UUID ngẫu nhiên nên cùng một nội dung brief cho hai cách đánh số và hai đầu vào mô hình (đo ở AD-25); thứ tự liệt kê là thứ tự brief, có nghĩa với người đọc; manifest cũ đã lưu phải đọc đúng nốt, "
    "nếu không `chain()` ghép sai dữ kiện với nhãn F | Giữ sắp theo mã hiệu (đầu vào không tái lập được); sắp theo thời gian tạo (nhiều dữ kiện tạo cùng lúc vẫn phải dựa vào mã hiệu); sắp theo nội dung (tái lập được nhưng trái thứ tự brief); "
    "đổi cả manifest cũ sang thứ tự mới (manifest đang chờ kiểm lại sẽ bị từ chối sau nâng cấp) | Chưa đo trên bộ holdout; `recheck` của manifest cũ mới kiểm ở mức hàm; người gọi liệt kê sai thứ tự thì nhãn F theo đúng thứ tự đó | "
    "Vòng tự động, lượt 20:26; chủ dự án có thể bác |",
]
header_d = one(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
rows[header_d + 2:header_d + 2] = [
    f"| `{TEST}` với mã cũ và với mã sửa | Mã cũ: `{red}` ({red_secs.replace('.', ',')} s). Mã sửa: `{green}` ({green_secs.replace('.', ',')} s). Trên PostgreSQL lab: `{pg}` ({pg_secs.replace('.', ',')} s) |",
    f"| Hành trình ổn định WF-03 trước và sau khi sửa cách đánh số, mô hình ghim (`$W/evidence/AD-25/summary.json`, `$W/evidence/AD-46/summary-1-3.json`) | Trước (năm lần chạy): đầu vào của director 1 phiên bản, research 2, strategy 2; "
    f"mô hình trả về khác nhau, năm trường có hai giá trị. Sau (ba lần chạy trên cây `{CODE}`): mỗi vai 1 phiên bản đầu vào và 1 phiên bản yêu cầu; đầu vào giống nhau ở mọi lần; mô hình trả về y hệt; 14 trường mỗi trường một giá trị; "
    f"mỗi lần chạy {per_run[0]['in']} token vào, {per_run[0]['out']} token ra; mỗi lượt gọi chậm nhất {per_call['max']} s, trung bình {per_call['mean']} s; 3/3 bản đầu phải sửa; kết quả rà soát: editorial {review['findings_by_outcome']['editorial']}, "
    f"unresolved {review['findings_by_outcome']['unresolved']}, verified {review['findings_by_outcome']['verified']} |",
    f"| Manifest đã lưu trong cơ sở dữ liệu lab, đọc ở lượt 20:26 bằng `$W/tmp/ad46_legacy.py`, chỉ đọc (`$W/evidence/AD-46/legacy-manifests.json`) | {legacy['manifests']} manifest có dữ kiện: {legacy['legacy']} manifest tạo trước khi sửa, "
    f"tất cả được đánh số theo mã hiệu đúng như quy tắc đọc lại; {legacy['current']} manifest mới đánh số theo thứ tự liệt kê; `chain()` ghép đúng {legacy['chain_pairs_fact_with_claim_of_same_wording']}/{legacy['manifests']}; 0 vấn đề |",
    f"| Bộ mặc định (SQLite) trên cây đúng bằng commit mã `{CODE}` | {floor_result}; `{floor}`; mã thoát 0. Log `$W/logs/AD-46-default.log` |",
]
header_f = one(rows, "| Lần | Commit | Interpreter | Fingerprint | Lý do |")
assert rows[header_f + 1].startswith("|---")
assert rows[header_f + 2].startswith("| 5 |")
rows[header_f + 2:header_f + 2] = [
    f"| 6 | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | cpython-3.12.16 | `{fingerprint}` | Dữ kiện của manifest đánh số theo thứ tự liệt kê; manifest ghi `claim_order` |",
]
if not DRY:
    save(REPO, ARCHIVE, eol.join(rows))
print("dry run complete" if DRY else "written", "| red:", red, "| green:", green, "| pg:", pg, "| journey:", journey_summary, "| calls:", calls,
      "| floor:", floor, "| legacy:", {k: v for k, v in legacy.items() if k != "problems"}, "| fingerprint added:", len(added), "| app", app_state)
