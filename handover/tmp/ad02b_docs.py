"""Record the third scheduled run (AD-02, QA and sharing to the customer) in the ledger and the archive.

Run once, after the test commit and the default suite. IDs, digests and counts come from the evidence files,
the logs and git; nothing is copied by hand.

Usage: ad02b_docs.py <HH:MM when the ledger is written>
"""

import json
import re
import subprocess
import sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
DOCS = W / "main" / "docs"
EVID = W / "evidence" / "AD-02"
LOGS = W / "logs"
AT = sys.argv[1]
assert re.fullmatch(r"\d\d:\d\d", AT), AT


def git(*args):
    return subprocess.run(["git", *args], cwd=W / "main", check=True, capture_output=True, text=True).stdout.strip()


def load(folder, name):
    return json.loads((EVID / folder / name).read_text(encoding="utf-8"))


def summary(name):
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace").replace("\r", "")
    hits = re.findall(r"^(\d+ (?:passed|failed|error|skipped)[^\n]*)$", text, flags=re.M)
    assert hits, name
    return hits[-1].strip()


def load_doc(name):
    with (DOCS / name).open(encoding="utf-8", newline="") as stream:
        return stream.read()


def eol_of(text):
    assert ("\r\n" in text) == ("\r" in text)
    return "\r\n" if "\r\n" in text else "\n"


def save_doc(name, text):
    stray = [line[:60] for line in text.splitlines() if line.startswith("|") and not line.endswith("|")]
    assert not stray, (name, stray)
    with (DOCS / name).open("w", encoding="utf-8", newline="") as stream:
        stream.write(text)


def row_index(rows, prefix):
    hits = [number for number, line in enumerate(rows) if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]


def replace_row(rows, prefix, new):
    rows[row_index(rows, prefix)] = new


def num(value):
    return f"{value:,}".replace(",", " ")


def tokens(record):
    return (sum(a.get("input_tokens", 0) for a in record["attempts"]), sum(a.get("output_tokens", 0) for a in record["attempts"]))


code = git("rev-parse", "HEAD")
start_head = git("rev-parse", "2e15bf06")
assert git("branch", "--show-current") == "main"

# --- facts of the journey ---------------------------------------------------------------------
after = load(".", "after-run.json")
edited = load(".", "edited.json")
signoffs = load(".", "signoffs.json")
qa = load(".", "qa-approval.json")
gate = load(".", "share-after-qa.json")
edition = load(".", "customer-edition.json")
shared = load(".", "shared.json")
inbox = load(".", "recipient-inbox.json")
page = load(".", "recipient-page.json")
run = after["run"]
replaced = edited["replaced"]
edited_outcomes = {}
for row in edited["findings"]:
    edited_outcomes.setdefault(row["outcome"], []).append(row["field"])
edited_verified, edited_editorial = len(edited_outcomes.get("verified", [])), len(edited_outcomes.get("editorial", []))
assert "unresolved" not in edited_outcomes and edited_verified + edited_editorial == len(edited["findings"])
assert len(replaced) == 6 and edited["edited"]["revision"] == 2 and not edited["edited"]["quality_issues"]
assert signoffs["refused"] == {"stale_revision": 412, "other_digest": 412, "editor_signs": 404} and set(signoffs["approvals"]) == {"measurement", "research", "strategy"}
assert (qa["http"], qa["response"]["status"], qa["response"]["qa_approved_revision"]) == (200, "approved", 2)
assert (gate["http"], gate["stale_http"]) == (409, 412) and "customer asset edition" in gate["response"]["detail"]
assert edition["revision"] == 3 and not edition["quality_issues"] and set(shared["approvals"]) == {"measurement", "research", "strategy", "client_strategy", "client_measurement"}
review = shared["response"]
assert shared["http"] == 201 and review["digest"] == shared["expected_content_digest"] and review["status"] == "pending"
assert [(row["id"], row["digest"], row["version"], row["status"]) for row in inbox["inbox"]] == [(review["id"], review["digest"], 1, "pending")]
recipient = inbox["opened"]
read = " ".join(page["reads"]["reloaded"].split())
assert page["page_errors"] == [] and " ".join(edition["preview"]["body"].split()) in read
assert "14" not in read and after["plan"]["objective"] not in read
shots = sorted(p.name for p in (EVID / "recipient").glob("*.png"))
assert len(shots) == 8, shots
runs = [load(folder, "after-run.json") for folder in ("run2-2026-12-11T1239", "run3-2026-12-11T1241", ".")]
calls = [tokens(record) for record in runs]
tokens_in, tokens_out = (sum(pair[index] for pair in calls) for index in (0, 1))
assert sum(len(record["attempts"]) for record in runs) == 9

