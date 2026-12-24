"""Record the AD-01 run in the ledger and the archive.

Run once, after the test commit and the default suite. Every ID, digest and count is read from the evidence
files, the logs and git, so nothing is copied by hand.

Usage: ad01_docs.py <HH:MM when the ledger is written>
"""

import json
import re
import subprocess
import sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
DOCS = W / "main" / "docs"
EVID = W / "evidence" / "AD-01"
LOGS = W / "logs"
AT = sys.argv[1]
assert re.fullmatch(r"\d\d:\d\d", AT), AT


def git(*args):
    return subprocess.run(["git", *args], cwd=W / "main", check=True, capture_output=True, text=True).stdout.strip()


def load(name):
    return json.loads((EVID / name).read_text(encoding="utf-8"))


def tokens(record):
    return (
        sum(attempt.get("input_tokens", 0) for attempt in record["attempts"]),
        sum(attempt.get("output_tokens", 0) for attempt in record["attempts"]),
    )


def seconds(value):
    return f"{value:.3f}".replace(".", ",") + " s"


def summary(name):
    """Last pytest summary line of a log."""
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace").replace("\r", "")
    hits = re.findall(r"^(\d+ (?:passed|failed|error|skipped)[^\n]*)$", text, flags=re.M)
    assert hits, name
    return hits[-1].strip()


def load_doc(name):
    with (DOCS / name).open(encoding="utf-8", newline="") as stream:
        return stream.read()


def eol_of(text):
    assert ("\r\n" in text) == ("\r" in text)  # one kind of line ending per document
    return "\r\n" if "\r\n" in text else "\n"


def save_doc(name, text):
    stray = [line[:60] for line in text.splitlines() if line.startswith("|") and not line.endswith("|")]
    assert not stray, (name, stray)  # every table row closes its last cell
    with (DOCS / name).open("w", encoding="utf-8", newline="") as stream:
        stream.write(text)


def row_index(rows, prefix):
    hits = [number for number, line in enumerate(rows) if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]


def replace_row(rows, prefix, new):
    rows[row_index(rows, prefix)] = new


code = git("rev-parse", "HEAD")
start_head = git("rev-parse", "8c961ab5")
assert git("branch", "--show-current") == "main"

# --- facts of the kept first return ---------------------------------------------------------
first = load("first-return-2026-12-11T1147/first-return.json")
second = load("first-return.json")
before = load("first-return-2026-12-11T1147/approved-before-commission.json")
plan = before["approved_plan"]
run, doc, commission = first["run"], first["document"], first["commission"]
assert (run["state"], doc["status"], run["deliverable_id"]) == ("awaiting_qa", "submitted", doc["id"])
assert (commission["plan_id"], commission["revision"], commission["plan_digest"]) == (plan["id"], plan["revision"], plan["digest"])
assert commission["manifest_digest"] == before["manifest"]["digest"] == plan["manifests"]["strategy"]["digest"]
assert (plan["duration_days"], plan["status"]) == (14, "approved")
assert commission["duration_days"] == 14 and second["commission"]["plan_digest"] != plan["digest"]
ledger_text = load_doc("AMC-AUTO-DEV-LEDGER.md")
assert f'mục tiêu "{plan["objective"]}", thời hạn 14 ngày' in ledger_text  # the criterion in section 9 names this objective
director, research, strategy = (attempt["raw_output"] for attempt in first["attempts"])
assert strategy["test_hypothesis"] == plan["objective"]
assert research["research_question"] == director["primary_assignment"]
assert not strategy["rationale"].endswith((".", "!", "?"))
model_values = [value for part in (director, research, strategy) for value in part.values() if isinstance(value, str)]
present = [value for value in model_values if value and value in doc["body"]]
assert present == [doc["title"]] and strategy["positioning"] == doc["title"], present  # the title is the product name, not model work
assert first["model"]["model_sha256"] == second["model"]["model_sha256"]
nodes = [entry["node_id"] for entry in run["journal"]]
outcomes = {entry["outcome"] for entry in run["journal"]}
assert nodes == ["director", "n01", "n02"] and outcomes == {"ok"}, (nodes, outcomes)
assert [entry["attempt"] for entry in run["journal"]] == [1, 1, 1]
first_in, first_out = (f"{value:,}".replace(",", " ") for value in tokens(first))  # the ledger writes thousands with a space
second_in, second_out = (f"{value:,}".replace(",", " ") for value in tokens(second))

