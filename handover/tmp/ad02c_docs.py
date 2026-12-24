"""Record the fourth scheduled run (AD-02: customer page verified, plan-context test written RED) in the ledger and archive.

Run once, after the test commit and the default suite. IDs, digests and counts come from the evidence files,
the logs and git; nothing is copied by hand.

Usage: ad02c_docs.py <HH:MM when the ledger is written>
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
start_head = git("rev-parse", "6bd6d757")
assert git("branch", "--show-current") == "main"

# --- facts ------------------------------------------------------------------------------------
after = load("after-run.json")
page = load("recipient-page.json")
red = load("plan-context.json")
shots = sorted(p.name for p in (EVID / "recipient").glob("*.png"))
assert red["review"] is None and red["opened"] is None and set(red["expected"]) == {"id", "revision", "digest", "objective", "target_outcome", "duration_days"}
assert red["expected"]["duration_days"] == 14 and red["expected"]["revision"] == 1
read = " ".join(page["reads"]["reloaded"].split())
assert page["page_errors"] == [] and red["expected"]["objective"] not in read and "14" not in read and len(shots) == 8
tokens_in = sum(a.get("input_tokens", 0) for a in after["attempts"])
tokens_out = sum(a.get("output_tokens", 0) for a in after["attempts"])
assert len(after["attempts"]) == 3

green, red_log = summary("AD-02-run5-pytest.log"), summary("AD-02-red-plan-pytest.log")
assert green.startswith("1 passed") and red_log.startswith("1 failed"), (green, red_log)
default_log = (LOGS / "AD-02c-default-pytest.log").read_text(encoding="utf-8", errors="replace").replace("\r", "").splitlines()
assert default_log[-2] == "pytest exit=0", default_log[-3:]
default = summary("AD-02c-default-pytest.log")
head = default.split(" in ")[0].replace("subtests passed", "")
counts = {word: int(number) for number, word in re.findall(r"(\d+) (passed|skipped|failed|xfailed|errors?)", head)}
passed, skipped, failed, xfailed = (counts.get(word, 0) for word in ("passed", "skipped", "failed", "xfailed"))
subtests = int(re.search(r"(\d+) subtests passed", default).group(1))
secs = re.search(r" in ([\d.]+)s", default).group(1).replace(".", ",")
collected = passed + skipped + failed + xfailed
assert (failed, xfailed, skipped) == (0, 0, 333) and passed >= 601, counts

TEST = "tests/browser_strategy_qa_share.py"
NEXT = ("triển khai khối «Kế hoạch đã duyệt» trong bản chia sẻ và trang nhận theo thiết kế ở phiếu mục 8: migration thêm cột `plan`, "
        "`app/delivery.py`, `app/static/reviews.js`; chuyển bản RED ở `$W/tmp/browser_strategy_qa_share.red-plan.py` sang GREEN; thêm 820 px; "
        "ghi fingerprint runtime; rồi đóng AD-02")

# --- ledger -----------------------------------------------------------------------------------
ledger = load_doc("AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)

replace_row(rows, "| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | AD-02 (`IN_PROGRESS`): chuỗi sửa bản → ký → duyệt QA → bản cho khách → chia sẻ → người nhận đã đạt ở mức API và ở giao "
    f"diện người nhận ({TEST}: mở bằng bàn phím ở 1440 px và 390 px, sáng và tối, trước và sau khi tải lại). Phép thử RED cho khối «Kế hoạch đã duyệt» "
    "đã ghi (bản chia sẻ chưa có `plan`); còn triển khai khối đó |"))
replace_row(rows, "| Việc kế |", f"| Việc kế | AD-02 tiếp: {NEXT} |")
replace_row(rows, "| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 12:57 đến {AT}: AD-02, xác nhận phần giao diện người nhận (đạt, commit `{code[:8]}`); ghi phép thử RED cho "
    f"khối «Kế hoạch đã duyệt» (`1 failed`, rơi đúng chỗ thiếu); chốt thiết kế của khối. Hai lần gọi mô hình |"))
replace_row(rows, "| Lịch |", (
    f"| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc {AT}: lời gọi vẫn trùng khít với bản sao). Ba lượt định kỳ đầu có tiến triển đã điền đủ ba cột "
    "và kết luận ở lưu trữ phần F |"))
number = row_index(rows, "| Sàn test |")
old_floor = "| Sàn test | Mặc định, đo tại `ddc470ae`: 934 phép thử thu thập, 601 đạt, 333 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (366,66 s)."
assert rows[number].startswith(old_floor)
rows[number] = (
    f"| Sàn test | Mặc định, đo tại `{code[:8]}`: {collected} phép thử thu thập, {passed} đạt, {skipped} bỏ qua, {failed} lỗi, {xfailed} xfail, "
    f"{subtests} subtest đạt ({secs} s)." + rows[number][len(old_floor):])
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 4 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 4 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 4 | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 4 | Chỉ sau một lần rà 32; review 8 không đổi số này |")

number = row_index(rows, "**Checkpoint cho lượt kế (ghi lúc 12:49 ngày 11/12/2026).**")
rows[number] = (
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: tiếp tục AD-02 theo phiếu ở mục 8. Không có thao tác dang dở trong repo; "
    f"cây sạch, HEAD là commit ghi sổ của dòng mới nhất ở lưu trữ phần A. `{TEST}` đã commit là bản đạt (API và giao diện người nhận). Bản có thêm các "
    "câu khẳng định về khối «Kế hoạch đã duyệt» nằm ở `$W/tmp/browser_strategy_qa_share.red-plan.py`: đã chạy RED lúc 13:00, rơi đúng vì bản chia sẻ "
    "chưa có `plan`; chép đè lên tệp trong repo khi bắt đầu làm GREEN. Thiết kế của khối ở cuối ghi chú của phiếu. Điều kiện cần kiểm đầu lượt: "
    "`backup\\HEAD.txt` bằng `git rev-parse HEAD` và ghi lời xác nhận điểm 9 và 11 của lưu trữ phần F vào dòng A của lượt đó. Việc đổi `app/` nên phải "
    "qua `auto_runtime_lock.py check` rồi `append --reason`, và ghi fingerprint vào lưu trữ phần D. Mỗi lần chạy phép thử dùng một thư mục bằng chứng "
    "riêng để không ghi đè lần trước. Lab: hai container đang chạy.")

brief_start, brief_end = row_index(rows, "### AD-02 · QA, chia sẻ đúng tài liệu của lượt chạy"), row_index(rows, "## 9. Milestone hiện tại và tiêu chí")
brief = rows[brief_start:brief_end]
number = row_index(brief, "| 6. Scope |")
old_step = ("lại (đã chạy được ở biến thể chưa commit, chờ xác nhận); (8) ba trường hợp dễ nhầm bị loại (xong ở mức API). Còn mở, cần thay đổi sản "
            "phẩm: (9) khối bối cảnh kế hoạch đã duyệt trong bản chia sẻ và trang nhận, để người nhận thấy mục tiêu, thời hạn 14 ngày của v1 và đường lần "
            "về v1; viết phép thử RED trước, rồi GREEN; kiểm 1440 px, 820 px, 390 px, sáng và tối, bàn phím. |")
assert old_step in brief[number], brief[number][-420:]
brief[number] = brief[number].replace(old_step, (
    "lại (xong, lượt 12:57); (8) ba trường hợp dễ nhầm bị loại (xong). Còn mở, cần thay đổi sản phẩm: (9) khối «Kế hoạch đã duyệt» trong bản chia sẻ và "
    "trang nhận, để người nhận thấy mục tiêu, thời hạn 14 ngày của v1 và đường lần về v1; phép thử RED đã ghi lúc 13:00, chờ GREEN; kiểm 1440 px, "
    "820 px, 390 px, sáng và tối, bàn phím. |"))
replace_row(brief, "| 9. Technical constraints |", (
    "| 9. Technical constraints | PostgreSQL lab; mô hình ghim qua loopback. Ngân sách mô hình: mỗi lần chạy phép thử là một run với ba lần gọi, khoảng "
    "2 300 token vào; tối đa ba lần mỗi lượt. Đã dùng: lượt 12:19 một lần; lượt 12:35 ba lần (6 924 vào, 771 ra); lượt 12:57 hai lần (lần RED còn số: "
    f"{num(tokens_in)} vào, {tokens_out} ra; số của lần đạt bị ghi đè bằng chứng). Không sửa nguồn đóng băng. |"))
replace_row(brief, "| 11. Test requirements |", (
    "| 11. Test requirements | Phép thử đích trên PostgreSQL: `set -a; . \"$W/lab/auto.env\"; set +a; export AMC_TEST_PG=1 PYTHONPATH=. "
    "AMC_STRATEGY_QA_EVIDENCE=\"$W/evidence/AD-02/<tên-lần-chạy>\"; \"$PY\" -X utf8 -m pytest -q -p no:cacheprovider tests/browser_strategy_qa_share.py`, "
    "mỗi lần chạy một thư mục riêng. `ruff`; bộ mặc định khi đổi mã. Phép thử hành trình có tên `browser_*.py` không được bộ mặc định thu thập, nên "
    "hành vi mới phải có thêm một phép thử trong bộ mặc định. |"))
replace_row(brief, "| 14. Required evidence |", (
    "| 14. Required evidence | `$W/evidence/AD-02/`: các tệp JSON của lần RED 13:00 gồm `plan-context.json`; `recipient-page.json` và tám ảnh trong "
    "`recipient/` của lần đạt 12:58; các lần chạy trước giữ ở `run1-2026-12-11T1223/`, `run2-2026-12-11T1239/`, `run3-2026-12-11T1241/`, "
    "`run4-2026-12-11T1244/`. |"))
number = row_index(brief, "Ghi chú sau khi đọc mã (lượt 2026-12-11 12:19)")
assert brief[number].endswith("dù bản ghi là «Chờ khách duyệt».")
brief[number] += (
    " Thiết kế khối «Kế hoạch đã duyệt» (lượt 12:57, chưa triển khai): nguồn là `knowledge[\"campaign_commission\"]` của run lấy bằng "
    "`c3_boundaries.run_for`, cộng bản đề xuất kế hoạch cùng `plan_id` và `revision` trong `campaign_planner.history` (cần `store` từ "
    "`c3_boundaries.context(db, user, brief, write=False)`); ghi lúc chia sẻ vào cột JSON mới `plan` của `client_reviews` (tệp "
    "`027_review_plan_context.sql` kiểu `ALTER TABLE public.client_reviews ADD COLUMN plan jsonb`, mẫu như `023_device_sessions.sql`, và thêm một dòng vào "
    "`migrations/apply.py` sau `026` vì tệp này liệt kê từng migration theo tên), sáu trường công khai: `id`, `revision`, "
    "`digest`, `objective`, `target_outcome`, `duration_days`; tài liệu không thuộc run có commission thì để trống; digest kế hoạch không khớp thì từ "
    "chối chia sẻ (409); `render` trả thêm `plan`; trong `app/static/reviews.js`, hàm `detail()`, chèn khối sau dòng trạng thái và trước `pre` "
    "(v{revision} · {duration_days} ngày, mục tiêu, kết quả cần đạt) và thêm dấu kế hoạch vào mục «Dấu xác nhận nội dung SHA-256»; khối nằm ngoài "
    "`preview` và digest nên không đụng QA và luật `private_context`. Cần thêm một phép thử trong bộ mặc định cho `render` và cho việc từ chối khi "
    "digest không khớp.")
rows[brief_start:brief_end] = brief

number = row_index(rows, "- AD-02: QA đúng revision và digest của chính tài liệu vừa tạo")
old_gap = ("Chưa có: xác nhận phần trình duyệt của người nhận; và người nhận chưa thấy mục tiêu, thời hạn 14 ngày của v1 hay đường lần về v1, vì sản "
           "phẩm chưa có chức năng nào cho việc đó (kế hoạch do agency duyệt; bản chia sẻ chỉ mang nội dung bản cho khách).")
assert old_gap in rows[number]
rows[number] = rows[number].replace(old_gap, (
    f"Lượt 12:57: phần giao diện người nhận đạt (`{TEST}`): mở đúng bản bằng bàn phím ở 1440 px và 390 px, sáng và tối, trước và sau khi tải lại; văn "
    "bản các nhóm nội bộ không có trên trang của khách. Chưa có: người nhận thấy mục tiêu, thời hạn 14 ngày của v1 và đường lần về v1. Phép thử RED cho "
    "phần đó đã ghi lúc 13:00 (bản chia sẻ chưa có `plan`); thiết kế ở cuối phiếu; chờ triển khai."))

number = row_index(rows, "| Trang nhận của khách không có mục tiêu và thời hạn của kế hoạch đã duyệt")
assert rows[number].endswith("| Đang xảy ra |")
rows[number] = rows[number][: -len("Đang xảy ra |")] + (
    "Đã có phép thử RED (13:00) và thiết kế trong phiếu AD-02; chờ triển khai |")

number = row_index(rows, "| Chi phí AI |")
assert rows[number].endswith(" |")
rows[number] = rows[number][:-2] + f". Lượt AD-02 lúc 12:57: hai run, sáu lần gọi; chỉ còn số của lần RED ({num(tokens_in)} vào, {tokens_out} ra) |"
replace_row(rows, "| Kế tiếp |", f"| Kế tiếp | AD-02 tiếp: {NEXT} |")
save_doc("AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load_doc("AMC-AUTO-DEV-ARCHIVE.md")
eol = eol_of(archive)
rows = archive.split(eol)

header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 12:57 đến {AT} (khi ghi sổ) | AD-02 | Lượt định kỳ thứ tư làm việc tới nơi. Xác nhận điểm 9 và 11 của lượt 3: `backup\\HEAD.txt` bằng "
    f"`git rev-parse HEAD` lúc 12:57. Chép bản có phần trình duyệt của người nhận vào `{TEST}` và chạy: đạt; khách mở đúng bản bằng bàn phím ở "
    f"1440 px và 390 px, sáng và tối, trước và sau khi tải lại, không lỗi trang, tám ảnh; văn bản các nhóm nội bộ không có trên trang của khách. Thêm các "
    "câu khẳng định cho khối «Kế hoạch đã duyệt» và chạy để ghi RED: rơi đúng vì bản chia sẻ chưa có `plan`; bản RED để ngoài repo, tệp trong repo giữ "
    f"bản đạt. Chốt thiết kế của khối và ghi vào phiếu. AD-02 còn `IN_PROGRESS`. Không đổi mã ứng dụng, không đổi nguồn đóng băng. | `{code[:8]}`, cộng "
    f"commit tài liệu của dòng này | ruff sạch; phép thử đã commit trên PostgreSQL lab với mô hình: `{green}`; bản RED: `{red_log}`; bộ mặc định "
    f"(`AMC_TEST_PG` không đặt): {default}; hai lần gọi mô hình, chỉ còn số của lần RED ({num(tokens_in)} token vào, {tokens_out} ra); log "
    "`$W/logs/AD-02-run5-pytest.log`, `AD-02-red-plan-pytest.log`, `AD-02c-default-pytest.log` | AD-02 tiếp |")]

header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    "| 2026-12-11 | Khối «Kế hoạch đã duyệt» được ghi lúc chia sẻ vào cột JSON mới `plan` của `client_reviews`, lấy từ `campaign_commission` của run và "
    "bản đề xuất kế hoạch cùng `plan_id`, `revision`, `digest`; sáu trường công khai (id, revision, digest, objective, target_outcome, duration_days); để "
    "trống khi tài liệu không thuộc run có commission; từ chối chia sẻ (409) khi digest kế hoạch không khớp | Người nhận không đọc được run hay kho kiến "
    "thức (RLS theo vai trò) nên không tính được lúc đọc; chụp lúc chia sẻ giữ đúng bản đã được giao; khối nằm ngoài `preview` và digest nên không đụng QA "
    "và luật `private_context` | Tính lúc đọc trong `render` | Thêm một migration, phải kiểm nâng cấp PostgreSQL; thiết kế chưa qua thử nghiệm; hành vi "
    "mới nằm ngoài bộ mặc định nếu không thêm phép thử | Vòng tự động, lượt AD-02; chủ dự án có thể bác |")]

number = row_index(rows, "| `tests/browser_strategy_qa_share.py` với PostgreSQL lab và mô hình ghim, trên cây của `ddc470ae`")
rows[number + 1:number + 1] = [
    (f"| Mặc định (SQLite) trên `main` tại `{code[:8]}`, cùng cây có `{TEST}` ở bản có trình duyệt | {passed} đạt, {skipped} bỏ qua, {subtests} subtest đạt; "
     f"{secs} s; {collected} phép thử thu thập. Log ở `$W/logs/AD-02c-default-pytest.log` |"),
    (f"| `{TEST}` (bản có trình duyệt) với PostgreSQL lab và mô hình ghim, trên cây của `{code[:8]}` trước khi commit | `{green}`. Bản có thêm câu khẳng "
     f"định về khối «Kế hoạch đã duyệt»: `{red_log}` (RED, đúng chỗ thiếu). Log ở `$W/logs/AD-02-run5-pytest.log`, `AD-02-red-plan-pytest.log` |"),
]
save_doc("AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))

print("code commit:", code)
print("RED expected plan:", {key: red["expected"][key] for key in ("revision", "duration_days", "objective")})
print("shots:", len(shots), "| page errors:", page["page_errors"])
print("tokens (RED run):", tokens_in, tokens_out)
print("journey:", green, "| RED:", red_log)
print("default:", default, "| collected", collected)