# --- test numbers -----------------------------------------------------------------------------
s2, s3, s4 = (summary(f"AD-02-run{number}-pytest.log") for number in (2, 3, 4))
assert s2.startswith("1 passed") and s3.startswith("1 passed") and s4.startswith("1 failed"), (s2, s3, s4)
default_log = (LOGS / "AD-02b-default-pytest.log").read_text(encoding="utf-8", errors="replace").replace("\r", "").splitlines()
assert default_log[-2] == "pytest exit=0", default_log[-3:]
default = summary("AD-02b-default-pytest.log")
head = default.split(" in ")[0].replace("subtests passed", "")
counts = {word: int(number) for number, word in re.findall(r"(\d+) (passed|skipped|failed|xfailed|errors?)", head)}
passed, skipped, failed, xfailed = (counts.get(word, 0) for word in ("passed", "skipped", "failed", "xfailed"))
subtests = int(re.search(r"(\d+) subtests passed", default).group(1))
secs = re.search(r" in ([\d.]+)s", default).group(1).replace(".", ",")
collected = passed + skipped + failed + xfailed
assert (failed, xfailed, skipped) == (0, 0, 333) and passed >= 601, counts

TEST = "tests/browser_strategy_qa_share.py"
NEXT = ("xác nhận biến thể có phần trình duyệt của người nhận (một lần gọi mô hình); rồi thiết kế và làm phần «từ bản người nhận lần về v1»: "
        "đưa bối cảnh kế hoạch đã duyệt (revision, mục tiêu, thời hạn) vào bản chia sẻ và trang nhận, có phép thử RED và GREEN, kiểm 1440 px, 820 px, "
        "390 px, sáng và tối, bàn phím; sau đó đóng AD-02")

# --- ledger -----------------------------------------------------------------------------------
ledger = load_doc("AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)

replace_row(rows, "| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | AD-02 (`IN_PROGRESS`): chuỗi sửa bản → ký → duyệt QA → bản cho khách → chia sẻ → người nhận đã đạt ở mức API (`{TEST}`). "
    "Phần trình duyệt của người nhận đã chạy được ở một biến thể chưa commit, còn chờ xác nhận. Khoảng trống: trang nhận của khách không có mục tiêu "
    "và thời hạn 14 ngày của v1 |"))
replace_row(rows, "| Việc kế |", f"| Việc kế | AD-02 tiếp: {NEXT}; chi tiết ở phiếu mục 8 |")
replace_row(rows, "| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 12:35 đến {AT}: AD-02, chuỗi tới tay khách ở mức API. Bi tập thay sáu trường do mô hình viết bằng đề xuất "
    f"của Studio; ba nhóm được ký độc lập; QA duyệt; bản cho khách được ký và duyệt; chia sẻ trả 201; khách nhận đúng một bản với digest đã duyệt. "
    f"Commit `{code[:8]}`, cộng commit ghi sổ của lượt |"))
replace_row(rows, "| Lịch |", (
    f"| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc {AT}: lời gọi vẫn trùng khít với bản sao). Ba lượt định kỳ đầu có tiến triển đã điền đủ ba cột "
    "và kết luận ở lưu trữ phần F |"))
number = row_index(rows, "| Sàn test |")
old_floor = "| Sàn test | Mặc định, đo tại `c6a1527f`: 934 phép thử thu thập, 601 đạt, 333 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (363,76 s)."
assert rows[number].startswith(old_floor)
rows[number] = (
    f"| Sàn test | Mặc định, đo tại `{code[:8]}`: {collected} phép thử thu thập, {passed} đạt, {skipped} bỏ qua, {failed} lỗi, {xfailed} xfail, "
    f"{subtests} subtest đạt ({secs} s)." + rows[number][len(old_floor):])
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 3 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 3 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 3 | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 3 | Chỉ sau một lần rà 32; review 8 không đổi số này |")