# --- test numbers -----------------------------------------------------------------------------
s1, s2, s3 = (summary(f"AD-01-run{number}-pytest.log") for number in (1, 2, 3))
assert s2.startswith("1 failed") and s3.startswith("1 passed"), (s2, s3)
default_log = (LOGS / "AD-01-default-pytest.log").read_text(encoding="utf-8", errors="replace").replace("\r", "").splitlines()
assert default_log[-2] == "pytest exit=0", default_log[-3:]
default = summary("AD-01-default-pytest.log")
head = default.split(" in ")[0].replace("subtests passed", "")
counts = {word: int(number) for number, word in re.findall(r"(\d+) (passed|skipped|failed|xfailed|errors?)", head)}
passed, skipped, failed, xfailed = (counts.get(word, 0) for word in ("passed", "skipped", "failed", "xfailed"))
subtests = int(re.search(r"(\d+) subtests passed", default).group(1))
secs = re.search(r" in ([\d.]+)s", default).group(1)
collected = passed + skipped + failed + xfailed
assert (failed, xfailed, skipped) == (0, 0, 333) and passed >= 601, counts  # the new journey file is not collected by default
assert "python_files" not in (W / "main" / "pyproject.toml").read_text(encoding="utf-8")

# --- ledger -----------------------------------------------------------------------------------
ledger = load_doc("AMC-AUTO-DEV-LEDGER.md")
ledger_eol = eol_of(ledger)
rows = ledger.split(ledger_eol)

replace_row(rows, "| Việc kế |", "| Việc kế | AD-02: QA, chia sẻ đúng tài liệu của lượt chạy; từ bản người nhận lần về v1 sau khi tải lại; phiếu nháp ở mục 8 |")
replace_row(rows, "| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 11:43 đến {AT}: AD-01, lượt định kỳ đầu tiên làm việc tới nơi. Mô hình ghim tạo tài liệu Strategy đầu tiên "
    f"từ kế hoạch Hà Nội v1 đã duyệt; tài liệu đang chờ QA. Commit `{code[:8]}`, cộng commit ghi sổ của lượt |"))
replace_row(rows, "| Lịch |", (
    "| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc 11:56: lời gọi vẫn trùng khít với bản sao). Lượt định kỳ đầu có tiến triển (11:43) "
    "đã điền cột Lượt 1 ở lưu trữ phần F; còn hai cột |"))
number = row_index(rows, "| Sàn test |")
old_floor = "| Sàn test | Mặc định, đo tại `c8a0668`: 934 phép thử thu thập, 601 đạt, 333 bỏ qua, 0 lỗi, 0 xfail."
assert rows[number].startswith(old_floor)
rows[number] = (
    f"| Sàn test | Mặc định, đo tại `{code[:8]}`: {collected} phép thử thu thập, {passed} đạt, {skipped} bỏ qua, {failed} lỗi, {xfailed} xfail, "
    f"{subtests} subtest đạt ({secs.replace('.', ',')} s). Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`; phép thử hành trình như "
    "`tests/browser_strategy_model_return.py` phải chạy đích danh với lab (AD-38). Giữa commit của sàn và HEAD chỉ có commit tài liệu thì sàn vẫn "
    "mô tả HEAD (lưu trữ phần B)." + rows[number][len(old_floor):])

replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 1 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 1 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 1 | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 1 | Chỉ sau một lần rà 32; review 8 không đổi số này |")

number = row_index(rows, "| AD-01 | 1 · ")
assert rows[number].endswith("| OPEN |")
rows[number] = rows[number][: -len("| OPEN |")] + "| DONE |"
number = row_index(rows, "| AD-37 | 4 · ")
assert rows[number].endswith("| OPEN |")
rows.insert(number + 1, (
    "| AD-38 | 4 · Kiểm kê các tệp phép thử mà bộ mặc định không thu thập vì tên không theo mẫu `test_*.py`. Đo ngày 11/12/2026: 129 tệp, "
    "trong đó 22 tệp có hàm test với 29 hàm; đối chiếu với `.github/workflows/ci.yml` "
    "| Bảng tệp → số phép thử → có trong `ci.yml` hay không → lệnh chạy cục bộ; tệp chưa có cổng nào được nêu | OPEN |"))

