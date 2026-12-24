"""Run 79, the matrix: one new row for mandatory row 5 right under the original row of the mandatory-rows table, one status
paragraph after that table, and the last cell of row 5 of the threat model. The matrix keeps its CRLF line endings and the
threat model its LF; the eight original rows stay as written at 00:22 on 12/12/2026. Every number comes from the logs of
this run, or is read from Git.
Usage: r79_matrix.py <repo> <W> [--write]"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
WRITE = "--write" in sys.argv
RUN = 79
LOGS = W / "logs"
TESTS = "tests/test_webhooks.py"
JOURNEY = "tests/browser_webhooks.py"
ACCEPT = "test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing"
RAW = "test_raw_sql_records_an_event_only_as_the_signed_receiver_and_one_effect_per_event"
RACE = "test_a_delivery_that_loses_the_race_to_its_own_twin_gets_the_twin_s_answer_and_records_nothing_more"
ORDER = "test_two_deliveries_with_the_same_clock_value_keep_their_order_of_arrival"
OWNER = "test_the_owner_reads_the_secret_once_reads_the_events_and_revokes_from_the_keyboard"
READERS = "test_staff_read_both_lists_without_any_action_and_a_client_contact_or_another_tenant_reads_nothing"


def read(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def verdict(name):
    line = [line for line in read(name).splitlines() if re.search(r"^\d+ (?:passed|failed)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    seconds = float(re.search(r"in ([\d.]+)s", line).group(1))
    assert "pytest exit=0" in read(name) and not counts.get("failed"), (name, line)
    return {"seconds": seconds, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


FILE, FILE_LAB = "AD-56d-webhooks4-sqlite.log", "AD-56d-webhooks4-lab.log"
sqlite, lab = verdict(FILE), verdict(FILE_LAB)
TRIPS = [verdict(f"AD-56d-browser{n}.log") for n in (2, 3, 4)]
red = [line for line in read("AD-56d-browser.log").splitlines() if re.search(r"^\d+ (?:passed|failed)", line)][-1]
assert red.startswith("1 failed, 1 passed"), red
for name in (ACCEPT, RAW, RACE, ORDER):
    assert f"def {name}(" in (repo / TESTS).read_text(encoding="utf-8"), name
for name in (OWNER, READERS):
    assert f"def {name}(" in (repo / JOURNEY).read_text(encoding="utf-8"), name
CODE, PAGE = git("log", "--format=%h", "--diff-filter=A", "--", TESTS).splitlines()[-1], git("log", "--format=%h", "--diff-filter=A", "--", JOURNEY).splitlines()[-1]
cites = [f"`{TESTS}::{name}`" for name in (ACCEPT, RAW, RACE, ORDER)] + [f"`{JOURNEY}::{name}`" for name in (OWNER, READERS)]
assert len(set(cites)) == 6

ROW = (
    "| 5 (dòng bổ sung sau AD-56) | Failed/replayed webhooks cannot duplicate ad spend, postings, emails or invoices. | "
    f"`{TESTS}::{ACCEPT}` (nhà cung cấp thử gửi bốn sự kiện có chữ ký của bốn loại: đúng bốn sự kiện và bốn hiệu ứng, chi tiêu đếm một lần; bốn sự kiện đó gửi lại ba lần trả về kết quả của lần đầu, không thêm dòng; "
    "chữ ký sai, dấu giờ lệch hai phía quá năm phút, điểm nhận không có, thiếu chữ ký, điểm nhận của nhà cung cấp khác, gửi tới nhà cung cấp khác, điểm nhận đã thu hồi đều nhận 401 và không ghi gì; "
    "mã cũ với thân khác nhận 409; bí mật của tenant này với điểm nhận của tenant khác bị từ chối; câu khẳng định đã đọc)<br>"
    f"`{TESTS}::{RAW}` (chỉ PostgreSQL, SQL thô: người chỉ có đăng nhập, thành viên, phiên không có chứng minh, tenant khác, nhà cung cấp khác, điểm nhận đã thu hồi đều không chèn được sự kiện và sổ ghi (42501); "
    "hiệu ứng thứ hai của một sự kiện bị khóa duy nhất từ chối (23505); câu khẳng định đã đọc)<br>"
    f"`{TESTS}::{RACE}` (chỉ PostgreSQL: lần gửi thua cuộc đua với chính nó nhận câu trả lời của dòng thắng (200) khi thân giống nhau, nhận 409 khi thân khác, sổ ghi chỉ giữ sự kiện của dòng thắng)<br>"
    f"`{TESTS}::{ORDER}` (hai lần gửi liên tiếp cùng dấu giờ giữ đúng thứ tự tới)<br>"
    f"`{JOURNEY}::{OWNER}` (trang nhân viên, Chromium: chủ agency lập điểm nhận, đọc bí mật đúng một lần, đọc sự kiện, thu hồi bằng bàn phím; không thuộc bộ mặc định)<br>"
    f"`{JOURNEY}::{READERS}` (trang nhân viên, Chromium: nhân viên chỉ đọc; người liên hệ của khách và chủ của tenant khác không đọc được gì; không thuộc bộ mặc định) | có | "
    f"Đo ở lượt {RUN} (mở lúc 23:58 ngày 13/12/2026) trên cây có hai sửa đổi của lượt đó: tệp `{TESTS}` trên SQLite {sqlite['passed']} đạt, {sqlite['skipped']} bỏ qua ({d(sqlite['seconds'])} s); "
    f"PostgreSQL lab (`AMC_TEST_PG=1`) {lab['passed']} đạt, {lab['skipped']} bỏ qua ({d(lab['seconds'])} s); hai hàm của `{JOURNEY}` đạt cả ba lần chạy liên tiếp trong lượt "
    f"({TRIPS[0]['passed']} đạt mỗi lần: {'; '.join(d(trip['seconds']) for trip in TRIPS)} s) trên Chromium với SQLite, chưa chạy trên PostgreSQL lab. Còn thiếu: chỉ có nhà cung cấp thử trong sandbox, chưa có nhà cung cấp thật; "
    "sự kiện chưa được nối vào việc của sản phẩm; chưa có đánh giá độc lập. |"
)
PARA = (
    f"Bổ sung sau AD-56 (lượt {RUN}, ngày 14/12/2026): dòng 5 có phép thử từ khi bộ nhận webhook đầu tiên vào repo (`{CODE}`, lượt 77 ngày 13/12/2026) và trang nhân viên của nó (`{PAGE}`, lượt 78); "
    "dòng bổ sung nằm ngay dưới dòng gốc, tám dòng gốc giữ nguyên đánh giá của lượt 00:22 ngày 12/12/2026. "
    f"Ở lượt {RUN} hành trình Chromium chạy lại thì đỏ một hàm (thứ tự hai sự kiện cùng dấu giờ do mã ngẫu nhiên quyết định) và phép thử mới cho nhánh đua lộ ra lỗi thứ hai (trả 500 trên PostgreSQL sau `rollback()`); "
    "cả hai đã sửa trong lượt đó, mỗi lỗi một phép thử hồi quy chạy đỏ trước, xanh sau. Sau bổ sung này tám trong số chín dòng thiếu của ma trận có phép thử (thêm dòng 5); "
    "chỉ còn trường hợp tenant tạm ngưng của dòng 6 chờ AD-52. "
    "Mô hình đe dọa của bộ nhận và phần chưa làm ghi ở `docs/WEBHOOK-RECEIVER.md`; chưa có đánh giá độc lập."
)
assert ROW.count("|") == 6 and ROW.endswith("|") and "||" not in ROW and ROW.count("<br>") == 5, ROW[:80]  # five cells, six citations joined by five line breaks

path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"), "the matrix keeps CRLF"
L = raw.decode("utf-8").split("\r\n")
at = [n for n, line in enumerate(L) if line.startswith("| 5 | Failed/replayed webhooks cannot duplicate ad spend, postings, emails or invoices. |")]
assert len(at) == 1 and " | Không có | chưa có | " in L[at[0]], at
i5 = at[0]
assert L[i5 + 1].startswith("| 6 | ") and L[i5 + 3].startswith("| 8 | ") and L[i5 + 4] == "" and L[i5 + 5] == "## Dòng thiếu, xếp cho AD-05", [line[:30] for line in L[i5 + 1:i5 + 6]]
assert not any("AD-56" in line or "test_webhooks" in line for line in L[:i5 + 4]), "the mandatory table already speaks of AD-56"
new = L[:i5 + 1] + [ROW] + L[i5 + 1:i5 + 4] + ["", PARA] + L[i5 + 4:]
assert len(new) == len(L) + 3

# The threat model (LF): the last cell of mandatory row 5 names the webhook test.
tm = repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md"
traw = tm.read_bytes()
assert b"\r" not in traw and traw.endswith(b"\n")
ttext = traw.decode("utf-8")
OLD = f"`tests/test_billing.py::test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none`; phần webhook là AD-56 |"
NEW = (f"`tests/test_billing.py::test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none` (phần gửi lại của bốn module); "
       f"`{TESTS}::{ACCEPT}` (phần webhook: bộ nhận của AD-56; mô hình đe dọa của bộ nhận ở `docs/WEBHOOK-RECEIVER.md`) |")
assert ttext.count(OLD) == 1 and ttext.count("\n| 5 | ") == 1
tnew = ttext.replace(OLD, NEW)
assert "test_a_delivery_that_loses" not in ttext
if WRITE:
    path.write_bytes("\r\n".join(new).encode("utf-8"))
    tm.write_bytes(tnew.encode("utf-8"))
    print("written: matrix lines", len(L) - 1, "->", len(new) - 1, "| threat model bytes", len(traw), "->", len(tnew.encode("utf-8")))
else:
    print(ROW)
    print()
    print(PARA)
    print("--- threat model row, new last cell:", NEW)
    print(f"--- dry run: nothing written | commits read from Git: {CODE} (tests), {PAGE} (journey) | sqlite {sqlite} | lab {lab} | trips {TRIPS} | red: {red}")