number = row_index(rows, "**Checkpoint cho lượt kế (ghi lúc 12:32 ngày 11/12/2026).**")
rows[number] = (
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: tiếp tục AD-02 theo phiếu ở mục 8. Không có thao tác dang dở trong repo; "
    f"cây sạch, HEAD là commit ghi sổ của dòng mới nhất ở lưu trữ phần A. `{TEST}` đã commit là bản đạt ở mức API. Bản có thêm phần trình duyệt của "
    "người nhận nằm ở `$W/tmp/browser_strategy_qa_share.with-browser.py` (ngoài repo): chép đè lên tệp trong repo rồi chạy một lần với lệnh ở trường 11 "
    "của phiếu; lần chạy 12:44 đã đi hết các bước trình duyệt và chỉ rơi ở một câu khẳng định viết sai, đã sửa trong bản lưu. Điều kiện cần kiểm đầu lượt: "
    "`backup\\HEAD.txt` bằng `git rev-parse HEAD` và ghi lời xác nhận điểm 9 và 11 của lưu trữ phần F vào dòng A của lượt đó. Việc không cần mô hình: "
    "thiết kế khối bối cảnh kế hoạch cho bản chia sẻ (đọc `app/delivery.py` `share` và `render`, `createReviewPanel` trong `app/static`; nguồn dữ liệu là "
    "`commission` trên run: `plan_id`, `revision`, `plan_digest`, `target_outcome`, `duration_days`), viết phép thử RED trước. Lab: hai container đang chạy.")

brief_start, brief_end = row_index(rows, "### AD-02 · QA, chia sẻ đúng tài liệu của lượt chạy"), row_index(rows, "## 9. Milestone hiện tại và tiêu chí")
brief = rows[brief_start:brief_end]
number = row_index(brief, "| 2. Background |")
assert brief[number].endswith(" |")
brief[number] = brief[number][:-2] + (
    " Lượt 12:35 đo tiếp: bi tập thay cả sáu trường do mô hình viết bằng đề xuất của Studio thì không còn lỗi chất lượng và mọi câu bằng chứng ở mức "
    f"`editorial` hoặc `verified`; cần hai revision nữa (sửa bản, rồi bản cho khách) và năm chữ ký trước khi chia sẻ được. |")
replace_row(brief, "| 6. Scope |", (
    "| 6. Scope | Các bước; trong ngoặc là trạng thái đã kiểm chứng: (1) bi tập sửa trường lỗi, lưu ở Studio, nộp lại (xong); (2) chuyên gia trả lời từng câu "
    "`unresolved` (chưa cần: đề xuất của Studio được tính là `editorial`); (3) reviewer độc lập ký từng nhóm theo revision và digest tài sản, revision cũ "
    "hay digest sai bị từ chối 412 (xong); (4) duyệt QA (xong); (5) bản cho khách rồi lặp lại các bước trước cho revision mới (xong); (6) chia sẻ, trước bản "
    "cho khách bị từ chối 409 (xong); (7) người nhận đọc qua API (xong), mở trong trình duyệt bằng bàn phím ở 1440 px và 390 px, sáng và tối, sau khi tải "
    "lại (đã chạy được ở biến thể chưa commit, chờ xác nhận); (8) ba trường hợp dễ nhầm bị loại (xong ở mức API). Còn mở, cần thay đổi sản phẩm: (9) khối bối "
    "cảnh kế hoạch đã duyệt trong bản chia sẻ và trang nhận, để người nhận thấy mục tiêu, thời hạn 14 ngày của v1 và đường lần về v1; viết phép thử RED "
    "trước, rồi GREEN; kiểm 1440 px, 820 px, 390 px, sáng và tối, bàn phím. |"))