start = row_index(rows, "### AD-01 · Lượt chạy mô hình địa phương đầu tiên")
end = row_index(rows, "## 9. Milestone hiện tại và tiêu chí")
brief = rows[start:end]
assert brief[-1] == "" and brief[-2].startswith("Ghi chú sau khi đọc mã"), brief[-2:]
AD02 = """### AD-02 · QA, chia sẻ đúng tài liệu của lượt chạy

Ưu tiên bậc 4, milestone M1. Cần AD-01 (đã xong). Rủi ro: QA hoặc chia sẻ nhầm bản chưa duyệt, bản v2 đang chờ duyệt, tài liệu trùng tên của campaign khác, hoặc bản tạo tay.

| Trường | Nội dung |
|---|---|
| 1. Task ID | AD-02. |
| 2. Background | AD-01 chứng minh kế hoạch Hà Nội v1 đã duyệt tạo được một tài liệu Strategy ở trạng thái `submitted` (chờ QA). `tests/browser_strategy_model_return.py` tạo lại cả chuỗi trong một lần chạy và có các phần dùng lại được (`PlanLab`, `drive`, `model_facts`). Chưa biết `document.content` có khóa nào giữ các trường của mô hình, vì AD-01 chỉ lưu `client_preview`. |
| 3. Business objective | Người nhận tài liệu mở đúng bản đã QA của mục tiêu và thời hạn 14 ngày của v1, truy ngược được về kế hoạch đã duyệt; bản chưa duyệt hoặc bản nhầm bị loại. |
| 4. Canonical references | Dòng AD-02 ở mục 9 của sổ; `app/c3_studio_routes.py` (`PATCH ""` và `POST /approvals`); `app/c3_strategy_handoff.py` (`GET` và `POST /content-handoff`); `app/campaign_operations.py` (kiểm chữ ký QA); `app/c3_evidence_review.py`; `tests/test_c3_studio.py`; `tests/browser_delivery.py`; `tests/browser_strategy_provenance.py`; `tests/browser_strategy_model_return.py`. |
| 5. Current baseline commit | `main` tại commit ghi ở mục 0. |
| 6. Scope | Đọc và ghi lại đường đi của QA và chia sẻ. Viết phép thử kế bên phép thử của AD-01: QA đúng revision và digest của tài liệu vừa tạo; bàn giao qua API của ứng dụng; người nhận tải lại rồi mở tài liệu; kiểm ba trường hợp dễ nhầm ở mục 9. Chụp 1440 px và 390 px vào `$W/evidence/AD-02/`. |
| 7. Non-scope | Sửa prompt, adapter, manifest, nguồn đóng băng; đổi quy tắc QA; mô hình khác; môi trường thật; ghi bằng chứng truy nguồn vào tài liệu (AD-03). |
| 8. Functional requirements | Chỉ bản đã QA đúng digest mới đến tay người nhận; digest bản nhận bằng digest đã QA; bản v2 đang chờ duyệt, tài liệu trùng tên của campaign khác và bản tạo tay không được nhận thay cho đầu ra của WF-03. |
| 9. Technical constraints | PostgreSQL lab; mô hình ghim qua loopback. Ngân sách mô hình: mỗi lần chạy phép thử là một run với ba lần gọi, khoảng @@FIRST_IN@@ token vào; chạy thử tối đa ba lần. Không sửa nguồn đóng băng. |
| 10. Acceptance criteria | Như dòng AD-02 ở mục 9. |
| 11. Test requirements | Phép thử đích trên PostgreSQL; `ruff`; bộ mặc định khi đổi mã. Phép thử hành trình có tên `browser_*.py` không được bộ mặc định thu thập: chạy đích danh với lab và ghi đúng lệnh chạy ở đây. |
| 12. Security requirements | Chỉ dữ liệu tổng hợp; người nhận thử nghiệm nhận qua đúng đường của ứng dụng; không bí mật trong bằng chứng và ảnh chụp. |
| 13. Documentation requirements | Lưu trữ phần A; mục 0, 9 và 12 của sổ; sau AD-03 mới sửa ROADMAP và HANDOFF. |
| 14. Required evidence | `$W/evidence/AD-02/`: digest trước và sau QA, phản hồi bàn giao, những gì người nhận thấy sau khi tải lại, ba trường hợp bị loại; ảnh 1440 px và 390 px. |
| 15. Stop, rollback, handoff | Dừng khi cần quyền mới hoặc phải sửa nguồn đóng băng, hoặc sau ba lượt thất bại. Hoàn nguyên bằng `git checkout`. Bàn giao cho AD-03. |

Ghi chú: phiếu này lập ở cuối lượt AD-01 theo các điểm vào thấy được khi đọc mã; thân các hàm QA và chia sẻ chưa đọc. Lượt kế đọc mã trước, rồi bổ sung trường 6, 8 và 11.
""".replace("@@FIRST_IN@@", str(first_in))
rows[start:end] = AD02.split("\n")

