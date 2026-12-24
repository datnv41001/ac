"""Run 21, closing: AD-05 stays IN_PROGRESS; row 8 of the matrix has tests; AD-53 opened; new test floor.
Usage: r21b.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing
from run_docs_lib import summary_of

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r21b")
app = c.automation("AD-05-automation-check.log")["app"]
calls = c.model_calls("AD-05-model-before.txt", "AD-05-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-05-lock.txt")).group(1))["started"]
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), run=21, numbers=list(range(0, 25)), codes=[500, 422], uvicorn="0.54.0")
assert head == "4c30f0e" and calls["used"] == 0, (head, calls)
c.commits("078a5fd", {"db2e7ee": ["docs/AMC-AUTO-DEV-LEDGER.md"], "ea8612d": ["tests/test_error_response_hygiene.py"], "4c30f0e": ["tests/test_error_response_hygiene.py"]})
C = c.fact(brief="db2e7ee", code1="ea8612d", code2="4c30f0e")
TEST, MATRIX = "tests/test_error_response_hygiene.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
flat = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")
assert "hide_parameters" not in flat("app/database.py")


def arm(log):
    line, seconds = summary_of(c.log(log))
    got = c.fact(**{log: {"passed": int(re.search(r"(\d+) passed", line).group(1)), "failed": int((re.search(r"(\d+) failed", line) or re.search(r"(0) failed", "0 failed")).group(1)),
                          "skipped": int((re.search(r"(\d+) skipped", line) or re.search(r"(0) skipped", "0 skipped")).group(1)), "seconds": float(seconds)}})
    return got[log]


text = c.log("AD-05-default.log")
D = arm("AD-05-default.log")
assert re.search(r"default suite exit=0", text) and D["failed"] == 0 and D["passed"] == 644 and D["skipped"] == 346, D
D["subtests"] = int(re.search(r"(\d+) subtests passed", text).group(1))
D["collected"] = c.fact(collected=D["passed"] + D["skipped"])["collected"]
S = c.fact(functions=len(re.findall(r"^def test_", flat(TEST), re.M)), variants=D["passed"] - 635)
OLD = c.fact(old_passed=635, old_skipped=337, old_collected=972)
assert D["skipped"] - OLD["old_skipped"] == S["variants"]
assert S["functions"] == 3 and S["variants"] == 9 and D["subtests"] == 43, (S, D)
P, L, RED = arm("AD-05-postgres-final.log"), arm("AD-05-sqlite.log"), arm("AD-05-mutation-red.log")
assert P["passed"] == 18 and P["failed"] == 0 and L["passed"] == 9 and RED["failed"] == 6, (P, L, RED)
rate = json.loads((W / "evidence" / "AD-05" / "connection-abort-rate.json").read_text(encoding="utf-8"))
A = c.fact(answered=sum(kind["answered_500"] for kind in rate.values()), closed=sum(kind["closed"] for kind in rate.values()))
A["sent"] = c.fact(sent=A["answered"] + A["closed"])["sent"]
assert A["sent"] == 24 and A["answered"] == 18 and A["closed"] == 6, A
sec, psec, lsec = (f"{value:.2f}".replace(".", ",") for value in (D["seconds"], P["seconds"], L["seconds"]))
source = flat(TEST)
first = len(re.findall(r'"(\w+)"', re.search(r"ROUTES = \(([^)]*)\)", source).group(1))) * len(re.findall(r'"(\w+)"', re.search(r'@pytest\.mark\.parametrize\("kind", \[([^\]]*)\]', source).group(1)))
RED["variants"] = c.fact(first=first)["first"]
assert first == RED["failed"] == 6, (first, RED)
HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
F = TEST + "::"

# --- the matrix document: new lines only, inserted before the re-check section -----------------------------------
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
assert "## Dòng thêm bởi AD-05" not in matrix
ADD = [
    "## Dòng thêm bởi AD-05",
    "",
    "Phần này chỉ thêm dòng, không sửa các dòng ở trên. Kết quả của từng phép thử lấy từ log của lượt ghi dòng.",
    "",
    "| Lượt | Commit | Dòng yêu cầu | Phép thử mới | SQLite | PostgreSQL lab | Điều được kiểm |",
    "|---|---|---|---|---|---|---|",
    f"| {T['run']} | `{C['code1']}`, `{C['code2']}` | 8 | `{F}test_failed_request_returns_one_generic_body_and_leaves_no_row` (6 biến thể: ba route ghi × hai loại lỗi) | đạt | đạt | Lỗi bất ngờ ở route tạo khách hàng, nhãn hiệu, chiến dịch (lỗi của tầng dịch vụ sau khi đã ghi tạm; lỗi cơ sở dữ liệu ở bước commit, văn bản lỗi chứa chuỗi kết nối có mật khẩu và ghi chú của tenant khác): yêu cầu trả 500 với cùng một thân cho hai tenant, thân không chứa ba đánh dấu tổng hợp, không có traceback; danh sách sau đó không chứa dòng mới. Phép đối chứng: gắn tạm bộ xử lý 500 echo văn bản exception thì 6/6 biến thể đỏ (`$W/logs/AD-05-mutation-red.log`), đã hoàn nguyên |",
    f"| {T['run']} | `{C['code2']}` | 8 | `{F}test_audit_listing_holds_no_event_or_secret_of_another_tenant` | đạt | đạt | Nhật ký kiểm toán của một tenant (vai admin): sự kiện của tenant kia (khách hàng, nhãn hiệu, người dùng, tenant, thư) không xuất hiện; mật khẩu và bearer token của hai tài khoản không có trong phản hồi; phép đối chứng dương: sự kiện của chính tenant có mặt |",
    f"| {T['run']} | `{C['code2']}` | 8 | `{F}test_invalid_authentication_input_is_not_echoed` (2 biến thể: đăng ký, đăng nhập) | đạt | đạt | Thân yêu cầu không hợp lệ trả 422 mà không echo mật khẩu hay giá trị trường sai |",
    "",
    f"Phát hiện kèm theo, ghi thành hạng mục AD-53: server thật của lab (uvicorn chạy trên Windows) đóng một số kết nối thay vì trả 500 khi yêu cầu có thân gặp lỗi bất ngờ: {A['sent']} lần gửi, {A['answered']} lần nhận 500, {A['closed']} lần kết nối bị ngắt (`$W/evidence/AD-05/connection-abort-rate.json`). Phép thử coi kết nối bị ngắt là một câu trả lời không lộ gì và gửi lại một lần; hiện tượng này chưa đo ở môi trường triển khai.",
    "",
    f"Mức phủ của dòng 8 sau lượt {T['run']} (dòng gốc ở bảng trên giữ nguyên): «có» cho ba trường hợp kể trên. Còn thiếu của dòng 8: (b) dòng log của server khi lỗi cơ sở dữ liệu, vì engine chưa đặt `hide_parameters` nên văn bản exception mang tham số của câu lệnh («theo mã»); (a) các router ngoài `app/main.py`; (c) phản hồi 422 của route ngoài xác thực echo giá trị trường không hợp lệ theo mặc định của FastAPI, chưa kiểm có route nào nhận bí mật ở thân yêu cầu không.",
    "",
]
problems = [issue for line in ADD for issue in c._check(line)]
assert not problems, problems
mrows = matrix.split(meol)
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
mrows[at_kiem:at_kiem] = ADD

# --- the ledger --------------------------------------------------------------------------------------------------------------
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt {started} ngày {T['today']}. Đã làm ở lượt {at}: phần một của dòng 8, {S['functions']} hàm phép thử trong `{TEST}` (commit `{C['code2']}`): lỗi bất ngờ ở ba route ghi, nhật ký kiểm toán, đầu vào xác thực không hợp lệ. Việc dang, làm tiếp theo thứ tự này: dòng 3; phần dở của dòng 8 (b), (a), (c); rồi dòng 1, 2, 4, 7 và phép thử ở cấp SQL. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |", "| Việc kế | `AD-05` tiếp tục: (1) dòng 3: quét các điểm cuối nhận `tenant_id`, `client_id`, `brand_id`, `campaign_id`, `user_id` từ thân yêu cầu, mã của người khác không đổi được phạm vi đã xác minh; (2) phần dở của dòng 8: dòng log của server khi lỗi cơ sở dữ liệu (engine chưa đặt `hide_parameters`, «theo mã»), các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; (3) các trường hợp còn thiếu của dòng 1, 2, 4, 7; (4) phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context`. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py append` trước phép thử phụ thuộc adapter. Chờ chủ dự án: XD-02 (chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Mở phiếu 15 trường. Viết {S['functions']} hàm phép thử ({S['variants']} biến thể) cho dòng 8 của ma trận trong `{TEST}`; mã hiện tại không lộ gì trên các đường đã thử. Phép đối chứng: gắn tạm bộ xử lý 500 echo văn bản exception thì 6/6 biến thể đỏ, đã hoàn nguyên. Bộ mặc định trên cây `{C['code2']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt. Số bỏ qua tăng từ {OLD['old_skipped']} lên {D['skipped']} vì nhánh PostgreSQL của tệp mới bỏ qua khi `AMC_TEST_PG` không đặt. Phát hiện: server thật của lab đóng {A['closed']} trên {A['sent']} kết nối thay vì trả 500 (AD-53) |")
c.swap("| Lịch |", "Hai mươi lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau bốn lượt có tiến triển nữa",
       "Hai mươi mốt lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau ba lượt có tiến triển nữa")
c.swap("| Lịch |", "(lần kiểm gần nhất 12/12/2026 lúc 00:12)", f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.swap("| Sàn test |", "Mặc định (SQLite): các lượt từ 23:01 ngày 11/12/2026 đến 00:22 ngày 12/12/2026 không đổi mã nên không chạy lại; sàn vẫn là số đo ở lượt 22:15 trên cây `b10ce4e` (các commit sau đó chỉ sửa tài liệu): 972 phép thử thu thập, 635 đạt, 337 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (368,95 s). So với sàn trước đó (633 đạt, 337 bỏ qua): thêm hai phép thử của `tests/test_model_replay.py`; số bỏ qua không đổi.",
       f"Mặc định (SQLite): chạy lại ở lượt {at} ngày {T['today']} trên cây `{C['code2']}` (thêm {S['variants']} phép thử của `{TEST}`, không đổi tệp dưới `app/`): {D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s). So với sàn trước đó ({OLD['old_passed']} đạt, {OLD['old_skipped']} bỏ qua): thêm {S['variants']} phép thử đạt và {S['variants']} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({P['passed']} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", "từ đó đến lượt 00:22 ngày 12/12/2026 không lượt nào", f"từ đó đến lượt {at} ngày {T['today']} không lượt nào")
c.swap("| Milestone |", "`AD-05` đang làm (mục 9)", f"`AD-05` đang làm (mục 9; dòng 8 có phép thử từ lượt {at})")
c.swap("| AD-05 |", "Mỗi dòng có test trên SQLite và PostgreSQL | IN_PROGRESS", f"Mỗi dòng có test trên SQLite và PostgreSQL. Lượt {at} ngày {T['today']}: dòng 8 có {S['functions']} hàm phép thử ở `{TEST}` (`{C['code2']}`), đạt trên SQLite và PostgreSQL lab; còn dòng 3, 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS")
c.after("| AD-52 |", [f"| AD-53 | 2 · Server thật của lab (uvicorn trên Windows) đóng một số kết nối thay vì trả 500 khi yêu cầu có thân gặp lỗi bất ngờ | Đo ở lượt {at} ngày {T['today']}: {A['sent']} lần gửi, {A['answered']} lần nhận 500, {A['closed']} lần kết nối bị ngắt (`$W/evidence/AD-05/connection-abort-rate.json`); phép thử cũ với yêu cầu không thân vẫn nhận 500 (`$W/logs/AD-05-pg-existing-500.log`). Chưa đo ở môi trường triển khai. Bước kế: đo lại ở môi trường triển khai Linux khi được phép; nếu tái hiện thì xử lý ở tầng server | OPEN |"])
c.replace("**Checkpoint cho lượt kế", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: `AD-05` theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», trường 6 và 15 của phiếu AD-05 ở mục 8, cột «Còn thiếu» của dòng 3 và phần «Dòng thêm bởi AD-05» trong `{MATRIX}`, các phép thử đã có được dẫn ở dòng 3 của ma trận. Việc của lượt: dòng 3 (quét điểm cuối nhận mã định danh từ thân yêu cầu), viết phép thử đỏ trước ở nơi có lỗi thật, chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định. Không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; sau phép thử ở nhánh PostgreSQL không còn tiến trình pytest. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.counters(21, 21, 0, 5, 5, 21, "Sau một lần review 8; review gần nhất ở đầu lượt 23:42 ngày 11/12/2026")
i11, i12 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 11.", "## 12."))
last = max(n for n in range(i11, i12) if c.rows[n].startswith("| "))
c.rows[last + 1:last + 1] = [
    f"| Server thật của lab đóng một số kết nối thay vì trả 500 khi một yêu cầu có thân gặp lỗi bất ngờ ({A['closed']} trên {A['sent']} lần gửi, Windows) | Người dùng có thể thấy lỗi mạng thay vì thông báo lỗi; môi trường triển khai chưa đo | Vòng tự động (AD-53) | Mở từ lượt {at} ngày {T['today']} |",
    f"| Văn bản exception khi lỗi cơ sở dữ liệu mang tham số của câu lệnh, vì engine chưa đặt `hide_parameters` (`app/database.py`), và server ghi traceback vào nhật ký «theo mã» | Một lỗi cơ sở dữ liệu bất ngờ có thể đưa giá trị của dòng, kể cả bí mật lưu trong bảng, vào tệp nhật ký của server | Vòng tự động (AD-05) | Mở từ lượt {at} ngày {T['today']} |",
]
i7, i8 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 7.", "## 8."))
states = [line.rstrip().rstrip("|").rstrip().rsplit("|", 1)[-1].strip() for line in c.rows[i7:i8] if line.startswith("| AD-")]
I = c.fact(items=len(states), done=states.count("DONE"), opened=states.count("OPEN"), working=states.count("IN_PROGRESS"), blocked=states.count("BLOCKED-OWNER"))
assert (I["items"], I["done"], I["opened"], I["working"], I["blocked"]) == (54, 13, 37, 1, 3), I
c.replace("| Hạng mục của vòng tự động |", f"| Hạng mục của vòng tự động | {I['items']} hạng mục (AD-00 đến AD-53): DONE {I['done']}, OPEN {I['opened']}, IN_PROGRESS {I['working']} (AD-05), BLOCKED {I['blocked']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Kế tiếp |", "| Kế tiếp | M3: AD-05 tiếp tục (dòng 3, rồi phần dở của dòng 8, rồi dòng 1, 2, 4, 7, 9). Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
c.brief(HEAD, "6. Scope", f"Tiến độ ở lượt {at} ngày {T['today']}: đã làm phần một của dòng 8 ({S['functions']} hàm phép thử, commit `{C['code2']}`); phát hiện AD-53; còn phần dở của dòng 8 (b), (a), (c) và dòng 3, 1, 2, 4, 7, 9. Lượt kế làm dòng 3 trước.")
c.brief(HEAD, "10. Acceptance criteria", f"Tiến độ ở lượt {at}: dòng 8 có phép thử đạt trên SQLite và PostgreSQL lab cho ba trường hợp; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» (còn dòng 3, 1, 2, 4, 7, 9 và phần dở của dòng 8). Không lỗi nào lộ ra trên các đường đã thử.")
c.brief(HEAD, "11. Test requirements", f"Lý do số bỏ qua tăng ở lượt {at}: {S['variants']} biến thể nhánh PostgreSQL của tệp mới bỏ qua khi `AMC_TEST_PG` không đặt, như {OLD['old_skipped']} phép thử khác của bộ; nhánh đó đo riêng trên lab: {P['passed']} đạt.")
c.brief(HEAD, "14. Required evidence", f"Thêm ở lượt {at}: `$W/logs/AD-05-sqlite.log` ({L['passed']} đạt, {L['skipped']} bỏ qua, {lsec} s), `AD-05-postgres-final.log`, `AD-05-postgres.log`, `AD-05-postgres-2.log` (hai lần chạy trước khi phép thử chấp nhận kết nối bị ngắt), `AD-05-pg-existing-500.log`, `AD-05-mutation-red.log`, `AD-05-ruff.log`, `AD-05-default-interrupted.log` (bộ mặc định dừng giữa chừng vì tệp phép thử đổi), `AD-05-default.log`; `$W/evidence/AD-05/connection-abort-rate.json`.")
c.brief(HEAD, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế làm dòng 3 trước; AD-53 mới mở, chưa đo ở môi trường triển khai.")

# --- the archive and the lessons ----------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {at} | AD-05 | Mở phiếu 15 trường; `AD-05` giữ IN_PROGRESS. Viết {S['functions']} hàm phép thử ({S['variants']} biến thể) cho dòng 8 của ma trận trong `{TEST}`: lỗi bất ngờ ở ba route ghi trả về cùng một thân 500 và không để lại dòng nào; nhật ký kiểm toán không có sự kiện hay bí mật của tenant khác; đầu vào xác thực không hợp lệ không echo mật khẩu. Mã hiện tại không lộ gì trên các đường này. Phép đối chứng: gắn tạm bộ xử lý 500 echo văn bản exception thì {RED['failed']}/{RED['variants']} biến thể của phép thử lỗi bất ngờ đỏ, hai phép thử kia vẫn đạt ở nhánh SQLite, đã hoàn nguyên. Phát hiện: server thật của lab đóng {A['closed']} trên {A['sent']} kết nối thay vì trả 500 khi yêu cầu có thân gặp lỗi bất ngờ (AD-53); engine chưa đặt `hide_parameters` nên văn bản lỗi cơ sở dữ liệu mang tham số («theo mã»). Ma trận có phần «Dòng thêm bởi AD-05». Không gọi mô hình ({calls['before']} trước, {calls['after']} sau). | `{C['brief']}` (phiếu), `{C['code1']}`, `{C['code2']}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C['code2']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); số bỏ qua tăng {S['variants']} vì nhánh PostgreSQL của tệp mới; nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt ({psec} s); `$W/logs/AD-05-*` | AD-05: dòng 3, rồi phần dở của dòng 8, rồi dòng 1, 2, 4, 7, 9 |")
c.decision(f"| {T['today']} | AD-05: phép thử dòng 8 giữ nghiêm ngặt điều bị cấm (không bí mật, không dữ liệu tenant khác trong phản hồi lỗi và nhật ký) và coi kết nối bị ngắt ở server thật là một câu trả lời không lộ gì, gửi lại một lần; hiện tượng ngắt kết nối ghi thành hạng mục AD-53 | Hiện tượng ngắt kết nối nằm ở tầng server của bộ thử trên Windows (đọc mã uvicorn, hàm `run_asgi`: phản hồi đã bắt đầu thì đóng transport ngay), không phải rò; phép thử cũ với yêu cầu không thân vẫn nhận 500 | Đánh dấu xfail cho nhánh PostgreSQL là nới phép thử; bỏ nhánh PostgreSQL là bỏ bằng chứng; đổi mã ứng dụng trong lượt này là vượt quá chỗ đã đo | Một lần ngắt kết nối che mất việc kiểm thân phản hồi ở chính yêu cầu đó; AD-53 chưa đo ở môi trường triển khai | Vòng tự động |")
c.source(f"| {T['today']} | Vì sao server thật ngắt kết nối sau một lỗi bất ngờ | uvicorn {T['uvicorn']} đã cài trong interpreter ghim, `uvicorn/protocols/http/h11_impl.py`, hàm `run_asgi` và `on_response_complete` | Đọc mã, không đo được trên Linux | Starlette gửi phản hồi 500 rồi ném lại exception; uvicorn thấy phản hồi đã bắt đầu nên đóng transport ngay; trên Windows một phần lần gửi bị ngắt (đo: {A['closed']} trên {A['sent']}) | AD-53; phép thử chấp nhận kết nối bị ngắt như một câu trả lời không lộ gì |")
c.measure(f"| Bộ mặc định, cây `{C['code2']}`, lượt {at} ngày {T['today']} | {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); thu thập {D['collected']}. `{TEST}` với `AMC_TEST_PG=1` trên lab: {P['passed']} đạt ({psec} s) |")
c.lesson("Một phép thử âm giữ nghiêm ngặt điều bị cấm; một hiện tượng kèm theo (kết nối bị ngắt ở server thật) thì đo, ghi thành hạng mục riêng và cho phép thử chấp nhận nó như một câu trả lời không lộ gì, thay vì đánh dấu xfail hay bỏ nhánh cơ sở dữ liệu.")
c.lesson(f"Trước khi tin một phép thử âm mới xanh, gắn tạm một cơ chế vi phạm rồi chạy lại: phép thử phải đỏ, và hoàn nguyên tạm thời đó trước khi đi tiếp (lượt {T['run']}: bộ xử lý 500 echo văn bản exception làm {RED['failed']}/{RED['variants']} biến thể của phép thử đó đỏ).")
assert c.write() == "written"
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
print("matrix written")