replace_row(brief, "| 9. Technical constraints |", (
    "| 9. Technical constraints | PostgreSQL lab; mô hình ghim qua loopback. Ngân sách mô hình: mỗi lần chạy phép thử là một run với ba lần gọi, khoảng "
    f"2 300 token vào; tối đa ba lần mỗi lượt. Đã dùng: lượt 12:19 một lần; lượt 12:35 ba lần ({num(tokens_in)} vào, {tokens_out} ra). Không sửa nguồn đóng băng. |"))
replace_row(brief, "| 14. Required evidence |", (
    "| 14. Required evidence | `$W/evidence/AD-02/`: `after-run.json`, `share-before-qa.json`, `edited.json`, `signoffs.json`, `qa-approval.json`, "
    "`share-after-qa.json`, `customer-edition.json`, `shared.json`, `recipient-inbox.json`, `recipient-page.json` (lần chạy 12:44) và tám ảnh trong "
    "`recipient/`; các lần chạy trước giữ ở `run1-2026-12-11T1223/`, `run2-2026-12-11T1239/`, `run3-2026-12-11T1241/`. |"))
number = row_index(brief, "Ghi chú sau khi đọc mã (lượt 2026-12-11 12:19)")
assert brief[number].endswith(" |") is False and brief[number].endswith("campaign có run thật.")
brief[number] += (
    " Đọc thêm (lượt 12:35): một câu bằng chứng có kết quả `editorial` khi văn bản trùng đề xuất tất định của Studio cho đúng dữ kiện đã duyệt "
    "(`c3_content_evidence.assess_document`), nên bi tập thay văn bản lỗi bằng `suggestions` của Studio là cách rẻ nhất để qua review; người ký và người "
    "duyệt phải có vai trò `admin` hoặc `owner` của tenant (`Store.approver`, `active_approver`); trang nhận của khách hiện có tên, phiên bản, hạn duyệt, "
    "nội dung bản cho khách, nhãn «Dấu xác nhận nội dung SHA-256», «Liên kết bản này» và lịch sử phản hồi, không có mục tiêu hay thời hạn của kế hoạch; "
    "người nhận thử nghiệm mặc định không được bình luận và không được duyệt (`can_comment`, `can_decide` đều sai) dù bản ghi là «Chờ khách duyệt».")
rows[brief_start:brief_end] = brief

number = row_index(rows, "- AD-02: QA đúng revision và digest của chính tài liệu vừa tạo")
old_progress = " Chưa có: sửa bản, review bằng chứng, ký, duyệt QA, bản cho khách, chia sẻ, phía người nhận."
assert old_progress in rows[number]
rows[number] = rows[number].replace(old_progress, (
    f" Lượt 12:35: cả chuỗi tới tay khách đạt ở mức API (`{TEST}`): digest bản nhận bằng digest đã duyệt; lần về được tới run và kế hoạch v1 từ phía "
    "agency; ba trường hợp dễ nhầm bị loại. Chưa có: xác nhận phần trình duyệt của người nhận; và người nhận chưa thấy mục tiêu, thời hạn 14 ngày của v1 "
    "hay đường lần về v1, vì sản phẩm chưa có chức năng nào cho việc đó (kế hoạch do agency duyệt; bản chia sẻ chỉ mang nội dung bản cho khách)."))

number = row_index(rows, "| Quan sát ở AD-02 (12:19): lần chạy thứ ba của model trình diễn")
assert rows[number].endswith("| Đang xảy ra |")
rows[number] = rows[number][: -len("Đang xảy ra |")] + (
    "Đã xử lý trong phép thử: bi tập thay cả sáu trường do mô hình viết bằng đề xuất của Studio thì tài liệu qua review bằng chứng; hệ quả là bản giao "
    "cho khách không còn chữ nào của mô hình |")
rows.insert(number + 1, (
    "| Trang nhận của khách không có mục tiêu và thời hạn của kế hoạch đã duyệt (đo 12:44: chỉ có tên, phiên bản, hạn duyệt và nội dung bản cho khách) "
    "| Tiêu chí M1 «người nhận thấy đúng mục tiêu và thời hạn 14 ngày của v1» và «từ bản người nhận lần về v1» chưa đạt với sản phẩm hiện tại: kế hoạch do "
    "agency duyệt, bản chia sẻ chỉ mang nội dung bản cho khách, luật `private_context` còn cấm đưa mục tiêu và KPI vào bản chữ cho khách | Vòng tự động "
    "(thay đổi sản phẩm nhỏ trong AD-02; chủ dự án có thể bác) | Đang xảy ra |"))