number = row_index(rows, "- AD-01: WF-03 thực sự dùng kế hoạch Hà Nội v1")
rows[number] += (f" Đạt ở lượt định kỳ 2026-12-11 lúc 11:43: ba lần gọi mô hình, {first_in} token vào, {first_out} token ra, "
                 "phí nhà cung cấp 0; chi tiết ở lưu trữ phần E.")
number = row_index(rows, "Đã có bằng chứng: plan v1 → brief")
rows[number] += (" Kế tiếp theo (AD-01): worker pool đã thực thi run đó trên mô hình ghim, ba checkpoint, tài liệu `submitted` chờ QA; "
                 "digest kế hoạch và manifest trên run bằng với biên nhận xếp việc (`tests/browser_strategy_model_return.py`; `$W/evidence/AD-01`).")

number = row_index(rows, 'Dòng "Bật lại lịch tự động" đã xong')
rows[number + 1:number + 1] = ["", ('Dòng "Duyệt quyền cho lệnh của lịch nếu ứng dụng hỏi": đã quan sát ở lượt định kỳ 11:43 ngày 11/12/2026, '
                                    'không lệnh nào bị hỏi phê duyệt; tiếp tục ghi ở lưu trữ phần F.')]

number = row_index(rows, "| Chưa có lượt định kỳ nào làm việc tới nơi; ứng dụng có thể hỏi cấp quyền")
assert rows[number].endswith("| Chưa rõ |")
rows[number] = rows[number][: -len("Chưa rõ |")] + "Đã quan sát ở lượt định kỳ 11:43: không lệnh nào bị hỏi phê duyệt (lưu trữ phần F, điểm 3); tiếp tục ghi ở hai lượt kế |"
number = row_index(rows, "| Lịch đã bật lại nhưng chưa có lượt định kỳ nào làm việc tới nơi")
assert rows[number].endswith("| Đang xảy ra |")
rows[number] = rows[number][: -len("Đang xảy ra |")] + "Đã xử lý: lượt định kỳ 11:43 làm việc tới nơi, ghi ở cột Lượt 1 của lưu trữ phần F |"
number = row_index(rows, "| Model trình diễn Qwen2.5-0.5B cho đầu ra chưa đủ chất lượng nghề nghiệp")
rows.insert(number + 1, (
    "| Quan sát ở AD-01: `test_hypothesis` của Strategy lặp nguyên văn mục tiêu của kế hoạch, `research_question` lặp nguyên văn "
    f"`primary_assignment` của Director, `rationale` cụt câu; `client_preview` ({len(doc['body'])} ký tự) gồm tiêu đề, phạm vi và số liệu sản phẩm, "
    "các trường của mô hình không xuất hiện trong đó (riêng `positioning` trùng đúng tên sản phẩm nên không phân biệt được bằng chữ) "
    "| Tài liệu đến tay người nhận có thể không chứa phần việc của mô hình "
    "| Vòng tự động (AD-02 kiểm các khóa còn lại của `document.content`); chủ dự án (chọn model) | Mở |"))
