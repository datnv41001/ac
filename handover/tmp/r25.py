"""Run 25, closing: the third eight-run review, the hide_parameters fix recorded, AD-05 stays IN_PROGRESS; new test floor.
Usage: r25.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing, NUMBER
from run_docs_lib import summary_of

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r25")
app = c.automation("AD-05e-automation-check.log")["app"]
calls = c.model_calls("AD-05e-model-before.txt", "AD-05e-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-05e-lock.txt")).group(1))["started"]
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), run=25, numbers=list(range(0, 40)), codes=[404, 201, 200, 500, 422, 410, 403, 409], prefix="AD-05e", review_no=3, migration="027")
assert head == "8b83601" and calls["used"] == 0, (head, calls)
c.commits("41e11d0", {"8b83601": ["app/database.py", "migrations/registry-runtime.lock.json", "tests/test_error_response_hygiene.py"]})
C = c.fact(code="8b83601", previous="20ced8e")
TEST, MATRIX = "tests/test_error_response_hygiene.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
flat = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def count(pattern, line):
    found = re.search(pattern, line)
    return int(found.group(1)) if found else 0


def arm(log):
    line, seconds = summary_of(c.log(log))
    return c.fact(**{log: {"passed": count(r"(\d+) passed", line), "failed": count(r"(\d+) failed", line),
                          "skipped": count(r"(\d+) skipped", line), "seconds": float(seconds)}})[log]


text = c.log("AD-05e-default.log")
D = arm("AD-05e-default.log")
assert re.search(r"default suite exit=0", text) and D["failed"] == 0 and D["passed"] == 657 and D["skipped"] == 358, D
D["subtests"] = int(re.search(r"(\d+) subtests passed", text).group(1))
D["collected"] = c.fact(collected=D["passed"] + D["skipped"])["collected"]
OLD = c.fact(old_passed=656, old_skipped=357, old_collected=1013)
S = c.fact(variants=D["passed"] - OLD["old_passed"], skipped=D["skipped"] - OLD["old_skipped"])
assert S["variants"] == 1 and S["skipped"] == 1 and D["subtests"] == 43, (S, D)
G, P, PA, RS, RP = arm("AD-05e-green-sqlite.log"), arm("AD-05e-green-postgres.log"), arm("AD-05e-postgres-affected.log"), arm("AD-05e-red-sqlite.log"), arm("AD-05e-red-postgres.log")
assert G["passed"] == 10 and P["passed"] == 20 and PA["passed"] == 81 and PA["failed"] == 0 and RS["failed"] == 1 and RP["failed"] == 2, (G, P, PA, RS, RP)
new_test = "test_bound_values_stay_out_of_database_error_text"
assert new_test in flat(TEST) and "hide_parameters=True" in flat("app/database.py")
lock = json.loads((REPO / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
before = json.loads(git_show := __import__("subprocess").run(["git", "-C", str(REPO), "show", "41e11d0:migrations/registry-runtime.lock.json"], capture_output=True, text=True, encoding="utf-8").stdout)["fingerprints"]
added = sorted(set(lock) - set(before))
assert len(added) == 1
FP = c.fact(fingerprint=added[0], fingerprints=len(lock))
assert "RESULT: APPROVED" in c.log("AD-05e-runtime-lock-append.log")
F = c.fact(**json.loads((W / "evidence" / "AD-05" / "review-facts.json").read_text(encoding="utf-8")))
FLOOR = c.fact(passed_before=635, passed_after=656, skipped_before=337, skipped_after=357, since="2cd7959", until="41e11d0")
PREV = c.fact(previous_total=222, previous_app=24)
routes = json.loads((W / "evidence" / "AD-05" / "body-id-routes.json").read_text(encoding="utf-8"))
N = c.fact(with_ids=sum(1 for row in routes if row["ids"]), swept=10, closed=1, remaining=13)
assert N["with_ids"] == 24 and N["swept"] + N["closed"] + N["remaining"] == 24, N
scripts = sorted(p.name for p in (W / "tmp").glob("r*.py") if re.fullmatch(r"r(17|18|19|20|21a|21b|22|23|24)\.py", p.name))
LINES = c.fact(scripts=len(scripts), script_lines=[len(p.read_text(encoding="utf-8").splitlines()) for p in (W / "tmp").glob("r*.py") if p.name in scripts])
assert F["runs"] == 8 and len(scripts) == 9 and F["kinds"].get("touches app, migrations or catalog", 0) == 0, (F, scripts)
mean = c.fact(mean=round(F["total"] / F["runs"]))["mean"]
low, high = min(LINES["script_lines"]), max(LINES["script_lines"])
kinds = F["kinds"]
sec, gsec, psec, pasec = (f"{value:.2f}".replace(".", ",") for value in (D["seconds"], G["seconds"], P["seconds"], PA["seconds"]))

# --- the third eight-run review, written above the earlier reviews -------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {T['review_no']}) · viết lúc {at} ngày {T['today']} ở đầu lượt AD-05 · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    "",
    f"Phạm vi: tám lượt định kỳ có tiến triển từ lượt mở lúc 23:19 ngày 11/12/2026 đến lượt mở lúc 01:21 ngày {T['today']}. Số lấy bằng script từ bảng lượt, từ Git (`{FLOOR['since']}` đến `{FLOOR['until']}`) và từ mã; script ở `$W/tmp/r25_facts2.py`, kết quả ở `$W/evidence/AD-05/review-facts.json`.",
    "",
    f"1. **Giá trị đã tạo.** (a) Gói XD-02 đủ số đo nền và giá để chủ dự án quyết về model (AD-36, mức L2). (b) M3 mở: ma trận tám phép thử âm bắt buộc đối chiếu với phép thử hiện có (AD-04, mức L2). (c) {F['test_total']} phép thử âm mới ở bốn tệp cho một phần dòng 8 và cho dòng 3 của ma trận ({N['swept']}/{N['with_ids']} thao tác của dòng 3 có phép thử, {N['closed']} ghi là không áp dụng): tất cả đạt trên SQLite và PostgreSQL lab, mỗi tệp có phép đối chứng dương và một đột biến làm đúng phép thử đỏ; mã hiện tại không lộ gì trên các đường đã thử. (d) Bốn phát hiện: AD-52 (sản phẩm không có trạng thái tạm ngưng tenant), AD-53 (server lab đóng kết nối thay vì trả 500), AD-54 (thứ tự lịch sử duyệt không ổn định khi đồng hồ thô), engine không ẩn tham số trong văn bản lỗi cơ sở dữ liệu (sửa ở lượt này). (e) Sàn test từ {FLOOR['passed_before']} lên {FLOOR['passed_after']} phép thử đạt. Chưa có: dòng mã sản phẩm nào đổi trong tám lượt (`app/` thêm 0 dòng; tám lượt trước đó là {PREV['previous_app']}); năng lực AI có bằng chứng vẫn bằng 0; giá trị cho người dùng thật.",
    "",
    f"2. **Thời gian.** Tám lượt dùng {F['total']} phút theo giờ ghi ở bảng lượt (tám lượt trước: {PREV['previous_total']}); trung bình {mean}, dài nhất {F['longest']} (lượt đầu, gồm dựng dụng cụ chốt chung), {F['over20']} trong tám lượt vượt mốc 20 phút. {F['commits']} commit kể từ `{FLOOR['since']}`: {kinds['documents only']} chỉ sửa tài liệu, {kinds['tests and documents']} sửa phép thử và tài liệu, 0 commit đụng `app/`. Dòng thêm và bớt: `tests/` thêm {F['by']['tests'][0]} bớt {F['by']['tests'][1]}; `docs/` thêm {F['by']['docs'][0]} bớt {F['by']['docs'][1]}.",
    "",
    f"3. **Vấn đề lặp lại.** (a) Mỗi lượt vẫn có một script lượt riêng trên dụng cụ chung: {LINES['scripts']} script cho tám lượt (r17 đến r24, lượt 21 có hai). Phần lớn lỗi cơ học sinh ở đó: chép giờ từ bản xem trước thay vì từ bản ghi (ba lượt liền, 22 đến 24), cộng nhầm số hạng mục (lượt 21 và 23), ngoặc đóng thừa để lại từ lượt 23 sang 24. (b) Viết ra điều chưa đọc: giả định mã trạng thái 403 trong khi sản phẩm trả 404 (lượt 24); viết «phản hồi 500» trong khi phép thử đỏ vì exception (lượt 22); tỉ lệ «6/9» với mẫu số sai (lượt 22). (c) Tệp bài học đã lên {F['lessons']} mục, nhưng cùng một lớp lỗi «ghi trước khi đọc» vẫn tái diễn mỗi lượt dưới hình mới.",
    "",
    f"4. **Quá phức tạp.** Có, ở script lượt: {low} đến {high} dòng chữ cho các lượt có cấu trúc y hệt nhau (thêm phép thử cho một dòng của ma trận). Dòng «Việc kế» và «Checkpoint» của sổ lặp lại ngữ cảnh dài mỗi lượt. Làm ở lượt này: review này; việc còn lại ở mục 10, điểm (3).",
    "",
    f"5. **Đào quá sâu một trường hợp.** Có, vừa phải: ba lượt (22 đến 24) cho dòng 3 của ma trận, tới {N['swept']} trên {N['with_ids']} thao tác có phép thử và {N['closed']} ghi là không áp dụng; {N['remaining']} thao tác còn lại thuộc các tính năng cần dựng dữ liệu phức tạp. Trong lúc đó bốn dòng có rủi ro cao hơn (4: lệnh nằm trong đầu ra mô hình; 7: chèn lời dẫn ở trang nghiên cứu; 2: khách duyệt thay khách khác; 1: quét từng loại tài nguyên) và phép thử âm ở cấp SQL (tiêu chí của M3) chưa có phép thử mới.",
    "",
    "6. **Chức năng quan trọng đang bị bỏ.** (a) Văn phong bản cho khách (như hai review trước). (b) Vòng khách duyệt hoặc từ chối bản bàn giao (AD-42). (c) Phép thử âm ở cấp SQL cho chính sách khối kế hoạch: vẫn chưa làm. (d) Hạng mục dặm cuối của M1: AD-39, AD-40, AD-41, AD-44 với AD-45. (e) Phát hiện mới chưa sửa: AD-54 (sửa được, cần migration), AD-53 (cần môi trường Linux để đo), AD-52 (chờ chủ dự án). Đã xong kể từ review trước: XD-02 có giá.",
    "",
    f"7. **Test chỉ chứng minh fixture.** (a) {F['test_total']} phép thử mới không rơi vào dạng này: mỗi tệp có phép đối chứng dương và một đột biến làm đúng phép thử đỏ. (b) Điểm mù đã ghi: ở server thật của lab một số yêu cầu lỗi bị ngắt kết nối, nên phép thử dòng 8 không kiểm được thân phản hồi ở chính những lần đó (AD-53). (c) Lớp phòng thủ thứ hai ở cơ sở dữ liệu (khóa ngoài) chỉ quan sát trên SQLite khi gỡ kiểm tra, chưa có phép thử riêng trên PostgreSQL. (d) Phép thử hành trình vẫn dùng tài khoản thử: như review trước.",
    "",
    "8. **Đơn giản hóa được.** (a) Một script chốt chung cho các lượt «thêm phép thử cho một dòng của ma trận»: tham số là tệp phép thử, dòng của ma trận, tiền tố log; bỏ chữ lặp. (b) Sổ: dòng «Việc kế» và «Checkpoint» chỉ giữ việc kế và con trỏ tới phiếu. (c) AD-05 làm theo rủi ro: phép thử ở cấp SQL, dòng 4, dòng 7, dòng 2, dòng 1 trước; 13 thao tác còn lại của dòng 3 làm sau. (d) Phát hiện nào vòng tự động sửa được trong khoảng mười dòng thì sửa ngay ở lượt kế tiếp (lượt này: `hide_parameters`).",
    "",
    "9. **Có cần chuyển trọng tâm.** Không đổi hướng: giữ thứ tự M1, M2, M3 đã duyệt. M2 vẫn chờ chủ dự án (XD-02 đã đủ giá; AD-35, AD-49, AD-50, AD-51). Trong M3 đổi thứ tự theo rủi ro như mục 8, điểm (c).",
    "",
    f"10. **Đổi cách làm từ lượt này.** (1) Sửa engine ẩn tham số trong văn bản lỗi: làm ở lượt này (`{C['code']}`), phép thử đỏ trước ở cả hai nhánh, xanh sau. (2) AD-05 theo thứ tự rủi ro: phép thử ở cấp SQL cho chính sách chèn `review_plan_context`, rồi dòng 4, dòng 7, dòng 2, dòng 1, rồi 13 thao tác còn lại của dòng 3, rồi phần dở của dòng 8. (3) Viết script chốt chung cho lượt thêm phép thử ở lượt kế; từ đó lượt thêm phép thử không viết script mới. (4) Giờ ở sổ lấy từ bản ghi bằng regex, không chép từ bản xem trước; đọc cuối các dòng dài trong bản xem trước. (5) AD-54 xếp sửa ngay sau khi xong các phép thử của M3.",
    "",
]
problems = [issue for line in REVIEW for issue in c._check(line)]
assert not problems, problems
c.review(REVIEW)

# --- the matrix document: new lines only, added to the part of AD-05 before the re-check section --------------------------
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
mrows = matrix.split(meol)
assert new_test not in matrix
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
ADD = [
    f"| {T['run']} | `{C['code']}` | 8 | `{TEST}::{new_test}` (một phép thử theo hai nhánh; nhánh SQLite chỉ đọc cấu hình engine) | đạt | đạt | Văn bản lỗi cơ sở dữ liệu không mang giá trị đã truyền vào câu lệnh: đỏ trước khi sửa ở cả hai nhánh (`$W/logs/AD-05e-red-sqlite.log`, `AD-05e-red-postgres.log`), xanh sau khi sửa; sửa: `hide_parameters=True` khi tạo engine ở `app/database.py` |",
    "",
    f"Lượt {T['run']}: phần (b) còn thiếu của dòng 8 (dòng log của server khi lỗi cơ sở dữ liệu) đã sửa và có phép thử. Còn thiếu của dòng 8: (a) các router ngoài `app/main.py`; (c) phản hồi 422 của route ngoài xác thực.",
    "",
]
problems = [issue for line in ADD for issue in c._check(line)]
assert not problems, problems
mrows[at_kiem:at_kiem] = ADD

# --- the ledger --------------------------------------------------------------------------------------------------------------
i = c._line("| Sàn test |")
row = c.rows[i]
a, b = row.index("Mặc định (SQLite): "), row.index("Lý do ghi ở trường 11 của phiếu AD-05.") + len("Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", row[a:b], f"Mặc định (SQLite): chạy lại ở lượt {at} ngày {T['today']} trên cây `{C['code']}` (đổi `app/database.py`: engine ẩn tham số trong văn bản lỗi; thêm {S['variants']} phép thử của `{TEST}`): {D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s). So với sàn trước đó ({OLD['old_passed']} đạt, {OLD['old_skipped']} bỏ qua): thêm {S['variants']} phép thử đạt và {S['skipped']} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab. Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", re.search(r"từ đó đến lượt \d\d:\d\d ngày 12/12/2026 không lượt nào đổi tệp dưới `app/` hay `migrations/` \(fingerprint vẫn `APPROVED`\)", c.rows[i]).group(0),
       f"đến lượt {at} ngày {T['today']} có một lượt đổi tệp dưới `app/` và `migrations/` (engine ẩn tham số trong văn bản lỗi, tệp khóa runtime), fingerprint mới `{FP['fingerprint'][:12]}` được ghi (APPROVED); nhánh PostgreSQL của bảy tệp liên quan chạy lại: {PA['passed']} đạt ({pasec} s); bộ PostgreSQL đầy đủ chưa chạy lại sau thay đổi này")
c.swap("| Sàn test |", "Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi ba tệp `app/` của AD-46, nên số đo của lượt 15:53 chưa phản ánh thay đổi này; ", "Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi ba tệp `app/` của AD-46 và sau lượt này, nên số đo của lượt 15:53 chưa phản ánh các thay đổi đó; ")
c.swap("| Fingerprint runtime |", "Đang `APPROVED`; bảng đầy đủ ở lưu trữ phần D", f"Đang `APPROVED`; fingerprint mới nhất `{FP['fingerprint'][:12]}` ghi ở lượt {at} ngày {T['today']} sau khi đổi `app/database.py` ({FP['fingerprints']} fingerprint trong tệp khóa); bảng đầy đủ ở lưu trữ phần D")
m = c._line("| Milestone |")
c.rows[m] = re.sub(r"\)+ \|$", ") |", c.rows[m])
c.swap("| Milestone |", re.search(r"và cho ba thao tác đơn giản còn lại từ lượt \d\d:\d\d\)", c.rows[m]).group(0)[:-1], f"và cho ba thao tác đơn giản còn lại từ lượt {re.search(r'và cho ba thao tác đơn giản còn lại từ lượt (\d\d:\d\d)\)', c.rows[m]).group(1)}; sửa đầu tiên của M3: engine ẩn tham số trong văn bản lỗi, lượt {at}")
m = c._line("| Milestone |")
c.rows[m] = re.sub(r"\)+ \|$", ") |", c.rows[m])
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày {T['today']}. Lượt này: review quản trị lần thứ ba (lưu trữ phần A) và sửa đầu tiên của M3: engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu (`{C['code']}`), phép thử `{TEST}::{new_test}` đỏ trước, xanh sau. Việc dang, làm tiếp theo thứ tự rủi ro: phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context`; dòng 4, dòng 7, dòng 2, dòng 1 của ma trận; 13 thao tác còn lại của dòng 3; phần dở của dòng 8 (a), (c). `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |", f"| Việc kế | `AD-05` theo thứ tự rủi ro đã ghi ở review lần thứ ba (lưu trữ phần A, mục 10): (1) phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context` của migration 027 (chạy trên PostgreSQL lab; khối sai digest, thiếu trường, thừa khóa); (2) dòng 4: một lời dẫn trong đầu ra mô hình hoặc trong tham số công cụ không đổi được chính sách, vai trò, phạm vi OAuth, ngân sách hay quyết định duyệt; (3) dòng 7: trang nghiên cứu có chèn lời dẫn đi qua đường yêu cầu thật không làm tăng quyền công cụ; (4) dòng 2: người của khách này không duyệt thay khách khác trong cùng tenant; (5) dòng 1: quét từng loại tài nguyên với người dùng của tenant khác; (6) 13 thao tác còn lại của dòng 3 (danh sách ở `$W/evidence/AD-05/body-id-routes.json`); (7) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực. Mỗi nhóm: đọc kiểm tra trong handler trước, phép thử đỏ trước ở nơi có lỗi thật, phép đối chứng dương, chạy trên SQLite và PostgreSQL lab. Việc kế riêng: viết script chốt chung cho lượt thêm phép thử. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: review quản trị lần thứ ba (tám lượt dùng {F['total']} phút, {F['commits']} commit, 0 dòng mã sản phẩm), rồi `AD-05` (IN_PROGRESS): sửa engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu (`{C['code']}`), không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Phép thử `{new_test}` đỏ trước khi sửa ở cả hai nhánh ({RS['failed']} và {RP['failed']} lỗi), xanh sau: tệp `{TEST}` {G['passed']} đạt trên SQLite, {P['passed']} đạt trên nhánh PostgreSQL lab; nhánh PostgreSQL của bảy tệp liên quan {PA['passed']} đạt. Fingerprint runtime mới ghi (APPROVED). Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({sec} s) |")
c.swap("| Lịch |", re.search(r"Hai mươi bốn lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, lần kế tiếp mở đầu lượt sau", c.rows[c._line("| Lịch |")]).group(0), f"Hai mươi lăm lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt {at} ngày {T['today']}, review kế tiếp sau tám lượt có tiến triển nữa")
c.swap("| Lịch |", re.search(r"\(lần kiểm gần nhất 12/12/2026 lúc \d\d:\d\d\)", c.rows[c._line("| Lịch |")]).group(0), f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.swap("| AD-05 |", "còn 13 thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS", f"lượt {at} ngày {T['today']}: lỗi lộ ra đầu tiên được sửa (engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu, `{C['code']}`, phép thử đỏ trước xanh sau); thứ tự việc còn lại đổi theo rủi ro ở review lần thứ ba; còn dòng 4, 7, 2, 1, phép thử ở cấp SQL, 13 thao tác của dòng 3 và phần dở của dòng 8 | IN_PROGRESS")
c.replace("**Checkpoint cho lượt kế", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: `AD-05` theo thứ tự rủi ro ở dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», mục 10 của review lần thứ ba ở lưu trữ phần A, trường 6 và 15 của phiếu AD-05 ở mục 8, cột «Còn thiếu» của dòng cần làm và phần «Dòng thêm bởi AD-05» trong `{MATRIX}`. Việc của lượt: phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context` (đọc `migrations/027_review_plan_context.sql` và phép thử hiện có trong `tests/test_review_lifecycle.py` trước), rồi dòng 4 nếu còn thời gian; viết script chốt chung cho lượt thêm phép thử khi bắt đầu lượt đó. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định khi có thay đổi mã. Không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; fingerprint runtime `APPROVED`. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết công cụ chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.counters(25, 25, 0, 5, 0, 25, f"Sau một lần review 8; review gần nhất ở đầu lượt {at} ngày {T['today']}")
i11, i12 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 11.", "## 12."))
risk = next(n for n in range(i11, i12) if "hide_parameters" in c.rows[n])
c.swap("| Văn bản exception khi lỗi cơ sở dữ liệu mang tham số", "vì engine chưa đặt `hide_parameters`", f"vì trước lượt {at} engine chưa đặt `hide_parameters`")
c.swap("| Văn bản exception khi lỗi cơ sở dữ liệu mang tham số", re.search(r"\| Mở từ lượt \d\d:\d\d ngày 12/12/2026 \|$", c.rows[risk]).group(0), f"| Đóng ở lượt {at} ngày {T['today']}: `hide_parameters=True` ở `app/database.py` (`{C['code']}`), phép thử `{new_test}` |")
i7, i8 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 7.", "## 8."))
states = [line.rstrip().rstrip("|").rstrip().rsplit("|", 1)[-1].strip() for line in c.rows[i7:i8] if line.startswith("| AD-")]
I = c.fact(items=len(states), done=states.count("DONE"), opened=states.count("OPEN"), working=states.count("IN_PROGRESS"), blocked=states.count("BLOCKED-OWNER"))
assert (I["items"], I["done"], I["opened"], I["working"], I["blocked"]) == (55, 13, 38, 1, 3), I
HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"


def brief_line(field):
    start = c._line(HEAD)
    end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
    found = [i for i in range(start, end) if c.rows[i].startswith(f"| {field} |")]
    assert len(found) == 1, (field, len(found))
    return c.rows[found[0]]


for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(brief_line(field)))
c.brief(HEAD, "6. Scope", f"Tiến độ ở lượt {at} ngày {T['today']}: sửa lỗi lộ ra đầu tiên, engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu (`{C['code']}`); từ đây làm theo thứ tự rủi ro: phép thử ở cấp SQL, dòng 4, 7, 2, 1, rồi 13 thao tác còn lại của dòng 3, rồi phần dở của dòng 8.")
c.brief(HEAD, "10. Acceptance criteria", f"Tiến độ ở lượt {at}: tiêu chí (3) «lỗi lộ ra được sửa» có trường hợp đầu tiên (một lỗi sửa, có phép thử); tiêu chí (2) và (4) chưa đạt.")
c.brief(HEAD, "11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {at}: {S['skipped']} biến thể nhánh PostgreSQL của phép thử mới trong `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: tệp {P['passed']} đạt; bảy tệp liên quan {PA['passed']} đạt ({pasec} s).")
c.brief(HEAD, "14. Required evidence", f"Thêm ở lượt {at}: `$W/logs/AD-05e-red-sqlite.log`, `AD-05e-red-postgres.log` (đỏ trước khi sửa), `AD-05e-green-sqlite.log`, `AD-05e-green-postgres.log`, `AD-05e-postgres-affected.log`, `AD-05e-runtime-lock-append.log`, `AD-05e-ruff.log`, `AD-05e-default.log`; `$W/evidence/AD-05/review-facts.json` (số liệu của review lần thứ ba).")
c.brief(HEAD, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế bắt đầu bằng phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context`; thứ tự rủi ro ở review lần thứ ba, mục 10.")

# --- the archive and the lessons ----------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {at} | AD-05 | Review quản trị lần thứ ba: tám lượt dùng {F['total']} phút, {F['commits']} commit, 0 dòng mã sản phẩm; bốn phát hiện ghi lại, một sửa ở lượt này. Sửa engine ẩn tham số trong văn bản lỗi cơ sở dữ liệu (`{C['code']}`): phép thử `{new_test}` đỏ trước khi sửa ở cả hai nhánh, xanh sau; fingerprint runtime mới ghi (APPROVED). Không gọi mô hình ({calls['before']} trước, {calls['after']} sau). | `{C['code']}` (sửa mã, tệp khóa runtime, phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab: tệp `{TEST}` {P['passed']} đạt, bảy tệp liên quan {PA['passed']} đạt; `$W/logs/AD-05e-*` | AD-05: phép thử ở cấp SQL cho `review_plan_context`, rồi dòng 4, 7, 2, 1, rồi 13 thao tác còn lại của dòng 3, rồi phần dở của dòng 8; viết script chốt chung cho lượt thêm phép thử |")
c.decision(f"| {T['today']} | Sửa ngay phát hiện vòng tự động sửa được trong khoảng mười dòng: engine tạo với `hide_parameters=True` để giá trị truyền vào câu lệnh không lọt vào văn bản lỗi (vào tệp nhật ký của server) | Một dòng đổi ở `app/database.py`, phép thử đỏ trước ở cả hai nhánh; để dành thì lỗi cứ nằm trong danh sách | Đợi gộp với việc khác (chậm); chỉ ghi rủi ro không sửa (đã để một lượt) | Văn bản lỗi mất cả giá trị dùng để chẩn đoán; muốn chẩn đoán thì bật ở phiên gỡ lỗi có kiểm soát | Vòng tự động |")
c.decision(f"| {T['today']} | AD-05 làm theo thứ tự rủi ro: phép thử ở cấp SQL cho chính sách chèn `review_plan_context`, rồi dòng 4, 7, 2, 1 của ma trận, rồi 13 thao tác còn lại của dòng 3, rồi phần dở của dòng 8 | Ba lượt cho dòng 3 đã tới các thao tác cần dựng dữ liệu phức tạp; bốn dòng có rủi ro cao hơn và tiêu chí (4) của M3 chưa có phép thử mới | Làm hết dòng 3 trước (trọn một dòng nhưng chậm tới rủi ro cao); đổi thứ tự milestone (không thuộc quyền) | Ma trận để lộ 13 thao tác của dòng 3 chưa có phép thử trong vài lượt nữa | Vòng tự động |")
c.measure(f"| Bộ mặc định, cây `{C['code']}`, lượt {at} ngày {T['today']} | {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); thu thập {D['collected']}. Nhánh PostgreSQL lab: `{TEST}` {P['passed']} đạt ({psec} s); bảy tệp liên quan {PA['passed']} đạt ({pasec} s). Fingerprint runtime `{FP['fingerprint'][:12]}` ghi sau khi đổi `app/database.py` |")
c.lesson(f"Một phát hiện mà vòng tự động sửa được trong khoảng mười dòng thì sửa ở lượt kế tiếp, không để nằm trong danh sách: lỗi engine không ẩn tham số trong văn bản lỗi đã được ghi ở lượt 21 và chỉ sửa ở lượt {T['run']}.")
c.lesson("Chạy `git add` trong một lệnh riêng ngay trước `git status --short` và commit: hai lần thêm tệp khóa runtime cùng các tệp khác ngay sau một lệnh có heredoc, Git báo không tìm thấy đường dẫn dù tệp đang theo dõi và đã sửa; thêm riêng thì được.")
assert c.write() == "written"
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
print("matrix written")