rows.insert(number + 2, (
    "| Người nhận thử nghiệm mặc định không được bình luận và không được duyệt dù bản ghi là «Chờ khách duyệt» | Khách không duyệt được bản bàn giao nếu "
    "admin không cấp quyền qua `PUT …/members/{uid}/review-rights` | Vòng tự động (kiểm ở bước trình duyệt) | Mở |"))

number = row_index(rows, "| Kiểm thử |")
old_test = "| Kiểm thử | Mặc định 934 phép thử: 601 đạt, 333 bỏ qua, 0 lỗi, 0 xfail."
assert rows[number].startswith(old_test), rows[number]
rows[number] = f"| Kiểm thử | Mặc định {collected} phép thử: {passed} đạt, {skipped} bỏ qua, {failed} lỗi, {xfailed} xfail." + rows[number][len(old_test):]
number = row_index(rows, "| Chi phí AI |")
assert rows[number].endswith(" |")
rows[number] = rows[number][:-2] + f". Lượt AD-02 lúc 12:35: ba run, chín lần gọi, {num(tokens_in)} token vào, {tokens_out} token ra |"
number = row_index(rows, "| Chất lượng đầu ra |")
assert rows[number].endswith(" |")
rows[number] = rows[number][:-2] + ". Trên luồng Hà Nội (12:35): cả sáu trường do model trình diễn viết đều bị thay bằng đề xuất tất định trước khi QA |"
replace_row(rows, "| Kế tiếp |", f"| Kế tiếp | AD-02 tiếp: {NEXT} |")
save_doc("AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load_doc("AMC-AUTO-DEV-ARCHIVE.md")
eol = eol_of(archive)
rows = archive.split(eol)

header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 12:35 đến {AT} (khi ghi sổ) | AD-02 | Lượt định kỳ thứ ba làm việc tới nơi; cột Lượt 3 và kết luận của phần F đã điền. Xác nhận điểm 9 và 11 "
    f"của lượt 2: `backup\\HEAD.txt` bằng `git rev-parse HEAD` lúc 12:34. Mở rộng `{TEST}` tới chia sẻ: bi tập thay sáu trường do mô hình viết bằng đề xuất "
    f"của Studio (revision 2, không còn lỗi chất lượng; các câu bằng chứng {edited_verified} `verified`, {edited_editorial} `editorial`); ký ba nhóm bị từ chối 412 khi dùng revision cũ hoặc "
    "digest sai, bi tập không ký được; ba nhóm được chủ workspace ký; QA duyệt revision 2; chia sẻ dừng ở cổng 409 đòi bản cho khách; bản cho khách "
    f"(revision 3) được ký năm nhóm và duyệt; chia sẻ trả 201; hộp thư của khách có đúng một bản chờ duyệt, digest bằng digest đã duyệt; lần về run và kế "
    "hoạch v1 (14 ngày), v2 (21 ngày) không nằm trong chuỗi. Biến thể có thêm phần trình duyệt (12:44) mở được bản bằng bàn phím ở 1440 px và 390 px, sáng và "
    "tối, trước và sau khi tải lại, không lỗi trang, tám ảnh; chỉ rơi ở một câu khẳng định viết sai nên không commit, bản sửa lưu ở `$W/tmp`. Phát hiện: trang "
    "nhận của khách không có mục tiêu và thời hạn của kế hoạch; người nhận mặc định không được bình luận hay duyệt. AD-02 còn `IN_PROGRESS`. Không đổi mã ứng "
    f"dụng, không đổi nguồn đóng băng. | `{code[:8]}`, cộng commit tài liệu của dòng này | ruff sạch; phép thử đã commit trên PostgreSQL lab với mô hình: lần 2 "
    f"`{s2}`, lần 3 `{s3}`; biến thể trình duyệt `{s4}` ở câu khẳng định cuối; bộ mặc định (`AMC_TEST_PG` không đặt): {default}; ba lần gọi mô hình: "
    f"{num(tokens_in)} token vào, {tokens_out} ra; log `$W/logs/AD-02-run2-pytest.log`, `AD-02-run3-pytest.log`, `AD-02-run4-pytest.log`, "
    "`AD-02b-default-pytest.log` | AD-02 tiếp |")]