rows.insert(number + 2, (
    "| Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`. 22 tệp phép thử khác (29 hàm test, gồm phép thử của AD-01) chỉ chạy khi gọi đích danh; "
    "`browser_strategy_provenance.py` và `browser_strategy_model_return.py` chưa có trong `ci.yml`. CI GitHub chưa chạy trên commit nào của vòng "
    "tự động vì chưa push | Hành trình trình duyệt hỏng mà bộ mặc định vẫn xanh; chỉ phát hiện khi có người chạy đích danh "
    "| Vòng tự động (AD-38); chủ dự án (push để CI chạy) | Mở |"))

number = row_index(rows, "| Hạng mục của vòng tự động |")
assert "37 hạng mục: DONE 2, OPEN 35" in rows[number]
rows[number] = rows[number].replace("37 hạng mục: DONE 2, OPEN 35", "38 hạng mục: DONE 3, OPEN 35")
number = row_index(rows, "| Kiểm thử |")
assert rows[number].startswith(f"| Kiểm thử | Mặc định {collected} phép thử: {passed} đạt, {skipped} bỏ qua, {failed} lỗi, {xfailed} xfail. Cả {skipped} phép bỏ qua cần PostgreSQL."), rows[number]
assert rows[number].endswith(" |")
rows[number] = rows[number][:-2] + ". Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |"
replace_row(rows, "| Chi phí AI |", (
    "| Chi phí AI | Phí nhà cung cấp 0. Lượt AD-01 gọi mô hình hai lần, mỗi lần một run với ba lần gọi: lần trả về đầu "
    f"{first_in} token vào, {first_out} token ra, {seconds(first['runtime_s'])}; lần xác nhận {second_in} vào, {second_out} ra, "
    f"{seconds(second['runtime_s'])}. Chất lượng đầu ra chưa đo ở đây (AD-25) |"))
replace_row(rows, "| Kế tiếp |", "| Kế tiếp | AD-02 |")
save_doc("AMC-AUTO-DEV-LEDGER.md", ledger_eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load_doc("AMC-AUTO-DEV-ARCHIVE.md")
archive_eol = eol_of(archive)
rows = archive.split(archive_eol)

header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 11:43 đến {AT} (khi ghi sổ) | AD-01 | Lượt định kỳ đầu tiên làm việc tới nơi; cột Lượt 1 của phần F đã điền. "
    "Viết `tests/browser_strategy_model_return.py`: kế hoạch Hà Nội v1 đã duyệt được xếp run WF-03 qua API, rồi worker pool với LOGIN hạn chế, "
    "chỉ được route cho campaign của kế hoạch, gọi mô hình ghim qua loopback. Chạy ba lần: lần 1 lỗi của phép thử (dùng `with` với lớp không hỗ trợ), "
    f"chưa xếp run; lần 2 ra lần trả về đầu hợp lệ (run `{run['id'][:8]}`, `awaiting_qa`, {run['checkpoint_count']} checkpoint, tài liệu "
    f"`{doc['id'][:8]}` ở trạng thái `submitted`) nhưng phép thử mong đợi nhầm tên trạng thái; lần 3 đạt sau khi sửa. Giữ lần trả về đầu ở "
    "`$W/evidence/AD-01/first-return-2026-12-11T1147/`. Không đổi mã ứng dụng, không đổi nguồn đóng băng; fingerprint không đổi. "
    f"| `{code[:8]}`, cộng commit tài liệu của dòng này | ruff sạch; phép thử đích trên PostgreSQL lab với mô hình: lần 1 `{s1}`, lần 2 `{s2}`, "
    f"lần 3 `{s3}`; bộ mặc định (`AMC_TEST_PG` không đặt): {default}; log `$W/logs/AD-01-run1-pytest.log`, `AD-01-run2-pytest.log`, "
    "`AD-01-run3-pytest.log`, `AD-01-default-pytest.log` | AD-02 |")]

number = row_index(rows, "Lượt định kỳ của lịch chưa có lượt nào làm việc tới nơi:")
rows[number + 1:number + 1] = ["", ("Lượt định kỳ lúc 11:43 ngày 11/12/2026 là lượt định kỳ đầu tiên làm việc tới nơi (AD-01), sau khi chủ dự án duyệt "
                                    "phần G. Không lệnh nào trong lượt đó bị ứng dụng hỏi phê duyệt. Cột Lượt 1 của phần F ghi chứng cứ; "
                                    "lượt kế xác nhận việc kế thừa ở dòng A của nó.")]

