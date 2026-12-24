"""Record the AD-02 run (first part) in the ledger and the archive.

Run once, after the test commit and the default suite. IDs, digests and counts come from the evidence files,
the logs and git; nothing is copied by hand.

Usage: ad02_docs.py <HH:MM when the ledger is written>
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


def load(name):
    return json.loads((EVID / name).read_text(encoding="utf-8"))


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


code = git("rev-parse", "HEAD")
start_head = git("rev-parse", "3475617d")
assert git("branch", "--show-current") == "main"

# --- facts of the run --------------------------------------------------------------------------
after = load("after-run.json")
share = load("share-before-qa.json")
doc, view, plan = after["document"], after["studio"], after["plan"]
assert (doc["status"], doc["qa_revision"], view["mode"], view["approvals"], view["delivery_version"]) == ("submitted", 1, "saved", {}, None)
assert sorted(view["groups"]) == ["measurement", "research", "strategy"]
assert (share["http"], share["response"]["detail"]) == (409, "Independent QA approval is required")
assert share["expected_content_digest"] == doc["content_digest"] and share["expected_qa_revision"] == 1
outcomes = {}
for row in after["findings"]:
    outcomes.setdefault(row["outcome"], []).append(row["field"])
verified, editorial, unresolved = (len(outcomes.get(name, [])) for name in ("verified", "editorial", "unresolved"))
assert unresolved + editorial + verified == len(after["findings"])
issues = after["studio"]["quality_issues"]
issue_text = "; ".join(f"`{row['group']}.{row['field']}`: {row['reason']}" for row in issues)
tokens_in = sum(attempt.get("input_tokens", 0) for attempt in after["attempts"])
tokens_out = sum(attempt.get("output_tokens", 0) for attempt in after["attempts"])
assert len(after["attempts"]) == 3 and after["model_values_in_preview"] == []

# --- test numbers -----------------------------------------------------------------------------
targeted = summary("AD-02-run1-pytest.log")
assert targeted.startswith("1 passed"), targeted
default_log = (LOGS / "AD-02-default-pytest.log").read_text(encoding="utf-8", errors="replace").replace("\r", "").splitlines()
assert default_log[-2] == "pytest exit=0", default_log[-3:]
default = summary("AD-02-default-pytest.log")
head = default.split(" in ")[0].replace("subtests passed", "")
counts = {word: int(number) for number, word in re.findall(r"(\d+) (passed|skipped|failed|xfailed|errors?)", head)}
passed, skipped, failed, xfailed = (counts.get(word, 0) for word in ("passed", "skipped", "failed", "xfailed"))
subtests = int(re.search(r"(\d+) subtests passed", default).group(1))
secs = re.search(r" in ([\d.]+)s", default).group(1).replace(".", ",")
collected = passed + skipped + failed + xfailed
assert (failed, xfailed, skipped) == (0, 0, 333) and passed >= 601, counts

STATUS = ("sửa bản, review bằng chứng, ký từng nhóm, duyệt QA; rồi bản cho khách, chia sẻ và phía người nhận")
RUN = "tests/browser_strategy_qa_share.py"

# --- ledger -----------------------------------------------------------------------------------
ledger = load_doc("AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)

replace_row(rows, "| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | AD-02 (`IN_PROGRESS`): đã có trạng thái sau run và phép thử nửa âm (`{RUN}`, đạt). Còn {STATUS} |"))
replace_row(rows, "| Việc kế |", f"| Việc kế | AD-02 tiếp: {STATUS}; các bước và lệnh ở phiếu mục 8 |")
replace_row(rows, "| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 12:19 đến {AT}: AD-02, phần đầu. Đọc đường QA và chia sẻ; đo trạng thái sau run; chứng minh chưa QA thì "
    f"khách không thấy gì và chia sẻ bị từ chối 409. Commit `{code[:8]}`, cộng commit ghi sổ của lượt |"))
replace_row(rows, "| Lịch |", (
    f"| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc {AT}: lời gọi vẫn trùng khít với bản sao). Hai lượt định kỳ đầu có tiến triển đã điền cột "
    "Lượt 1 và Lượt 2 ở lưu trữ phần F; còn một cột |"))
number = row_index(rows, "| Sàn test |")
old_floor = "| Sàn test | Mặc định, đo tại `5c73e4ad`: 934 phép thử thu thập, 601 đạt, 333 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (381,39 s)."
assert rows[number].startswith(old_floor)
rows[number] = (
    f"| Sàn test | Mặc định, đo tại `{code[:8]}`: {collected} phép thử thu thập, {passed} đạt, {skipped} bỏ qua, {failed} lỗi, {xfailed} xfail, "
    f"{subtests} subtest đạt ({secs} s)." + rows[number][len(old_floor):])

replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 2 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 2 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 2 | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 2 | Chỉ sau một lần rà 32; review 8 không đổi số này |")

number = row_index(rows, "**Checkpoint cho lượt kế (ghi lúc 12:07 ngày 11/12/2026).**")
rows[number] = (
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: tiếp tục AD-02 theo phiếu ở mục 8, từ bước sửa bản. Không có thao tác "
    "dang dở; cây sạch, HEAD là commit ghi sổ của dòng mới nhất ở lưu trữ phần A. Trạng thái sau run để làm đầu vào cho các bước kế đã lưu ở "
    "`$W/evidence/AD-02/after-run.json` (nhóm nội dung, một lỗi chất lượng, các câu bằng chứng chưa review). Điều kiện cần kiểm đầu lượt: "
    "`backup\\HEAD.txt` bằng `git rev-parse HEAD`, ghi lời xác nhận điểm 9 và điểm 11 của lưu trữ phần F vào dòng A của lượt đó, và điền cột "
    f"Lượt 3 của phần F. Tệp tiếp: `{RUN}`; lệnh chạy ở phiếu AD-02, trường 11. Chưa đọc: cách lập ủy quyền chuyên gia cho một campaign có run thật, và giao diện trang nhận của khách. Lab: hai container đang chạy.")

number = row_index(rows, "| AD-02 | 1 · ")
assert rows[number].endswith("| OPEN |")
rows[number] = rows[number][: -len("| OPEN |")] + "| IN_PROGRESS |"

brief_start, brief_end = row_index(rows, "### AD-02 · QA, chia sẻ đúng tài liệu của lượt chạy"), row_index(rows, "## 9. Milestone hiện tại và tiêu chí")
brief = rows[brief_start:brief_end]
replace_row(brief, "| 2. Background |", (
    "| 2. Background | AD-01 chứng minh kế hoạch Hà Nội v1 đã duyệt tạo được tài liệu Strategy ở trạng thái `submitted`. Lượt 12:19 đo trạng thái "
    "sau run (`$W/evidence/AD-02/after-run.json`): revision 1; bundle Studio ba nhóm `research`, `strategy`, `measurement` (nguồn `worker`); chưa có "
    f"chữ ký, chưa có bản cho khách; {len(issues)} lỗi chất lượng ({issue_text}); {unresolved} câu bằng chứng `unresolved`, {editorial} `editorial`, "
    f"{verified} `verified`. Chia sẻ trước QA bị từ chối 409; danh sách nhận của khách rỗng. Văn bản của mô hình nằm ở `content[\"studio\"][\"groups\"]`; "
    "bản khách xem cố ý chỉ có dữ kiện (`c3_studio.preview`). `tests/browser_strategy_qa_share.py` tạo lại cả chuỗi trong một lần chạy và có các phần "
    "dùng lại được. |"))
replace_row(brief, "| 6. Scope |", (
    "| 6. Scope | Các bước, mỗi bước một phép thử kiểm chứng: (1) bi tập sửa trường bị lỗi chất lượng, lưu ở Studio (`PATCH …/studio` với "
    "`expected_revision`), nộp lại (`POST …/submit`); (2) chuyên gia có ủy quyền trả lời từng câu `unresolved` (`POST …/content-evidence/resolutions`); "
    "(3) reviewer độc lập ký từng nhóm (`POST …/studio/approvals` với revision và digest tài sản); (4) duyệt QA (`POST …/deliverables/{id}/review`); "
    "(5) bản cho khách (`delivery_version`, bắt buộc trước khi chia sẻ) rồi lặp lại các bước trên cho revision mới; (6) chia sẻ "
    "(`POST …/deliverables/{id}/share`); (7) người nhận đọc `GET …/reviews/{rid}`, tải lại, chụp 1440 px và 390 px vào `$W/evidence/AD-02/`, lần về "
    "v1; (8) ba trường hợp dễ nhầm bị loại. |"))
replace_row(brief, "| 8. Functional requirements |", (
    "| 8. Functional requirements | Chỉ bản đã QA đúng digest mới đến tay người nhận; digest bản nhận bằng digest đã QA. Lưu, trả lời bằng chứng, ký, "
    "duyệt và chia sẻ đều từ chối (412) khi revision hoặc digest không khớp với bản đang mở. Bản v2 đang chờ duyệt, tài liệu trùng tên của campaign "
    "khác và bản tạo tay không được nhận thay cho đầu ra của WF-03. |"))
replace_row(brief, "| 9. Technical constraints |", (
    "| 9. Technical constraints | PostgreSQL lab; mô hình ghim qua loopback. Ngân sách mô hình: mỗi lần chạy phép thử là một run với ba lần gọi, khoảng "
    f"2 300 token vào; tối đa ba lần mỗi lượt. Lượt 12:19 đã dùng một lần ({num(tokens_in)} vào, {tokens_out} ra). Không sửa nguồn đóng băng. |"))
replace_row(brief, "| 11. Test requirements |", (
    "| 11. Test requirements | Phép thử đích trên PostgreSQL: `set -a; . \"$W/lab/auto.env\"; set +a; export AMC_TEST_PG=1 PYTHONPATH=. "
    f"AMC_STRATEGY_QA_EVIDENCE=\"$W/evidence/AD-02\"; \"$PY\" -X utf8 -m pytest -q -p no:cacheprovider {RUN}`. `ruff`; bộ mặc định khi đổi mã. "
    "Phép thử hành trình có tên `browser_*.py` không được bộ mặc định thu thập. |"))
replace_row(brief, "| 14. Required evidence |", (
    "| 14. Required evidence | `$W/evidence/AD-02/`: `after-run.json` (trạng thái sau run: nhóm nội dung, digest tài sản, lỗi chất lượng, các câu bằng "
    "chứng, ba lần gọi), `share-before-qa.json` (phép thử chia sẻ bị từ chối); kế tiếp: digest trước và sau QA, phản hồi bàn giao, những gì người nhận "
    "thấy sau khi tải lại, ba trường hợp bị loại, ảnh 1440 px và 390 px. |"))
number = row_index(brief, "Ghi chú: phiếu này lập ở cuối lượt AD-01")
brief[number] = (
    "Ghi chú sau khi đọc mã (lượt 2026-12-11 12:19): run tạo tài liệu với `status=\"submitted\"`, `content` gồm `client_preview`, `studio` (nguồn "
    "`worker`) và `workforce_run_id` (`app/workforce_worker.py`). `POST …/studio/approvals` đòi nhóm đã lưu, revision và digest tài sản khớp (412), "
    "người ký không phải người tạo hay người sửa, tài liệu đang `submitted`, nhóm không còn lỗi chất lượng, mọi trường đã có câu bằng chứng ở mức "
    "`verified`, `editorial` hoặc `reviewed`. `POST …/deliverables/{id}/review` đòi revision, digest và đánh giá hiện thời (412), cấm tự duyệt (403), "
    "và qua `c3_boundaries.boundary` nên phải đủ chữ ký của mọi nhóm. `POST …/deliverables/{id}/share` đòi revision và digest đã duyệt (412), trạng "
    "thái `approved` (409), và bản cho khách khi `buyer_action` đã đặt. Người nhận đọc `GET …/reviews` và `GET …/reviews/{rid}` (`digest`, `title`, "
    "`preview`, `status`). Trợ giúp có sẵn: `approve` trong `tests/test_c3_content_gate.py`, `reader` trong `tests/test_claim_desk.py`, `revision` trong "
    "`tests/knowledge_fixtures.py`; ví dụ trọn đường ký và duyệt: `tests/test_c3_studio.py::"
    "test_independent_asset_decisions_bind_to_one_submitted_revision`. `decide_span` chỉ nhận câu `unresolved` của bản đang `submitted`, người trả lời không phải người tạo hay người sửa, ủy quyền được duyệt đúng `claim_type` của câu; nguồn chọn (`handle`) phải nằm trong trích dẫn của câu, mọi định tính của nguồn phải có trong văn bản câu, nguồn không có giá hay điều kiện áp dụng. Bản cho khách của workflow Strategy có hai nhóm `client_strategy` (target, decision, activation, next_decision) và `client_measurement` (hypothesis, conversion, method), đề xuất sẵn từ `c3_customer_assets.strategy`; trường `client_*` không được chỉ là một thực thể, `conversion` phải bằng nhãn hành động người mua. Giao diện trang nhận của khách đọc được trong `tests/browser_delivery.py`: đăng nhập, `#review-panel`, câu «Chưa có phiên bản nào được chia sẻ.», nút «tiêu đề» · v«số» · Chờ khách duyệt, bản xem trong `pre`. Chưa đọc: cách lập ủy quyền chuyên gia cho campaign có run thật.")
rows[brief_start:brief_end] = brief

number = row_index(rows, "- AD-02: QA đúng revision và digest của chính tài liệu vừa tạo")
rows[number] += (f" Tiến độ (lượt 12:19): đã có phần âm, chưa QA thì khách không thấy gì và chia sẻ bị từ chối 409 (`{RUN}`). Chưa có: sửa bản, review "
                 "bằng chứng, ký, duyệt QA, bản cho khách, chia sẻ, phía người nhận.")

number = row_index(rows, "| Quan sát ở AD-01: `test_hypothesis` của Strategy lặp nguyên văn mục tiêu của kế hoạch")
assert view["groups"]["measurement"]["test_hypothesis"] == view["groups"]["strategy"]["positioning"]
rows.insert(number + 1, (
    "| Quan sát ở AD-02 (12:19): lần chạy thứ ba của model trình diễn để lại một lỗi chất lượng, `measurement.test_hypothesis` lặp nguyên văn "
    f"`strategy.positioning`; {unresolved} trong {len(after['findings'])} câu bằng chứng của tài liệu chờ chuyên gia trả lời; `research_question` vẫn lặp "
    "câu của Director | Không có bi tập sửa và chuyên gia trả lời thì không ký, không QA, không chia sẻ được | Vòng tự động (các bước 1 và 2 của AD-02) "
    "| Đang xảy ra |"))

number = row_index(rows, "| Hạng mục của vòng tự động |")
assert "38 hạng mục: DONE 3, OPEN 35, IN_PROGRESS 0, BLOCKED 0" in rows[number]
rows[number] = rows[number].replace("38 hạng mục: DONE 3, OPEN 35, IN_PROGRESS 0, BLOCKED 0", "38 hạng mục: DONE 3, OPEN 34, IN_PROGRESS 1, BLOCKED 0")
number = row_index(rows, "| Kiểm thử |")
old_test = "| Kiểm thử | Mặc định 934 phép thử: 601 đạt, 333 bỏ qua, 0 lỗi, 0 xfail."
assert rows[number].startswith(old_test), rows[number]
rows[number] = f"| Kiểm thử | Mặc định {collected} phép thử: {passed} đạt, {skipped} bỏ qua, {failed} lỗi, {xfailed} xfail." + rows[number][len(old_test):]
number = row_index(rows, "| Chi phí AI |")
assert rows[number].endswith(" |")
rows[number] = rows[number][:-2] + f". Lượt AD-02 lúc 12:19: một run, ba lần gọi, {num(tokens_in)} token vào, {tokens_out} token ra |"
replace_row(rows, "| Kế tiếp |", f"| Kế tiếp | AD-02 tiếp: {STATUS} |")
save_doc("AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load_doc("AMC-AUTO-DEV-ARCHIVE.md")
eol = eol_of(archive)
rows = archive.split(eol)

header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 12:19 đến {AT} (khi ghi sổ) | AD-02 | Lượt định kỳ thứ hai làm việc tới nơi; cột Lượt 2 của phần F đã điền. Xác nhận điểm 9 và 11 "
    f"của lượt 1: `backup\\HEAD.txt` bằng `git rev-parse HEAD` lúc 12:19. Đọc đường QA và chia sẻ và ghi vào phiếu AD-02. Viết `{RUN}`: sau khi run "
    "WF-03 trên kế hoạch Hà Nội v1 tạo tài liệu, mở bản Studio với tư cách bi tập và danh sách nhận với tư cách khách. Kết quả: tài liệu `submitted`, "
    f"revision 1, bundle Studio ba nhóm, chưa có chữ ký và bản cho khách; {len(issues)} lỗi chất lượng ({issue_text}); {len(after['findings'])} câu bằng "
    f"chứng: {verified} `verified`, {editorial} `editorial`, {unresolved} `unresolved`; không giá trị nào của mô hình nằm trong bản khách xem; chia sẻ "
    "trước QA bị từ chối 409 \"Independent QA approval is required\"; danh sách nhận của khách rỗng; hai tài liệu trùng tên vẫn `submitted`. AD-02 còn "
    f"`IN_PROGRESS`. Không đổi mã ứng dụng, không đổi nguồn đóng băng. | `{code[:8]}`, cộng commit tài liệu của dòng này | ruff sạch; phép thử đích trên "
    f"PostgreSQL lab với mô hình: `{targeted}` (một lần gọi mô hình: {num(tokens_in)} token vào, {tokens_out} ra); bộ mặc định (`AMC_TEST_PG` không đặt): "
    f"{default}; log `$W/logs/AD-02-run1-pytest.log`, `AD-02-default-pytest.log` | AD-02 tiếp |")]

header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    "| 2026-12-11 | AD-02 đi thành các phần, mỗi phần một phép thử chạy trên mô hình: trạng thái sau run và phần âm (đã xong); sửa bản, trả lời bằng "
    "chứng, ký, duyệt QA; bản cho khách, chia sẻ và phía người nhận | Đường QA đòi bi tập sửa lỗi chất lượng, chuyên gia trả lời từng câu `unresolved`, "
    "chữ ký độc lập cho mọi nhóm và bản cho khách trước khi chia sẻ; viết trọn một phép thử mà chưa thấy trạng thái thật dễ sai và tiêu ngân sách mô "
    "hình | Một phép thử trọn đường viết ngay | Mỗi phần dùng một lần gọi mô hình; tổng ba phần vừa khít ngân sách ba lần của một lượt kế "
    "| Vòng tự động, lượt AD-02 |")]

number = row_index(rows, "| Mặc định (SQLite) trên `main` tại `5c73e4ad`")
rows[number + 1:number + 1] = [
    (f"| Mặc định (SQLite) trên `main` tại `{code[:8]}`, cùng cây có `{RUN}` | {passed} đạt, {skipped} bỏ qua, {subtests} subtest đạt; {secs} s; "
     f"{collected} phép thử thu thập. Phép thử hành trình mới không thuộc bộ này. Log ở `$W/logs/AD-02-default-pytest.log` |"),
    (f"| `{RUN}` với PostgreSQL lab và mô hình ghim, trên cây của `{code[:8]}` trước khi commit | Lần 1: `{targeted}`. "
     "Log ở `$W/logs/AD-02-run1-pytest.log` |"),
]

part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
part_g = row_index(rows, "## G. Đề xuất chờ chủ dự án duyệt")
cells = {
    1: f"`{W / 'main'}`; `git status --short --branch` ra `## main`, cây sạch; `git rev-parse HEAD` = `{start_head}`",
    2: ("Đọc trọn sổ, dòng mới nhất của phần A và đoạn checkpoint. Mục 0 ghi Việc kế AD-02; `backup\\HEAD.txt` bằng HEAD lúc 12:19, tức điểm 9 và 11 "
        "của Lượt 1 được xác nhận"),
    3: "Không lệnh nào của lượt này bị ứng dụng hỏi phê duyệt (ghi lúc kết thúc lượt, sau khi đã chạy test trên PostgreSQL lab, gọi mô hình qua loopback và commit)",
    4: "`auto_lab.py run-begin --item AD-02` trả 0 và in dòng `token=` (không ghi lại); khóa: `item=AD-02`, `started=2026-12-11T12:19:32`",
    5: "Mục 0: Việc kế AD-02; mục 9: AD-02 là bước kế của M1 sau AD-01 đã đóng; mục 11 không có blocker hay lỗi bậc 1 đến 3",
    6: (f"`{RUN}` mới, commit `{code[:8]}`; sổ mục 0, 7, 8, 9, 11, 12; lưu trữ phần A, B, D, F (commit tài liệu của dòng A này). Hạng mục để "
        "`IN_PROGRESS`, chưa DONE"),
    7: (f"`ruff` sạch. Phép thử đích trên PostgreSQL lab với mô hình ghim: `{targeted}`. Bộ mặc định, `AMC_TEST_PG` không đặt: {default}. "
        "Log `$W/logs/AD-02-run1-pytest.log`, `AD-02-default-pytest.log`"),
    8: "Mục 0 (AD-02 IN_PROGRESS, bộ đếm, sàn test mới); phần A dòng 12:19; `$W/evidence/AD-02/after-run.json`, `share-before-qa.json`",
    9: ('`auto_backup.py --folder "$W/backup"` chạy sau commit ghi sổ cuối cùng; kết quả đối chiếu `HEAD.txt` với `git rev-parse HEAD` ghi ở '
        '`$W/evidence/AD-02/close-receipt.txt` (tệp ngoài repo, viết sau commit này)'),
    10: ("Trước `run-end`: khóa còn đúng `item`, `started` và token của lượt này; nhả khóa sau commit và sao lưu; kết quả ở "
         "`$W/evidence/AD-02/close-receipt.txt`"),
    11: ("Lượt này đọc sổ, lưu trữ và đoạn checkpoint của lượt 1 trước khi làm và dùng chúng để chọn AD-02. Hội thoại vẫn còn lịch sử, nên "
         "chưa chứng minh được người tiếp quản không cần lịch sử đó. Lượt kế xác nhận ở dòng A của nó"),
    12: "Không cần: từ lúc lấy khóa 12:19 đến lúc nhả khóa chỉ có lệnh của vòng tự động",
}
for number, cell in cells.items():
    index = [i for i in range(part_f, part_g) if rows[i].startswith(f"| {number}. ")]
    assert len(index) == 1 and rows[index[0]].endswith(" | | |"), (number, index)
    rows[index[0]] = rows[index[0]][: -len(" | | |")] + " | " + cell + " | |"
save_doc("AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))

print("code commit:", code)
print("document:", doc["id"], "| digest:", doc["content_digest"], "| body chars:", len(doc["body"]))
print("issues:", issues)
print("findings: verified", verified, "editorial", editorial, "unresolved", unresolved, "of", len(after["findings"]))
print("tokens:", tokens_in, tokens_out)
print("targeted:", targeted, "| default:", default, "| collected", collected)
