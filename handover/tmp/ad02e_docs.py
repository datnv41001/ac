"""Record the fifth scheduled run (AD-02 closed) in the ledger and the archive. Every number comes from files or Git.

Usage: ad02e_docs.py <W> <AT>
Run after the code commit: HEAD is the code commit, HEAD~1 the previous ledger commit.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

W, AT = Path(sys.argv[1]), sys.argv[2]
REPO = W / "main"
EVIDENCE = W / "evidence" / "AD-02"
FINAL = EVIDENCE / "run6d-2026-12-11T1344"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True, encoding="utf-8").stdout


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def result(name):
    found = re.findall(r"(\d+) (passed|failed)[^\n]*?in ([\d.]+)s", log(name))
    return found[-1] if found else None


def num(value):
    return f"{int(value):,}".replace(",", " ")


def seconds(value):
    return value.replace(".", ",")


def load(name):
    with open(REPO / "docs" / name, newline="") as handle:
        return handle.read()


def save(name, text):
    for line in text.split("\n"):
        assert not line.startswith("|") or line.rstrip("\r").endswith("|"), line[:80]
    with open(REPO / "docs" / name, "w", newline="") as handle:
        handle.write(text)


def eol_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def row_index(rows, prefix):
    found = [i for i, line in enumerate(rows) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def replace_row(rows, prefix, new):
    rows[row_index(rows, prefix)] = new


code = git("rev-parse", "HEAD").strip()
code8 = code[:8]
previous = git("rev-parse", "HEAD~1").strip()[:8]
default = log("AD-02d-default-pytest.log")
match = re.search(r"(\d+) passed, (\d+) skipped, (\d+) subtests passed in ([\d.]+)s", default)
assert match and "pytest exit=0" in default, default[-300:]
passed, skipped, subtests, secs = match.groups()
assert "FAILED" not in default and " ERROR" not in default
collected = int(passed) + int(skipped)
# Runs that found this run's lock log one BUSY or BLOCKED line outside the repo; the lock holder folds them in.
tally, folded_path = W / "logs" / "run-tally.log", W / "logs" / "run-tally.folded"
folded = int(folded_path.read_text().strip()) if folded_path.exists() else 0
tally_lines = [line for line in tally.read_text().split("\n") if line.strip()] if tally.exists() else []
unfolded = tally_lines[folded:]
busy = [line for line in unfolded if " BUSY " in line or " BLOCKED " in line]
assert len(busy) == len(unfolded), unfolded
busy_times = ", ".join(line[11:16] for line in busy)
duration = f"{int(float(secs) // 60)}:{int(float(secs) % 60):02d}"
sqlite_line = [line for line in log("AD-02d-plan-context-sqlite.log").split("\n") if " skipped in " in line][-1]
plan_sqlite_skipped = re.search(r"(\d+) skipped", sqlite_line).group(1)
green = f"{result('AD-02-run6d-pytest.log')[0]} passed in {result('AD-02-run6d-pytest.log')[2]}s"
red_prev = result("AD-02-red-plan-pytest.log")
stuck, policy, tuples = result("AD-02-run6-pytest.log"), result("AD-02-run6b-pytest.log"), result("AD-02-run6c-pytest.log")
plan_pg, plan_sqlite = result("AD-02d-plan-context-pg.log"), result("AD-02d-plan-context-sqlite.log")
calls = [json.loads((EVIDENCE / run / "after-run.json").read_text(encoding="utf-8"))["attempts"]
         for run in ("run6b-2026-12-11T1338", "run6c-2026-12-11T1342", "run6d-2026-12-11T1344")]
tokens_in = sum(item.get("input_tokens") or 0 for run in calls for item in run)
tokens_out = sum(item.get("output_tokens") or 0 for run in calls for item in run)
plan = json.loads((FINAL / "plan-context.json").read_text(encoding="utf-8"))
page = json.loads((FINAL / "recipient-page.json").read_text(encoding="utf-8"))
shots = sorted((FINAL / "recipient").glob("*.png"))
assert plan["review"] == plan["expected"] and plan["opened"] == plan["expected"]
assert not page["page_errors"] and len(shots) == 12 and len(page["reads"]) == len(page["proofs"]) == 6
lock_now = set(json.loads(git("show", f"{code}:migrations/registry-runtime.lock.json"))["fingerprints"])
lock_before = set(json.loads(git("show", f"{previous}:migrations/registry-runtime.lock.json"))["fingerprints"])
added = [key for key in json.loads(git("show", f"{code}:migrations/registry-runtime.lock.json"))["fingerprints"] if key not in lock_before]
assert len(added) == 4 and set(added) == lock_now - lock_before, added
migrate = log("AD-02-lab-migrate-4.log")
assert "Migrations and releases are current." in migrate

# --- ledger -----------------------------------------------------------------------------------
ledger = load("AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)

replace_row(rows, "| Hạng mục đang làm |",
    "| Hạng mục đang làm | Không có hạng mục `IN_PROGRESS`. AD-02 đóng ở lượt 13:13 (DONE, L3 trong lab): bản chia sẻ và trang nhận mang khối «Kế hoạch đã duyệt» "
    "(id, revision, digest, mục tiêu, kết quả cần đạt, thời hạn), nên người nhận thấy v1 với thời hạn 14 ngày và lần về được tới bản đó |")
replace_row(rows, "| Việc kế |",
    "| Việc kế | AD-03: ghi bằng chứng truy nguồn vào tài liệu (mục 9). Lập phiếu 15 trường ở mục 8 trước khi sửa mã. Việc kế thừa từ AD-02, làm trong AD-03 hoặc "
    "lượt kế: phép thử âm ở cấp SQL cho chính sách `review_plan_context`; chạy bộ PostgreSQL đầy đủ và các kiểm tra nâng cấp `tests/check_*` với lược đồ 27 |")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 13:13 đến {AT}: AD-02, triển khai khối «Kế hoạch đã duyệt» (migration 027, `app/delivery.py`, `app/static/reviews.js`), "
    f"phép thử hành trình đạt ở ba khổ màn hình, thêm một phép thử bộ mặc định, đóng AD-02. Commit `{code8}`, cộng commit ghi sổ của lượt. Ba lần gọi mô hình |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc {AT}: lời gọi vẫn trùng khít với bản sao). Ba lượt định kỳ đầu có tiến triển đã điền đủ ba cột và kết luận ở lưu trữ phần F; "
    "năm lượt có tiến triển tính đến lượt này; review 8 lượt khi bộ đếm đạt 8 |")
replace_row(rows, "| Sàn test |",
    f"| Sàn test | Mặc định, đo tại `{code8}`: {num(collected)} phép thử thu thập, {num(passed)} đạt, {num(skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(subtests)} subtest đạt ({seconds(secs)} s). "
    "Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`; phép thử hành trình như `tests/browser_strategy_qa_share.py` phải chạy đích danh với lab (AD-38). "
    f"So với sàn cũ (601 đạt, 333 bỏ qua): phép thử mới `tests/test_review_plan_context.py` có hai nhánh, nhánh SQLite đạt và nhánh PostgreSQL chỉ chạy với lab nên bị bỏ qua "
    f"trong bộ mặc định; nhánh đó đã chạy đích danh trên lab: `{plan_pg[0]} passed in {plan_pg[2]}s`. "
    "Giữa commit của sàn và HEAD chỉ có commit tài liệu thì sàn vẫn mô tả HEAD (lưu trữ phần B). Từ lược đồ 27 ứng dụng chỉ khởi động trên đúng lược đồ đó; "
    "bộ PostgreSQL đầy đủ (907 đạt, 2 bỏ qua) đo trên cây `6ebd0e9` trước lược đồ 27 và chưa chạy lại. "
    "Phân loại phép thử bỏ qua ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 5 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 5 | Không |")
replace_row(rows, "| Lượt BUSY hoặc BLOCKED: không có khóa |", f"| Lượt BUSY hoặc BLOCKED: không có khóa | {len(busy)} | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 5 | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 5 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc 13:10 ngày 11/12/2026).**",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: mở AD-03 theo dòng ở mục 7 và mục 9; lập phiếu 15 trường ở mục 8 trước khi sửa mã. "
    "Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. "
    "Bài học của lượt 13:13, cần giữ: (1) sau khi đổi `app/` hay `migrations/`, chạy `auto_runtime_lock.py check` rồi `append --reason` TRƯỚC khi chạy phép thử có worker, "
    "phát hành release hoặc chia sẻ trên PostgreSQL; chưa ghi fingerprint thì adapter không nạp, bộ điều phối bỏ qua run và phép thử treo 300 giây; "
    "(2) một migration mới cần đủ bốn chỗ: tệp SQL, dòng trong `migrations/apply.py`, cổng phiên bản ở đầu `apply.py`, cổng khởi động trong `app/database.py`; "
    "(3) lấy khóa bằng đúng mã hạng mục, kiểm byte của mã; (4) chính sách có truy vấn con phải gọi đủ tên bảng, vì `workforce_runs` cũng có cột `plan`. "
    "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Việc không cần mô hình ở AD-03: đọc `app/c3_strategy_handoff.py`, `app/campaign_planner.py` "
    "(`production`), `app/delivery.py` (`render`, `plan_context`) và `tests/browser_strategy_handoff.py`; viết phép thử RED trước.")

replace_row(rows, "| AD-02 | 1 · QA", "| AD-02 | 1 · QA, chia sẻ đúng tài liệu của lượt chạy; từ bản người nhận lần về v1 sau khi tải lại | digest bản nhận bằng digest đã QA; v2, Đà Nẵng, bản tạo tay bị loại | DONE |")

start = row_index(rows, "### AD-02 · QA, chia sẻ đúng tài liệu của lượt chạy")
end = row_index(rows, "## 9. Milestone hiện tại và tiêu chí")
brief = rows[start:end]
rows[start:end] = [
    "### Chưa có phiếu đang mở",
    "",
    "AD-02 đã đóng ở lượt định kỳ 13:13 ngày 11/12/2026; phiếu của nó ở lưu trữ phần E. Lượt kế lập phiếu 15 trường cho AD-03 trước khi sửa mã.",
    "",
]

replace_row(rows, "- AD-02: QA đúng revision và digest",
    "- AD-02: QA đúng revision và digest của chính tài liệu vừa tạo. Bàn giao qua đường ứng dụng tới người nhận thử nghiệm trong lab. Sau tải lại, người nhận mở đúng tài liệu, "
    "thấy đúng mục tiêu và thời hạn 14 ngày của v1, truy ngược được tới v1. Kiểm riêng ba trường hợp dễ nhầm: v2 Hà Nội đang chờ duyệt với thời hạn 21 ngày; tài liệu Đà Nẵng "
    "trùng tên vẫn chờ QA; bản tạo tay không được nhận thay cho đầu ra của WF-03. Đạt ở lượt định kỳ 13:13 ngày 11/12/2026, mức L3 trong lab "
    "(`tests/browser_strategy_qa_share.py`: `1 passed in 29.13s` với PostgreSQL lab và mô hình ghim; `tests/test_review_plan_context.py` thuộc bộ mặc định). Chuỗi đã kiểm: "
    "chưa QA thì khách không thấy gì và chia sẻ bị từ chối 409 (12:19); sửa bản, ký độc lập, duyệt QA, bản cho khách, chia sẻ, khách nhận đúng digest đã duyệt (12:35); "
    "trang nhận mở bằng bàn phím ở 1440 px và 390 px, sáng và tối, trước và sau khi tải lại (12:57); khối «Kế hoạch đã duyệt» trong bản chia sẻ và trang nhận, "
    "thêm 820 px (13:13). Chi tiết và thách thức phản biện ở lưu trữ phần E.")
replace_row(rows, "Đã có bằng chứng: plan v1 → brief → manifest",
    "Đã có bằng chứng: plan v1 → brief → manifest → phiếu xếp việc → run (`tests/browser_strategy_provenance.py`); worker pool thực thi run trên mô hình ghim, ba checkpoint, "
    "tài liệu `submitted` (`tests/browser_strategy_model_return.py`); sửa bản, ký độc lập, duyệt QA, bản cho khách, chia sẻ, trang nhận của khách mang khối kế hoạch v1 "
    "(`tests/browser_strategy_qa_share.py`; `$W/evidence/AD-02/run6d-2026-12-11T1344`). Kế tiếp theo (AD-03): bằng chứng truy nguồn ghi vào tài liệu để reviewer đi từ "
    "bản người nhận nhìn thấy về kế hoạch đã duyệt.")

replace_row(rows, "| Trang nhận của khách không có mục tiêu và thời hạn",
    "| Trang nhận của khách không có mục tiêu và thời hạn của kế hoạch đã duyệt (đo 12:44: chỉ có tên, phiên bản, hạn duyệt và nội dung bản cho khách) | Tiêu chí M1 "
    "«người nhận thấy đúng mục tiêu và thời hạn 14 ngày của v1» và «từ bản người nhận lần về v1» chưa đạt với sản phẩm cũ: kế hoạch do agency duyệt, bản chia sẻ chỉ mang "
    "nội dung bản cho khách, luật `private_context` cấm đưa mục tiêu và KPI vào bản chữ cho khách | Vòng tự động (thay đổi sản phẩm nhỏ trong AD-02; chủ dự án có thể bác) | "
    "Đã xử lý ở lượt 13:13: bản chia sẻ lưu khối «Kế hoạch đã duyệt» ở cột riêng `client_reviews.plan` (ngoài `preview` và digest), trang nhận hiển thị khối đó; "
    "`tests/browser_strategy_qa_share.py` và `tests/test_review_plan_context.py` |")
at = row_index(rows, "| Người nhận thử nghiệm mặc định không được bình luận") + 1
rows[at:at] = [
    "| Chính sách chèn `review_plan_context` của PostgreSQL mới có đường dương được kiểm: lần chia sẻ 13:44 đi qua chính sách. Chưa có phép thử âm ở cấp SQL; "
    "script thăm dò ngày 13:55 lỗi công cụ. Chính sách không bắt buộc phải có khối khi run có commission, và chỉ buộc năm trường với commission (không buộc `objective`) | "
    "Một người ghi SQL trực tiếp với vai runtime có thể chèn bản chia sẻ thiếu khối hoặc đổi mục tiêu | Vòng tự động (AD-03 hoặc lượt kế) | Mở |",
    "| Từ lược đồ 27, cổng khởi động và công cụ migration chỉ nhận đúng lược đồ 27. Bộ test đầy đủ trên PostgreSQL (khoảng 43 phút) và các kiểm tra nâng cấp "
    "`tests/check_*` chưa chạy lại với lược đồ 27 | Lỗi chỉ hiện trên PostgreSQL có thể nằm vài lượt | Vòng tự động (trước khi kết thúc giai đoạn; AD-04, AD-05) | Mở |",
    "| Bản cho khách của hành trình là đề xuất tất định của Studio, vẫn mang văn phong nội bộ («Lựa chọn chiến lược», «Quyết định tiếp theo», «Kế hoạch đo lường»); "
    "«Đối tượng» ghi «Nhà sản xuất phòng thu» trong khi người đọc là khách «Nội thất Mộc» (ảnh 13:44) | Khách đọc thấy bản như báo cáo nội bộ của agency | "
    "Vòng tự động (AD-25, AD-31); chủ dự án có thể bác | Mở |",
]

replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 38 hạng mục: DONE 4, OPEN 34, IN_PROGRESS 0, BLOCKED 0 |")
replace_row(rows, "| Kiểm thử |",
    f"| Kiểm thử | Mặc định {num(collected)} phép thử: {num(passed)} đạt, {num(skipped)} bỏ qua, 0 lỗi, 0 xfail. Cả {num(skipped)} phép bỏ qua cần PostgreSQL. "
    "Phân loại ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md). Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |")
replace_row(rows, "| Chi phí AI |",
    rows[row_index(rows, "| Chi phí AI |")].rstrip(" |")
    + f". Lượt AD-02 lúc 13:13: ba run có gọi mô hình, chín lần gọi, {num(tokens_in)} token vào, {num(tokens_out)} token ra; một lần chạy phép thử khác treo 300 giây "
    "không gọi mô hình vì adapter chưa nạp sau khi đổi `app/` |")
replace_row(rows, "| Kế tiếp |",
    "| Kế tiếp | AD-03: ghi bằng chứng truy nguồn vào tài liệu; lập phiếu 15 trường trước khi sửa mã. Kế thừa từ AD-02: phép thử âm cấp SQL cho `review_plan_context`; "
    "chạy lại bộ PostgreSQL đầy đủ với lược đồ 27 |")
save("AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load("AMC-AUTO-DEV-ARCHIVE.md")
eol = eol_of(archive)
rows = archive.split(eol)

header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 13:13 đến {AT} (khi ghi sổ) | AD-02 | Lượt định kỳ thứ năm làm việc tới nơi; AD-02 đóng ở L3. Xác nhận điểm 9 và 11 của lượt 4: "
    f"`backup\\HEAD.txt` bằng `git rev-parse HEAD` lúc 13:12 (`{previous}`). Sự cố của lượt: lấy khóa nhầm mã `AD-IO` (chữ O) lúc 13:12:49, nhả bằng token của chính lượt "
    "này lúc 13:13:08, lấy lại đúng mã lúc 13:13:20; không sửa gì trong khoảng đó. Làm: migration `027_review_plan_context.sql` (cột `plan` của `client_reviews` và chính sách "
    "chèn restrictive buộc năm trường của khối khớp commission đã ghim trên run), `app/delivery.py` (`plan_context`, `share` ghi khối, từ chối 409 khi commission không còn "
    "khớp bản kế hoạch, `render` trả `plan`), `app/static/reviews.js` (khối «Kế hoạch đã duyệt» và dấu kế hoạch, mở được bằng bàn phím), cổng khởi động và cổng của công cụ "
    "migration nhận lược đồ 27. Bốn lần chạy phép thử hành trình trước lần đạt: ứng dụng không khởi động (cổng lược đồ), treo 300 giây vì chưa ghi fingerprint nên adapter "
    "không nạp và bộ điều phối bỏ qua run (không gọi mô hình), chính sách từ chối vì truy vấn con so với cột `plan` của `workforce_runs` (đã sửa), phép thử lưu bằng chứng "
    "bằng khóa tuple. Sau khi ghi fingerprint, `auto_lab.py migrate` trên lab trả 0. "
    + (f"Lượt định kỳ đến lúc {busy_times} gặp khóa của lượt này: BUSY, đã cộng vào bộ đếm ở mục 0. " if busy else "")
    + "Không đổi nguồn đóng băng. | "
    f"`{code8}`, cộng commit tài liệu của dòng này | ruff sạch; `auto_runtime_lock.py check` APPROVED; phép thử hành trình trên PostgreSQL lab với mô hình ghim: "
    f"`{stuck[0]} failed in {stuck[2]}s`, `{policy[0]} failed in {policy[2]}s`, `{tuples[0]} failed in {tuples[2]}s`, rồi `{green}` (ba khổ màn hình 1440, 820, 390 px; "
    f"sáng và tối; trước và sau khi tải lại; 12 ảnh); `tests/test_review_plan_context.py`: PostgreSQL lab `{plan_pg[0]} passed in {plan_pg[2]}s`, SQLite "
    f"`{plan_sqlite[0]} passed, {plan_sqlite_skipped} skipped in {plan_sqlite[2]}s`; bộ mặc định (`AMC_TEST_PG` không đặt): {passed} passed, {skipped} skipped, {subtests} subtests "
    f"passed in {secs}s ({duration}); số bỏ qua tăng một so với sàn cũ vì nhánh PostgreSQL của phép thử mới chỉ chạy với lab; ba run mô hình, chín lần gọi: {num(tokens_in)} token vào, {num(tokens_out)} ra; log `$W/logs/AD-02-run6-pytest.log`, "
    "`AD-02-run6b-pytest.log`, `AD-02-run6c-pytest.log`, `AD-02-run6d-pytest.log`, `AD-02d-plan-context-pg.log`, `AD-02d-plan-context-sqlite.log`, "
    "`AD-02d-default-pytest.log`, `AD-02-lab-migrate-4.log`; bằng chứng `$W/evidence/AD-02/run6d-2026-12-11T1344/` | AD-03 |")]

header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [
    "| 2026-12-11 | Khối kế hoạch được kiểm cả ở cấp cơ sở dữ liệu: chính sách chèn `AS RESTRICTIVE` trên `client_reviews` đòi đúng sáu trường và năm trường khớp "
    "commission trên run | Bảng này đã buộc `preview` và `title` với tài liệu đã duyệt cho cả người ghi SQL trực tiếp; khối mới không nên yếu hơn; vai runtime không được "
    "UPDATE hay DELETE bản chia sẻ nên khối không đổi sau khi ghi | Chỉ kiểm trong `app/delivery.py` | Chưa có phép thử âm ở cấp SQL; chính sách không bắt buộc phải có "
    "khối và không buộc `objective`; bản nháp đầu so nhầm với cột `plan` của `workforce_runs`, được phép thử hành trình bắt được | Vòng tự động, lượt AD-02; chủ dự án có thể bác |",
    "| 2026-12-11 | Ứng dụng và công cụ migration chỉ nhận đúng lược đồ 27 (thay vì nhận cả 26) | ORM đã ánh xạ cột `plan`; trên lược đồ 26 mọi truy vấn bản chia sẻ "
    "đều lỗi, nên nhận 26 sẽ là lỗi âm thầm | Giữ cách nhận hai phiên bản như migration 26 (migration đó chỉ đổi trigger) | Cơ sở dữ liệu phải được migrate trước khi chạy "
    "bản này; các kiểm tra nâng cấp `tests/check_*` chưa chạy lại | Vòng tự động, lượt AD-02 |",
]

header = row_index(rows, "| Lần | Commit | Interpreter | Fingerprint | Lý do |")
assert rows[header + 1] == "|---|---|---|---|---|"
reasons = [
    "Sửa chính sách: truy vấn con gọi đủ `client_reviews.plan`; tệp migration chạy lại được",
    "Bỏ tham số tài liệu của `plan_context`",
    "Công cụ migration nhận lược đồ 27",
]
first = "Bản nháp đầu của lượt: cột `plan`, chính sách chèn, `share`/`render`, trang nhận, cổng khởi động lược đồ 27"
order = list(reversed(added))
rows[header + 2:header + 2] = [f"| {len(order) - index} | trước `{code8}` (cây chưa commit, được kiểm bởi bộ mặc định tại `{code8}`) | cpython-3.12.16 | `{key}` | "
                               + (first if index == len(order) - 1 else reasons[len(order) - 2 - index]) + " |"
                               for index, key in enumerate(order)]

header = row_index(rows, "| Bộ test | Kết quả |")
assert rows[header + 1] == "|---|---|"
rows[header + 2:header + 2] = [
    f"| Mặc định (SQLite) trên `main` tại `{code8}`, có thêm `tests/test_review_plan_context.py` | {num(passed)} đạt, {num(skipped)} bỏ qua, {num(subtests)} subtest đạt; "
    f"{seconds(secs)} s; {num(collected)} phép thử thu thập. Log ở `$W/logs/AD-02d-default-pytest.log` |",
    f"| `tests/browser_strategy_qa_share.py` với PostgreSQL lab và mô hình ghim, trên cây của `{code8}` (cùng `app/` và `migrations/027`; sau đó chỉ đổi hằng số của công cụ "
    f"migration, tệp khóa và phép thử phụ) | `{green}`. Trước đó trong cùng lượt: `{stuck[0]} failed in {stuck[2]}s` (treo, không gọi mô hình), `{policy[0]} failed in "
    f"{policy[2]}s` (chính sách), `{tuples[0]} failed in {tuples[2]}s` (khóa tuple khi lưu bằng chứng). Log ở `$W/logs/AD-02-run6-pytest.log`, `AD-02-run6b-pytest.log`, "
    "`AD-02-run6c-pytest.log`, `AD-02-run6d-pytest.log` |",
    f"| `tests/test_review_plan_context.py` (bộ mặc định) tại `{code8}` | PostgreSQL lab: `{plan_pg[0]} passed in {plan_pg[2]}s`; SQLite: `{plan_sqlite[0]} passed, 1 skipped in "
    f"{plan_sqlite[2]}s`. Log ở `$W/logs/AD-02d-plan-context-pg.log`, `AD-02d-plan-context-sqlite.log` |",
]

part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
brief_text = brief[:]
for prefix, new in (
    ("| 6. Scope |", "| 6. Scope | Các bước, trạng thái khi đóng: (1) bi tập sửa trường lỗi, lưu ở Studio, nộp lại (xong); (2) chuyên gia trả lời từng câu `unresolved` "
     "(không cần: đề xuất của Studio được tính là `editorial`); (3) reviewer độc lập ký từng nhóm theo revision và digest tài sản, revision cũ hay digest sai bị từ chối 412 "
     "(xong); (4) duyệt QA (xong); (5) bản cho khách rồi lặp lại các bước trước cho revision mới (xong); (6) chia sẻ, trước bản cho khách bị từ chối 409 (xong); (7) người "
     "nhận đọc qua API và mở trong trình duyệt bằng bàn phím ở 1440 px, 820 px và 390 px, sáng và tối, trước và sau khi tải lại (xong); (8) ba trường hợp dễ nhầm bị loại "
     "(xong); (9) khối «Kế hoạch đã duyệt» trong bản chia sẻ và trang nhận, có phép thử RED rồi GREEN, phép thử bộ mặc định, chính sách ở cấp cơ sở dữ liệu (xong). |"),
    ("| 9. Technical constraints |", f"| 9. Technical constraints | PostgreSQL lab ở lược đồ 27; mô hình ghim qua loopback. Ngân sách mô hình: mỗi lần chạy phép thử hành trình "
     f"là một run với ba lần gọi; tối đa ba lần mỗi lượt, lượt 13:13 dùng đủ ba. Không sửa nguồn đóng băng. |"),
    ("| 11. Test requirements |", "| 11. Test requirements | Phép thử hành trình `tests/browser_strategy_qa_share.py` chạy đích danh với PostgreSQL lab và mô hình, mỗi lần "
     "một thư mục bằng chứng; `tests/test_review_plan_context.py` thuộc bộ mặc định. `ruff`; `auto_runtime_lock.py check` sau khi đổi `app/` hoặc `migrations/`. |"),
    ("| 14. Required evidence |", "| 14. Required evidence | `$W/evidence/AD-02/run6d-2026-12-11T1344/`: mười một tệp JSON gồm `plan-context.json` và `recipient-page.json`, "
     "12 ảnh trong `recipient/`; các lần chạy trước ở `run1` đến `run4` và `run6b`, `run6c`; `close-receipt.txt`. |"),
):
    replace_row(brief_text, prefix, new)
rows[part_f:part_f] = [
    brief_text[0],
    "",
    "Đóng ở lượt định kỳ 13:13 ngày 11/12/2026. Mức đạt: L3 trong phòng lab (tích hợp đã xác minh trên PostgreSQL lab với mô hình ghim); không phải nghiệm thu nghiệp vụ.",
    "",
    *brief_text[1:],
    "",
    "**Thách thức dành cho người phản biện.** (1) Model là model trình diễn 0.5B: cả sáu trường do mô hình viết đều bị thay bằng đề xuất tất định của Studio trước khi QA, "
    "nên bản tới tay khách không chứa chữ nào của mô hình; chuỗi này chứng minh truy nguồn và bàn giao, không chứng minh năng lực AI. (2) Chỉ một fixture (Mộc, Hà Nội) và "
    "các lần chạy tạo kế hoạch tổng hợp mới; chưa nói được gì về độ ổn định (AD-25). (3) Bản cho khách là đề xuất tất định mang văn phong nội bộ («Lựa chọn chiến lược», "
    "«Quyết định tiếp theo»), «Đối tượng» ghi «Nhà sản xuất phòng thu» dù người đọc là khách; chưa có người đọc thật. (4) Chính sách chèn `review_plan_context` mới có "
    "đường dương được kiểm; chưa có phép thử âm ở cấp SQL, chính sách không bắt buộc phải có khối và không buộc `objective`. (5) Bộ PostgreSQL đầy đủ và các kiểm tra nâng "
    "cấp `tests/check_*` chưa chạy lại với lược đồ 27; phép thử hành trình không thuộc bộ mặc định (AD-38); CI GitHub chưa chạy vì chưa push. (6) Khách thử nghiệm không "
    "được bình luận hay duyệt theo mặc định dù bản ghi ghi «Chờ khách duyệt». (7) «Truy ngược được tới v1» ở đây nghĩa là bản chia sẻ nêu id, revision và digest của kế "
    "hoạch; khách không mở được kế hoạch, vì kế hoạch do agency duyệt. Mắt xích còn thiếu dành cho AD-03: bằng chứng truy nguồn ghi vào tài liệu để reviewer đi từ bản "
    "người nhận về lượt tạo và kế hoạch. (8) Worker trong phép thử là tiến trình pytest tự lấy việc; chưa chứng minh tiến trình worker chạy nền riêng. (9) Tiếp quản khi "
    "không còn lịch sử hội thoại chưa được chứng minh.",
    "",
]
save("AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))
folded_path.write_text(f"{folded + len(unfolded)}\n")
print("ledger and archive written; busy lines folded:", len(busy))
print("code", code, "| previous", previous, "| default", passed, skipped, subtests, secs, "| collected", collected)
print("fingerprints added, newest first:", order)
print("tokens", tokens_in, tokens_out, "| journey", green)