header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [
    ("| 2026-12-11 | Sàn test ở mục 0 mô tả cả HEAD sau các commit chỉ đổi tài liệu: khi không tệp nào dưới `app/`, `tests/`, `migrations/`, "
     "`scripts/`, `catalog/` và hai tệp requirements đổi giữa commit của sàn và HEAD thì không phải chạy bộ mặc định trước khi sửa mã "
     "| Mục 5 bước 7 yêu cầu chạy bộ mặc định trước khi sửa mã nếu HEAD khác commit của sàn; mỗi lượt kết thúc bằng một commit ghi sổ, "
     "nên hiểu theo từng chữ buộc chạy bộ mặc định hai lần mỗi lượt | Hiểu theo từng chữ: chạy bộ mặc định trước mỗi lượt có sửa mã "
     "| Thay đổi chỉ nằm ở tài liệu nhưng vẫn ảnh hưởng tới test | Vòng tự động, lượt AD-01; chủ dự án có thể bác |"),
    ("| 2026-12-11 | AD-01 đóng bằng lần trả về đầu của lần chạy thứ hai (11:47); lần chạy thứ ba chỉ để xác nhận phép thử đã sửa "
     "| Phiếu AD-01 trường 11: giữ lần trả về đầu, không chạy lại chỉ để có kết quả đẹp hơn; lần 1 chưa xếp run nên lần 2 mới là lần đầu có run "
     "| Lấy kết quả của lần xác nhận làm lần trả về đầu | Mỗi lần chạy tạo dữ liệu tổng hợp mới, nên AD-02 phải tạo run riêng "
     "chứ không QA tài liệu của AD-01 | Vòng tự động |"),
]

number = row_index(rows, "| Mặc định (SQLite) trên `main` tại `c8a0668`")
rows[number + 1:number + 1] = [
    (f"| Mặc định (SQLite) trên `main` tại `{code[:8]}`, cùng cây có `tests/browser_strategy_model_return.py` | {passed} đạt, {skipped} bỏ qua, "
     f"{subtests} subtest đạt; {secs.replace('.', ',')} s; {collected} phép thử thu thập. Phép thử mới không thuộc bộ này vì tên tệp không theo mẫu `test_*.py`. "
     "Log ở `$W/logs/AD-01-default-pytest.log` |"),
    (f"| `tests/browser_strategy_model_return.py` với PostgreSQL lab và mô hình ghim, trên cây của `{code[:8]}` trước khi commit | Lần 3: `{s3}`; "
     "lần 2: `" + s2 + "` vì phép thử mong đợi nhầm trạng thái `awaiting_qa` thay vì `submitted`; lần 1: lỗi của phép thử. "
     "Log ở `$W/logs/AD-01-run1-pytest.log` đến `AD-01-run3-pytest.log` |"),
]

closed = brief[:-1]
closed[row_index(closed, "| 5. Current baseline commit |")] = brief[row_index(brief, "| 5. Current baseline commit |")].replace(
    "`main` tại commit ghi ở mục 0", f"`main` tại `{start_head}` (đầu lượt định kỳ 11:43)")
number = row_index(closed, "| 11. Test requirements |")
assert closed[number].endswith(" |")
closed[number] = closed[number][:-2] + (
    " Phép thử không thuộc bộ mặc định vì tên tệp không theo mẫu `test_*.py`, giống các hành trình trình duyệt khác; chạy đích danh với lab bằng: "
    "`set -a; . \"$W/lab/auto.env\"; set +a; export AMC_TEST_PG=1 PYTHONPATH=. AMC_STRATEGY_MODEL_EVIDENCE=\"$W/evidence/AD-01\"; "
    "\"$PY\" -X utf8 -m pytest -q -p no:cacheprovider tests/browser_strategy_model_return.py`. "
    "Kết quả: ba lần chạy; lần 1 lỗi của phép thử trước khi xếp run, lần 2 ra lần trả về đầu nhưng phép thử sai tên trạng thái, lần 3 đạt. |")