header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [
    ("| 2026-12-11 | Trong hành trình Hà Nội, bi tập thay văn bản lỗi bằng đề xuất tất định của Studio thay vì đi đường chuyên gia trả lời bằng chứng "
     "| Đề xuất tất định được tính là `editorial` nên không cần ủy quyền chuyên gia; là cách rẻ nhất và đúng với đầu ra của model trình diễn; mọi bước sau "
     "vẫn đi qua ký độc lập theo revision và digest | Lập ủy quyền chuyên gia và trả lời sáu câu `unresolved` | Đường chuyên gia chưa được kiểm trong hành "
     "trình này; bản giao cho khách không còn chữ nào của mô hình | Vòng tự động, lượt AD-02 |"),
    ("| 2026-12-11 | Giữ nguyên ngân sách ba lần gọi mô hình của lượt; biến thể trình duyệt chưa đạt để ngoài repo, không commit | Không commit phép thử "
     "chưa đạt và không tự nới ngân sách giữa lượt | Chạy lần thứ tư để xác nhận biến thể | Lượt kế mất một lần gọi để xác nhận lại | Vòng tự động |"),
    ("| 2026-12-11 | AD-02 chưa đóng và phải gồm một thay đổi sản phẩm nhỏ: bản chia sẻ và trang nhận mang theo bối cảnh kế hoạch đã duyệt (revision, mục "
     "tiêu, thời hạn) để người nhận thấy v1 và lần về được | Tiêu chí nghiệm thu của M1 nêu rõ mục tiêu, thời hạn 14 ngày và đường lần về; sản phẩm hiện "
     "chưa có chức năng nào cho việc đó; tiêu chí không do vòng tự động sửa | Coi digest khớp là đủ và đóng AD-02 | Thiết kế chưa qua đủ mười ba góc nhìn; "
     "đổi giao diện nên phải kiểm 1440 px, 820 px, 390 px, sáng và tối, bàn phím; phải tách bối cảnh kế hoạch khỏi bản chữ cho khách để không phạm luật "
     "`private_context` | Vòng tự động; chủ dự án có thể bác |"),
]

number = row_index(rows, "| Mặc định (SQLite) trên `main` tại `c6a1527f`")
rows[number + 1:number + 1] = [
    (f"| Mặc định (SQLite) trên `main` tại `{code[:8]}`, cùng cây có `{TEST}` mở rộng | {passed} đạt, {skipped} bỏ qua, {subtests} subtest đạt; {secs} s; "
     f"{collected} phép thử thu thập. Log ở `$W/logs/AD-02b-default-pytest.log` |"),
    (f"| `{TEST}` với PostgreSQL lab và mô hình ghim, trên cây của `{code[:8]}` trước khi commit | Lần 2: `{s2}`; lần 3: `{s3}` (bản được commit); lần 4 "
     f"(biến thể có trình duyệt): `{s4}`, rơi ở câu khẳng định cuối. Log ở `$W/logs/AD-02-run2-pytest.log` đến `AD-02-run4-pytest.log` |"),
]

part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
part_g = row_index(rows, "## G. Đề xuất chờ chủ dự án duyệt")
cells = {
    1: f"`{W / 'main'}`; `git status --short --branch` ra `## main`, cây sạch; `git rev-parse HEAD` = `{start_head}`",
    2: ("Đọc trọn sổ và dòng mới nhất của phần A. Mục 0 ghi AD-02 `IN_PROGRESS` và việc kế tiếp; `backup\\HEAD.txt` bằng HEAD lúc 12:34, tức điểm 9 và 11 "
        "của Lượt 2 được xác nhận"),
    3: "Không lệnh nào của lượt này bị ứng dụng hỏi phê duyệt (ghi lúc kết thúc lượt, sau khi đã chạy test trên PostgreSQL lab, gọi mô hình qua loopback, mở trình duyệt và commit)",
    4: "`auto_lab.py run-begin --item AD-02` trả 0 và in dòng `token=` (không ghi lại); khóa: `item=AD-02`, `started=2026-12-11T12:35:24`",
    5: "Mục 0: AD-02 đang làm, tiếp từ bước sửa bản; mục 9: AD-02 là bước đang làm của M1; mục 11 không có blocker hay lỗi bậc 1 đến 3",
    6: (f"`{TEST}` mở rộng, commit `{code[:8]}`; sổ mục 0, 8, 9, 11, 12; lưu trữ phần A, B, D, F (commit tài liệu của dòng A này). Hạng mục vẫn "
        "`IN_PROGRESS`"),
    7: (f"`ruff` sạch. Phép thử đã commit trên PostgreSQL lab với mô hình: lần 2 `{s2}`, lần 3 `{s3}`; biến thể có trình duyệt `{s4}` ở câu khẳng định "
        f"cuối. Bộ mặc định, `AMC_TEST_PG` không đặt: {default}. Log `$W/logs/AD-02-run2-pytest.log` đến `AD-02-run4-pytest.log`, `AD-02b-default-pytest.log`"),
    8: (f"Mục 0, phần A dòng 12:35; `$W/evidence/AD-02/`: mười tệp JSON của lần 12:44, tám ảnh trong `recipient/`, ba thư mục của các lần chạy trước"),
    9: ('`auto_backup.py --folder "$W/backup"` chạy sau commit ghi sổ cuối cùng; kết quả đối chiếu `HEAD.txt` với `git rev-parse HEAD` ghi ở '
        '`$W/evidence/AD-02/close-receipt.txt` (phần cuối tệp, viết sau commit này)'),
    10: ("Trước `run-end`: khóa còn đúng `item`, `started` và token của lượt này; nhả khóa sau commit và sao lưu; kết quả ở cuối "
         "`$W/evidence/AD-02/close-receipt.txt`"),
    11: ("Lượt này chọn việc từ sổ và checkpoint, không cần hỏi lại; hai phát hiện mới và bản biến thể ngoài repo được ghi lại cho lượt kế. Hội thoại vẫn "
         "còn lịch sử, nên việc tiếp quản không cần lịch sử chưa được chứng minh"),
    12: "Không cần: từ lúc lấy khóa 12:35 đến lúc nhả khóa chỉ có lệnh của vòng tự động",
}
for number, cell in cells.items():
    index = [i for i in range(part_f, part_g) if rows[i].startswith(f"| {number}. ")]
    assert len(index) == 1 and rows[index[0]].endswith(" | |"), (number, index)
    rows[index[0]] = rows[index[0]][: -len(" | |")] + " | " + cell + " |"
index = [i for i in range(part_f, part_g) if rows[i].startswith("| Kết luận |")]
assert len(index) == 1 and rows[index[0]] == "| Kết luận | | | |", index
rows[index[0]] = (
    "| Kết luận | | | Ba lượt định kỳ đầu đều làm việc tới nơi mà không cần người: lấy khóa, đọc sổ, chọn đúng việc, tạo commit thật trên `main`, chạy test "
    "đích danh và bộ mặc định, ghi sổ, sao lưu, nhả khóa. Chưa chứng minh được: tiếp quản khi không còn lịch sử hội thoại (cả ba lượt đều còn lịch sử); "
    "lệnh nào của lịch bị ứng dụng hỏi phê duyệt (ba lượt không gặp lệnh nào); CI GitHub (chưa push nên chưa chạy trên commit nào của vòng tự động). "
    "Lịch chạy ổn định trong điều kiện hiện tại; review 8 lượt đầu tiên tới khi bộ đếm đạt 8. |")
save_doc("AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))

print("code commit:", code)
print("document:", run["deliverable_id"], "| review:", review["id"], "| digest equal:", review["digest"] == shared["expected_content_digest"])
print("replaced:", replaced)
print("edition body chars:", len(edition["preview"]["body"]), "| shots:", len(shots))
print("tokens over three runs:", tokens_in, tokens_out)
print("targeted:", s2, "|", s3, "|", s4)
print("default:", default, "| collected", collected)