replace_row(closed, "| 14. Required evidence |", (
    "| 14. Required evidence | `$W/evidence/AD-01/first-return-2026-12-11T1147/`: `approved-before-commission.json` (kế hoạch đã duyệt, manifest, "
    "phê duyệt, digest của registry), `queue-response.json` (phản hồi API và run trước khi thực thi), `first-return.json` (run, commission, biên nhận, "
    "ba lần gọi với đầu ra thô, dòng đọc lại từ DB, tài liệu). Ba tệp cùng tên ở `$W/evidence/AD-01/` là của lần xác nhận lúc 11:49. "
    "Log ở `$W/logs/AD-01-run1-pytest.log` đến `AD-01-run3-pytest.log` |"))
budget = f"{run['budget_microusd']:,}".replace(",", " ")
results = (
    "**Kết quả (lượt định kỳ 2026-12-11, 11:43).** "
    f"Run `{run['id']}` thực thi workflow `{first['registry']['workflow']}` cho kế hoạch `{plan['id']}` revision {plan['revision']}, "
    f"digest `{plan['digest']}`; manifest `{commission['manifest_id']}`, digest `{commission['manifest_digest']}`, bằng digest của manifest "
    "trong kế hoạch đã duyệt và bằng biên nhận trước khi xếp việc. "
    f"Run kết thúc `awaiting_qa` với {run['checkpoint_count']} checkpoint (director, research, strategy; mỗi nút một lần thử, đều `ok`), "
    f"ngân sách {budget} microUSD, " + (
        "không có lỗi ghi trên run" if run["last_error"] is None else f"lỗi gần nhất: {run['last_error']}") + ". "
    f"Tài liệu `{doc['id']}` ở trạng thái `{doc['status']}`, QA revision {doc['qa_revision']}, digest `{doc['digest']}`. "
    f"Mô hình: sha256 `{first['model']['model_sha256']}` (bằng digest ghim), build `{first['model']['build']}`, qua loopback. "
    f"Lần trả về đầu: {first_in} token vào, {first_out} token ra, {seconds(first['runtime_s'])}. "
    f"Lần xác nhận lúc 11:49: run `{second['run']['id']}`, tài liệu `{second['document']['id']}`, {second_in} vào, {second_out} ra, "
    f"{seconds(second['runtime_s'])}; đây là một kế hoạch tổng hợp khác nên digest khác, digest kế hoạch và manifest vẫn khớp với biên nhận của nó."
)
challenge = (
    "**Thách thức dành cho người phản biện.** "
    "(1) Mô hình là model trình diễn 0.5B: `test_hypothesis` của Strategy lặp nguyên văn mục tiêu của kế hoạch, `research_question` lặp nguyên văn "
    "`primary_assignment` của Director, `rationale` cụt câu; chất lượng chưa đo. "
    f"(2) `client_preview` dài {len(doc['body'])} ký tự: tiêu đề, phạm vi và số liệu sản phẩm; các trường của mô hình không xuất hiện trong đó, "
    "riêng `positioning` lần đầu trùng đúng tên sản phẩm nên không phân biệt được bằng chữ. "
    "Bằng chứng chỉ lưu `client_preview`, nên chưa kết luận được các trường của mô hình có nằm ở khóa khác của `document.content` hay không; "
    "AD-02 kiểm tra điều này trước. "
    "(3) Chỉ hai lần chạy tới nơi, trên cùng một fixture, mỗi lần một kế hoạch tổng hợp mới; chưa nói được gì về độ ổn định (AD-25). "
    "(4) Worker trong phép thử là tiến trình pytest tự lấy việc và gọi mô hình; chưa chứng minh một tiến trình worker chạy nền riêng nhặt được việc này. "
    "(5) Phép thử không được bộ mặc định thu thập (tên tệp `browser_*.py`), nên bộ mặc định không canh dòng này; phải chạy đích danh với lab. "
    "CI GitHub chưa chạy trên commit nào của vòng tự động. "
    "(6) Chưa có người nhận xem, chưa QA, chưa chia sẻ (AD-02). "
    "Mức đạt: L3 trong phòng lab cho mắt xích kế hoạch đã duyệt → run → tài liệu chờ QA; không phải nghiệm thu nghiệp vụ."
)
part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
rows[part_f:part_f] = closed + ["", results, "", challenge, ""]
part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
part_g = row_index(rows, "## G. Đề xuất chờ chủ dự án duyệt")
cells = {
    1: f"`{W / 'main'}`; `git status --short --branch` ra `## main`, cây sạch; `git rev-parse HEAD` = `{start_head}`",
    2: "Đọc trọn sổ và dòng mới nhất của phần A. Mục 0 ghi Việc kế AD-01, không có hạng mục đang làm; chọn AD-01 theo phiếu ở mục 8 và tiêu chí ở mục 9",
    3: "Không lệnh nào của lượt này bị ứng dụng hỏi phê duyệt (ghi lúc kết thúc lượt, sau khi đã chạy test trên PostgreSQL lab, gọi mô hình qua loopback và commit)",
    4: "`auto_lab.py run-begin --item AD-01` trả 0 và in dòng `token=` (không ghi lại); `run-status`: `item=AD-01`, `started=2026-12-11T11:43:40`",
    5: "Mục 0: Việc kế AD-01; mục 9: M1 bắt đầu bằng AD-01; mục 11 không có blocker hay lỗi bậc 1 đến 3",
    6: (f"`tests/browser_strategy_model_return.py` mới, commit `{code[:8]}`; sổ mục 0, 7, 8, 9, 10, 11, 12 (thêm hạng mục AD-38); "
        "lưu trữ phần A, B, D, E, F (commit tài liệu của dòng A này)"),
    7: (f"`ruff` sạch. Phép thử đích trên PostgreSQL lab với mô hình ghim: lần 1 `{s1}` (lỗi của phép thử, chưa xếp run), lần 2 `{s2}` "
        f"(phép thử mong đợi nhầm trạng thái), lần 3 `{s3}`. Bộ mặc định, `AMC_TEST_PG` không đặt: {default}. "
        "Log `$W/logs/AD-01-run1-pytest.log`, `AD-01-run2-pytest.log`, `AD-01-run3-pytest.log`, `AD-01-default-pytest.log`"),
    8: (f"Mục 0 (Việc kế AD-02, bộ đếm, sàn test mới); phần A dòng 11:43; `$W/evidence/AD-01/` và `$W/evidence/AD-01/first-return-2026-12-11T1147/`, "
        "mỗi thư mục ba tệp"),
    9: ('`auto_backup.py --folder "$W/backup"` chạy sau commit ghi sổ cuối cùng; kết quả đối chiếu `HEAD.txt` với `git rev-parse HEAD` ghi ở '
        '`$W/evidence/AD-01/close-receipt.txt` (tệp ngoài repo, viết sau commit này)'),
    10: ("Trước `run-end`: `run-status` còn đúng `item`, `started` và token của lượt này; nhả khóa sau commit và sao lưu; kết quả ở "
         "`$W/evidence/AD-01/close-receipt.txt`"),
    11: ("Lượt kế bắt đầu từ commit cuối của lượt này trên `main`; mục 0 ghi Việc kế AD-02 và phiếu nháp ở mục 8; phép thử của AD-01 dùng lại được. "
         "Lượt kế xác nhận ở dòng A của nó"),
    12: "Không cần: từ lúc lấy khóa 11:43 đến lúc nhả khóa chỉ có lệnh của vòng tự động",
}
for number, cell in cells.items():
    index = [i for i in range(part_f, part_g) if rows[i].startswith(f"| {number}. ")]
    assert len(index) == 1 and rows[index[0]].endswith(" | | | |"), (number, index)
    rows[index[0]] = rows[index[0]][: -len(" | | | |")] + " | " + cell + " | | |"
save_doc("AMC-AUTO-DEV-ARCHIVE.md", archive_eol.join(rows))

print("code commit:", code)
print("first return:", run["id"], doc["id"], first_in, first_out, seconds(first["runtime_s"]))
print("confirmation:", second["run"]["id"], second["document"]["id"], second_in, second_out, seconds(second["runtime_s"]))
print("targeted:", s1, "|", s2, "|", s3)
print("default:", default, "| collected", collected)
