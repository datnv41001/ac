"""Run 50: the sixth eight-run review at the head of an AD-05 run. No new test: the remaining part of row 3 needs a pipeline that was not
built in this run, and the review moves the light gaps of the matrix ahead of it. Every number in a text comes from review8-6-facts.json,
from the two classification counts or from the ledger row it replaces.
Usage: r50.py <repo> <W> [--dry]"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402
from run_docs_lib import num  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
c = Closing(repo, W, DRY, "r50")
T = c.clock()
AT, TODAY = T["at"], "12/12/2026"
F = c.fact(**json.loads((W / "tmp" / "review8-6-facts.json").read_text(encoding="utf-8")))
PREV = c.fact(**json.loads((W / "evidence" / "AD-05" / "review8-5-facts.json").read_text(encoding="utf-8")))
assert F["status_effective"] == {"tested": 38, "reason": 13, "open": 3} and F["kind_total"]["a name from a fixed vocabulary, not a record selector"] == 2, F["status_effective"]
K = F["kind_total"]
G, S, C = F["growth"], F["suite_numbers"], F["counters"]
RUN, CLOCK = F["runs"], {row["run"]: row for row in F["clock"]}
assert [row["run"] for row in RUN] == list(range(42, 50)) and F["ad05_streak"] == 29 and F["row3"]["new_open_routes"] == ["POST …/workforce/runs/{rid}/storyboard-edition"]
N = c.fact(
    review_no=6, next_review_no=7, run=50, next_run=51, review7_run=58, first_run=RUN[0]["run"], last_run=RUN[-1]["run"], runs=[42, 43, 44, 45, 46, 47, 48, 49],
    over_minutes=30, http=[404, 409, 422, 500], fields_file=29,
    unchecked_then=sum(F["status_effective"].values()), tested=F["status_effective"]["tested"], reason=F["status_effective"]["reason"], open=F["status_effective"]["open"],
    nonselect=K["a name from a fixed vocabulary, not a record selector"] + K["compared with the manifest's own target before any lookup, not a record selector"],
    unswept=F["row3"]["studio"]["routes"] + len(F["row3"]["new_open_routes"]), studio_routes=F["row3"]["studio"]["routes"], new_open_routes=len(F["row3"]["new_open_routes"]),
    real_total=F["real_total"], real_mean=F["real_mean"], real_longest=F["real_longest"], over30=F["real_over30"], previous_steady=PREV["steady_total"],
    suite_runs=F["suite_runs"], suite_total=F["suite_total"], suite_min=F["suite_min"], suite_max=F["suite_max"],
    suite_minutes=round(F["suite_total"] / 60), share=round(F["suite_total"] / 60 / F["real_total"] * 100),
    runs_with_result=F["mutation_outcomes"]["red"] + F["mutation_outcomes"]["green"] + F["mutation_outcomes"]["error"],
    mutation_logs=F["mutation_logs"], traces=F["mutation_traces"], red=F["mutation_outcomes"]["red"], green=F["mutation_outcomes"]["green"], error=F["mutation_outcomes"]["error"],
    no_summary=F["mutation_outcomes"]["no summary line"], mutation_seconds=F["mutation_seconds"], busy=F["busy_in_cycle"],
    commits=F["commits"], docs_only=F["kinds"]["documents only"], test_commits=F["kinds"]["tests and documents"], test_total=F["test_total"], test_files=F["test_files"],
    lessons_then=F["lessons_then"], lessons_now=F["lessons_now"], streak=F["ad05_streak"], selectors=F["status_effective"]["tested"] - K["a name from a fixed vocabulary, not a record selector"]
    - K["compared with the manifest's own target before any lookup, not a record selector"],
    ledger_then=G["ledger"][0], ledger_now=G["ledger"][1], ledger_added=G["ledger"][1] - G["ledger"][0], ledger_pct=round((G["ledger"][1] - G["ledger"][0]) / G["ledger"][0] * 100),
    fields_then=sum(G[key][0] for key in ("6", "10", "11", "14", "15")), fields_now=sum(G[key][1] for key in ("6", "10", "11", "14", "15")),
    f11_added=G["11"][1] - G["11"][0], f14_added=G["14"][1] - G["14"][0],
    collected_then=S["then"]["collected"], collected_now=S["now"]["collected"], passed_then=S["then"]["passed"], passed_now=S["now"]["passed"],
    skipped_now=S["now"]["skipped"], since32_now=C["now"][5], since32_next=C["now"][5] + 1, nolock_now=C["now"][3],
)
N["fields_added"] = N["fields_now"] - N["fields_then"]
N.update(c.fact(fields_added=N["fields_added"], fields_pct=round(N["fields_added"] / N["fields_then"] * 100)))
assert (N["selectors"], N["nonselect"], N["unswept"], N["runs_with_result"]) == (34, 4, 6, 44), (N["selectors"], N["nonselect"], N["unswept"], N["runs_with_result"])
assert N["fields_then"] == 36834 and N["unchecked_then"] == 54, (N["fields_then"], N["unchecked_then"])
CLOCK_RUN_BEGIN = "19:20"  # the lock of this run was taken at 19:20:03 (AD-05ae-lock.txt)
LOCK = c.fact(first=CLOCK[42]["began"][:5], last=CLOCK[49]["released"][:5])
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05ae-lock.txt").read_text(encoding="utf-8")).group(1)
N["first"], N["last"] = LOCK["first"], LOCK["last"]
assert started == CLOCK_RUN_BEGIN, started
APP = c.automation("AD-05ae-automation-check.log")
c.tally_folded()
H = c.head()
floor = [row for row in c.rows if row.startswith("| Sàn test |")]
assert len(floor) == 1 and "(474,26 s)" in floor[0] and "1070 phép thử thu thập, 683 đạt, 387 bỏ qua" in floor[0], floor[0][:80]
FL = c.fact(floor_seconds=474.26, floor=[1070, 683, 387, 43])
blocker = [row for row in c.rows if row.startswith("| Chín dòng thiếu của ma trận") ]
assert len(blocker) == 1
ROW3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker[0]).groups()))))
assert (ROW3["tested_routes"], ROW3["row3_routes"], ROW3["reason_routes"]) == (30, 39, 2), ROW3
c.fact(rows=[1, 2, 3, 4, 5, 6, 7, 8, 9], review8=8, g=[1, 6, 7, 8, 9], m=[1, 2, 3], tools=[38, 43, 48, 49], prefix="AD-05ae", brief_fields=[6, 9, 10, 11, 14, 15], code=[200, 201, 500])
d = lambda value: f"{value:.1f}".replace(".", ",")
d2 = lambda value: f"{value:.2f}".replace(".", ",")
UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    """A run count in words, lower case (12 → «mười hai», 50 → «năm mươi»)."""
    if value < 10:
        return UNITS[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + UNITS[value % 10])
    return UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + UNITS[value % 10])


assert (words(N["run"]), words(N["nolock_now"])) == ("năm mươi", "mười hai"), (words(N["run"]), words(N["nolock_now"]))
n = num


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


# --- the sixth eight-run review, written above the earlier reviews -----------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {N['review_no']}) · viết lúc {AT} ngày {TODAY} ở đầu lượt AD-05 · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    "",
    f"Phạm vi: tám lượt định kỳ có tiến triển từ lượt mở lúc {N['first']} ngày {TODAY} (lượt {N['first_run']}) đến lượt đóng lúc {N['last']} ngày {TODAY} (lượt {N['last_run']}), tất cả là AD-05. "
    f"Số lấy bằng script từ bảng lượt, từ giờ khóa thật của từng lượt (bản sao đã che token của tệp khóa và nhật ký nhả khóa), từ Git (`a4e5764` đến `56bc3e8`), từ mã nguồn phép thử, từ "
    f"{n(N['mutation_logs'])} tệp nhật ký đột biến và từ bốn tệp xếp loại; script ở `$W/tmp/r50_facts.py`, kết quả ở `$W/evidence/AD-05/review8-6-facts.json`. Phần chiến lược đã ghi ở lần rà 32 (lưu trữ phần A), không lặp lại.",
    "",
    f"1. **Giá trị đã tạo.** (a) {n(N['unchecked_then'])} trường mã của dòng 3 chưa từng đối chiếu ở review lần trước nay có {n(N['tested'])} trường có phép thử đối chiếu và {n(N['reason'])} trường có lý do; "
    f"{n(N['open'])} trường còn mở (`distribution.*` của route sửa storyboard). Trong {n(N['tested'])} trường có phép thử, {n(N['selectors'])} trường chọn bản ghi thật sự; {n(N['nonselect'])} trường hóa ra bị từ chối "
    f"trước mọi câu tra (hai trường là tên trong từ vựng cố định, hai trường ở `target` của route ủy quyền tri thức bị từ chối ở phép so cặp). (b) {n(N['test_total'])} phép thử âm mới trong {n(N['test_files'])} tệp; "
    f"bộ mặc định từ {N['collected_then']} lên {N['collected_now']} phép thử thu thập ({N['passed_then']} lên {N['passed_now']} đạt). (c) Không lỗi bảo mật nào lộ ra: {n(N['commits'])} commit của tám lượt, "
    f"không commit nào chạm tệp dưới `app/` hay `migrations/`. (d) AD-05 là hạng mục của {n(N['streak'])} dòng lượt liên tiếp và chưa đóng; tiêu chí (2) của M3 vẫn chưa đạt.",
    "",
    f"2. **Thời gian.** Tám lượt giữ khóa {d(N['real_total'])} phút theo giờ khóa thật (trung bình {d(N['real_mean'])}; dài nhất {d(N['real_longest'])}; {n(N['over30'])} lượt trên {n(N['over_minutes'])} phút); "
    f"tám lượt trước dùng {n(N['previous_steady'])} phút không tính lượt gián đoạn. Bộ mặc định chạy {n(N['suite_runs'])} lần, tổng {n(N['suite_total'])} giây ({n(N['suite_minutes'])} phút): {n(N['share'])}% thời gian giữ khóa; "
    f"lần nhanh nhất {n(N['suite_min'])} giây, chậm nhất {n(N['suite_max'])}. {n(N['runs_with_result'])} lần chạy đột biến có kết quả chỉ dùng {n(N['mutation_seconds'])} giây: thời gian còn lại là đọc handler, dựng fixture, "
    f"viết phép thử và ghi chép. {n(N['busy'])} lượt định kỳ tới trong lúc giữ khóa ghi là BUSY. Cả tám lượt không gọi mô hình.",
    "",
    f"3. **Vấn đề lặp lại.** (a) Đột biến: {n(N['mutation_logs'])} tệp mang tên đột biến; {n(N['runs_with_result'])} lần chạy có kết quả pytest: {n(N['red'])} đỏ, {n(N['green'])} còn xanh, {n(N['error'])} lỗi; "
    f"{n(N['no_summary'] + N['traces'])} tệp khác không phải kết quả pytest ({n(N['traces'])} tệp vết; {n(N['no_summary'])} tệp log: một bản liệt kê tệp đặc tả của công cụ đột biến nhiều lớp, `AD-05y-mutations.log`, và một lần gãy khi nạp mã bị đột biến, `AD-05y-mutation-pin-unbalanced.log`). "
    f"Sổ ghi ba lần đỏ sai chỗ hoặc sai lý do (`AD-05y-mutation-pin.log` ở ba lần chạy đầu, `AD-05z-mutation-snapshot-trace-500.log`, "
    f"`AD-05ab-mutation-receipt-lookup-broken-spec.log`), cùng các lần lặp: bốn lần trên bản đầu của phép thử ở lượt {N['runs'][4]}, hai lần lặp nhánh SQLite ở lượt {N['runs'][5]}, hai lần lặp phép thăm dò ở lượt {N['runs'][6]}. "
    f"{n(N['green'])} lần còn xanh đều vì lớp khác giữ (RLS ở PostgreSQL, hoặc lớp ứng dụng thứ hai đến thứ tư). (b) Đột biến bằng tệp không dùng được cho hành trình cần fingerprint runtime: lượt {N['runs'][3]} và lượt {N['runs'][6]} "
    f"phải viết phép thăm dò trong bộ nhớ, mỗi lượt hai đến ba lần chạy mới ra vết. (c) Mỗi lượt vẫn có vài lần số hoặc mỏ neo gõ tay bị assert của script chốt bắt trước khi ghi (ghi chú phiên của lượt {N['runs'][5]} đến lượt {N['runs'][7]}, "
    f"không có trong log); không lỗi nào tới sổ. (d) Nhãn giờ của lượt {N['runs'][7]} trong sổ là 19:02 (giờ dự kiến chốt) trong khi ghi thật lúc 19:05; từ lượt này nhãn giờ lấy từ giờ ghi thật.",
    "",
    f"4. **Quá phức tạp.** Có, ở ghi chép, và chưa giảm được như review lần trước định: sổ dài từ {n(N['ledger_then'])} lên {n(N['ledger_now'])} ký tự (thêm {n(N['ledger_added'])}, {n(N['ledger_pct'])}%); "
    f"năm trường 6, 10, 11, 14 và 15 của phiếu AD-05 từ {n(N['fields_then'])} lên {n(N['fields_now'])} ký tự (thêm {n(N['fields_added'])}, {n(N['fields_pct'])}%), trong đó trường 11 thêm {n(N['f11_added'])} và trường 14 thêm "
    f"{n(N['f14_added'])}, vì mỗi lượt liệt kê lại từng tệp log. Mỗi lượt vẫn sinh một script đặc tả mới từ script của lượt trước. Công cụ thì không: hai công cụ chốt dùng chung.",
    "",
    f"5. **Đào sâu một trường hợp.** Có, và rõ hơn lần trước: {n(N['streak'])} dòng lượt liên tiếp chỉ làm AD-05; trong tám lượt này toàn bộ thời gian dành cho dòng 3, và {n(N['test_total'])} phép thử âm mới không lộ lỗi nào. "
    f"Phần còn lại của M3: {n(N['unswept'])} thao tác của dòng 3 ({n(N['studio_routes'])} route sản xuất Studio và route sửa storyboard), {n(N['open'])} trường `distribution.*`, phần dở của dòng 8, nhánh «khối đúng được chấp nhận», "
    f"các đường workforce của dòng 4 và dòng 7, các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. Ước lượng của tôi, không phải số đo: với nhịp hiện tại còn ít nhất sáu lượt.",
    "",
    f"6. **Chức năng quan trọng đang bị bỏ.** Như năm lần trước: vòng khách duyệt hoặc từ chối bản bàn giao (AD-42); khối truy nguồn và trạng thái run sau khi chia sẻ (AD-39); bốn module của giai đoạn 3 (AD-06 đến AD-09); "
    f"nghiên cứu nhu cầu người dùng (AD-20, chờ đề xuất G-8). Hai lỗi thật đang mở có thứ tự ưu tiên thấp hơn M3: thứ tự lịch sử duyệt ngẫu nhiên khi đồng hồ thô (AD-54) và kết nối bị đóng thay vì trả {N['http'][3]} ở server lab Windows (AD-53).",
    "",
    f"7. **Test chỉ chứng minh fixture.** {n(N['test_total'])} phép thử âm mới đều chứng minh bằng mã trạng thái ({N['http'][0]}, {N['http'][1]} hoặc {N['http'][2]}) kèm một đối chứng dương; chưa phép thử nào cho thấy người dùng thật "
    f"dùng được đường dương. Bỏ đúng một lớp thì phần lớn phép thử đỏ ngay; hai chỗ chỉ đỏ khi bỏ nhiều lớp (route duyệt đơn giá cần bỏ bốn lớp; tra brief trong `target` của các route marketing cần bỏ hai lớp); phép thử của lượt {N['runs'][3]} "
    f"(lệnh chạy brief) không đột biến một lớp nào làm đỏ, vì ở PostgreSQL RLS giữ và ở SQLite route từ chối trước khi tra. Nghĩa là phép thử chứng minh có ít nhất một lớp giữ; nó chứng minh lớp nào giữ chỉ khi có ghi vết.",
    "",
    f"8. **Đơn giản hóa.** (a) Đột biến: mỗi phép thử âm một đột biến hẹp bằng tệp, chạy ở nhánh làm phép thử đỏ, bằng hai công cụ có sẵn; còn xanh thì ghi «lớp khác giữ» rồi dừng: không bỏ thêm lớp, không viết phép thăm dò trong bộ nhớ; "
    f"với hành trình cần fingerprint runtime ghi «không đột biến được bằng tệp» và không thay bằng cách khác. Bỏ thêm lớp chỉ làm khi báo cáo đóng M3 cần số lớp của một route. (b) Ghi chép: trường 14 của phiếu chỉ ghi tiền tố log của lượt "
    f"và tên tệp bằng chứng không phải log; trường 11 mỗi lượt một câu (lý do số bỏ qua tăng và kết quả đột biến). (c) Fixture dùng lại: dựng một lần đường ống cần run thật cho cả nhóm còn lại của dòng 3 và các đường workforce của dòng 4, "
    f"dòng 7; trước khi dựng, ghi ngân sách mô hình ở trường 9 nếu đường ống cần mô hình (fixture `pool` dựng `Lab` của `tests/pool_lab.py`, mà `Worker.complete` của Lab gọi mô hình; chưa kiểm trong lượt này xem năm route sản xuất Studio "
    f"có tới được bằng dữ liệu dựng sẵn không cần mô hình không). (d) Bài học: từ {n(N['lessons_then'])} lên {n(N['lessons_now'])} trong tám lượt; giữ quy tắc chỉ ghi bài học đổi được hành động của lượt sau.",
    "",
    f"9. **Chuyển trọng tâm.** Không đổi thứ tự milestone: M3 là việc bắt buộc theo lộ trình đã duyệt và chưa đạt tiêu chí (2). Đổi thứ tự trong AD-05: làm trước ba phần không cần đường ống mới (phần dở của dòng 8; nhánh «khối đúng được "
    f"chấp nhận»; các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant), rồi dựng một lần đường ống cho nhóm còn lại của dòng 3 và các đường workforce của dòng 4, dòng 7, rồi báo cáo đóng M3. Lý do: ba phần đó che ba dạng "
    f"tấn công khác nhau (dữ liệu lọt vào phản hồi lỗi, chính sách ở cấp SQL, quyền duyệt và ghi giữa hai tenant), trong khi phần đuôi của dòng 3 thêm phép thử cho dạng đã có {n(N['selectors'])} trường đối chiếu.",
    "",
    f"10. **Đổi cách làm từ lượt {N['next_run']}.** (1) Thứ tự như mục 9. (2) Đột biến một lần mỗi phép thử, như mục 8, đoạn a. (3) Ghi chép ngắn, như mục 8, đoạn b. (4) Nhãn giờ trong sổ lấy từ giờ ghi thật. (5) Sửa bằng chứng ở lượt này: `kind` của "
    f"{n(N['nonselect'])} trường trong `row3-unchecked-fields-classification.json` ghi theo handler (script `$W/tmp/r50_fix_kinds.py`). (6) Dòng «Lịch» ghi thẳng số lượt mở review kế (lượt {N['review7_run']}); câu «review kế tiếp sau N lượt» "
    f"của các lượt trước đếm từ bộ đếm nên lệch một lượt. {n(N['commits'])} commit của tám lượt: {n(N['docs_only'])} chỉ tài liệu, {n(N['test_commits'])} có phép thử, không commit nào chạm tệp dưới `app/` hay `migrations/`. Lượt này không có phép thử mới "
    f"và không chạy bộ mặc định vì không đổi tệp dưới `tests/` hay `app/`.",
    "",
]
c.review(REVIEW)

# --- the ledger -------------------------------------------------------------------------------------------------------------
c.swap("| Milestone |", "Review quản trị sau tám lượt có tiến triển: lần thứ 5 viết ở lượt 15:27 ngày 12/12/2026 (lưu trữ phần A).",
       f"Review quản trị sau tám lượt có tiến triển: lần thứ {N['review_no']} viết ở lượt {AT} ngày {TODAY}, lần thứ 5 ở lượt 15:27 (lưu trữ phần A).")
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: review quản trị tám lượt (lần thứ {N['review_no']}) ở đầu lượt, không có phép thử mới. "
          f"Tám lượt từ {N['first']} đến {N['last']}: {d(N['real_total'])} phút theo giờ khóa thật, {n(N['test_total'])} phép thử âm mới trong {n(N['test_files'])} tệp, {n(N['tested'])} trường mã của dòng 3 được đối chiếu thêm và "
          f"{n(N['reason'])} trường có lý do, không lỗi nào lộ ra, không gọi mô hình. Kết luận: ghi chép vẫn nặng (năm trường của phiếu thêm {n(N['fields_added'])} ký tự); đột biến rẻ về thời gian chạy ({n(N['runs_with_result'])} lần chỉ "
          f"{n(N['mutation_seconds'])} giây) nhưng sinh nhiều lần lặp và sai lý do. Đổi từ lượt {N['next_run']}: làm trước phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant; "
          f"mỗi phép thử một đột biến hẹp; ghi chép ngắn lại. Dòng 3: còn {n(N['unswept'])} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({n(N['studio_routes'])} thao tác sản xuất studio và {n(N['new_open_routes'])} route mới của kiểm kê ba), "
          f"{n(N['open'])} trường chưa đối chiếu với phép thử ({n(N['open'])} trường `distribution.*` còn mở của route sửa storyboard). Không sửa mã sản phẩm. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
trust("| Việc kế |")
c.replace("| Việc kế |",
          f"| Việc kế | `AD-05`, từ lượt {N['next_run']} theo thứ tự mới của review lần thứ {N['review_no']}: (1) phần dở của dòng 8: phản hồi {N['http'][2]} của route ngoài xác thực (phép thử có sẵn chỉ đo `register` và `login`; `app/main.py` còn làm chung "
          f"phản hồi cho `verify_email`, `preview_link`, `accept_link`, `reauthenticate`; việc đầu là liệt kê mọi route nhận thân mà không qua xác thực), rồi router xếp ngoài `app/main.py` (`c3_strategy_handoff.router` qua `c3_studio_routes.py`) và điểm gắn "
          f"`/static`: route nào trả lỗi có thân thì viết phép thử, không có thì ghi lý do; (2) nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`; (3) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant; (4) dựng một lần "
          f"đường ống cần run thật cho nhóm còn lại của dòng 3 ({n(N['studio_routes'])} thao tác sản xuất studio dưới `…/deliverables/<did>/studio/production/` và {n(N['open'])} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition`) và các đường "
          f"workforce còn lại của dòng 4 và dòng 7: đọc trước phép thử có sẵn của các route này; nếu cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi. Sau (1) đến (4): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao. "
          f"Cách làm của mỗi nhóm (quyết định ở lưu trữ phần B): đọc handler và xếp trường mã theo loại tham chiếu trước khi viết (mẫu ở `$W/evidence/AD-05/row3-workforce-group-classification.json`; bốn bảng xếp loại đã đóng); từ chối ở mọi thao tác của nhóm, "
          f"một phép đối chứng dương, chạy trên SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng; một đột biến hẹp bằng tệp mỗi phép thử (`$W/tmp/code_mutate.py` chỉ chạy SQLite; `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`, tệp môi trường "
          f"của lab không đặt biến này), còn xanh thì ghi «lớp khác giữ» rồi dừng, không bỏ thêm lớp, không viết phép thăm dò mới; chạy đột biến trước bộ mặc định. Ghi chép ngắn: trường 14 chỉ ghi tiền tố log của lượt và tên tệp bằng chứng không phải log, trường 11 mỗi lượt "
          f"một câu. Route mới hoặc trường mã mới làm `tests/test_body_identifier_inventory.py` đỏ: khi đó quét route hoặc trường đó, hoặc ghi lý do, rồi mới sửa bảng ghim. Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r49.json`, dựng bởi "
          f"`$W/tmp/r49_spec.py <r48.json> <classification json> <repo> <W> <out>`); sáu bộ đếm của mục 0 do bộ sinh đọc từ commit ghi sổ của lượt trước rồi cộng một (sau một lượt review bộ đếm «từ review 8» bằng 0 nên lượt kế ghi 1); nhãn giờ lấy từ giờ ghi thật; "
          f"quét bằng `$W/tmp/spec_scan.py`; đọc bản xem trước bằng `$W/tmp/r43_preview_rows.py <preview> <repo> <out>`; đếm ô của từng dòng bảng bằng `$W/tmp/r38_check_preview.py`; chạy `--dry` và đọc bản xem trước rồi mới ghi. Bài học chỉ ghi khi đổi được hành động "
          f"của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi "
          f"`migrate` (hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), "
          f"AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7, G-8 và G-9. Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). Review quản trị tám lượt (lần thứ {N['review_no']}) ở đầu lượt: tám lượt {N['first_run']} đến "
          f"{N['last_run']} dùng {d(N['real_total'])} phút theo giờ khóa thật; {n(N['test_total'])} phép thử âm mới trong {n(N['test_files'])} tệp; {n(N['tested'])} trường mã của dòng 3 được đối chiếu thêm, {n(N['reason'])} trường có lý do, {n(N['open'])} trường còn mở; "
          f"không lỗi nào lộ ra; không commit nào chạm mã sản phẩm. Kết luận và cách làm mới ở lưu trữ phần A (review lần thứ {N['review_no']}) và phần B. Sửa bằng chứng: `kind` của {n(N['nonselect'])} trường trong bảng xếp loại {n(N['fields_file'])} trường. "
          f"Không có phép thử mới, không chạy bộ mặc định vì không đổi tệp dưới `tests/` hay `app/`. Bộ mặc định giữ số của lượt 19:05 ngày 12/12/2026: {FL['floor'][0]} thu thập, {FL['floor'][1]} đạt, {FL['floor'][2]} bỏ qua, 0 lỗi, {FL['floor'][3]} subtest đạt "
          f"({d2(FL['floor_seconds'])} s) trên cây `c6b89d3` |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['app']['checked']}). Ứng dụng báo `enabled` {APP['app']['enabled']}, trạng thái `{APP['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(N['nolock_now'])} lượt không có khóa; review 8 gần nhất ở đầu lượt {AT} ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(N["run"], N["run"], 0, N["nolock_now"], 0, N["since32_next"], f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt {AT} ngày 12/12/2026")
c.items(55, 13)
c.swap("| AD-05 |", " worker pool | IN_PROGRESS",
       f" worker pool; lượt {AT} ngày 12/12/2026: review quản trị tám lượt (lần thứ {N['review_no']}), không có phép thử mới; thứ tự việc còn lại đổi: ba phần không cần đường ống mới làm trước (phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường duyệt khác "
       f"của dòng 2 và phần ghi tri thức giữa hai tenant), rồi một đường ống cần run thật cho nhóm còn lại của dòng 3 và các đường workforce của dòng 4, dòng 7 | IN_PROGRESS")
plan = c.rows[c._line("| Kế tiếp |")]
old_plan = plan[plan.index("M3: AD-05 tiếp tục ("):plan.index("1, 2, 4, 7, 9).") + len("1, 2, 4, 7, 9).")]
assert plan.count(old_plan) == 1, old_plan
c.swap("| Kế tiếp |", old_plan,
       f"M3: AD-05 tiếp tục (phần dở của dòng 8 làm trước, rồi nhánh «khối đúng được chấp nhận», rồi các đường còn lại của dòng 1, 2, 4, 7; rồi {n(N['unswept'])} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và "
       f"{n(N['open'])} trường mã chưa đối chiếu với phép thử bằng một đường ống cần run thật; rồi báo cáo đóng M3).")
c.pipe("| Kế tiếp |", f"Review 8 lần thứ {N['review_no']} ở lượt {AT}: làm trước ba phần không cần đường ống mới, mỗi phép thử một đột biến hẹp, ghi chép ngắn lại; lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: review quản trị tám lượt (lần thứ {N['review_no']}); không có phép thử mới. Nhóm worker pool của dòng 3 chưa làm: fixture `pool` của `tests/test_registry.py` dựng `Lab` của `tests/pool_lab.py`, "
     f"mà `Worker.complete` của Lab gọi mô hình (`call_model`); chưa kiểm trong lượt này xem {n(N['studio_routes'])} route sản xuất Studio có tới được bằng dữ liệu dựng sẵn không cần mô hình không. Thứ tự việc còn lại đổi: xem dòng «Việc kế».")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: không đổi số của dòng 3 ({n(ROW3['row3_routes'])} thao tác: {n(ROW3['tested_routes'])} có phép thử, 2 đóng bằng lý do, 1 không áp dụng, {n(N['unswept'])} chưa có phép thử; "
     f"{n(N['open'])} trường chưa đối chiếu); tiêu chí «mọi dòng thiếu có phép thử» chưa đạt.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: log của lượt dùng tiền tố `$W/logs/AD-05ae-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ `review8-6-facts.json` và bản sao của `r50_facts.py`, `r50_fix_kinds.py`, `r50.py`; "
     f"`row3-unchecked-fields-classification.json` sửa `kind` của {n(N['nonselect'])} trường (bản trước khi sửa: `row3-unchecked-fields-classification.before-r50.json`).")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-05 giữ IN_PROGRESS; lượt {N['next_run']} làm phần dở của dòng 8 (phản hồi {N['http'][2]} của route ngoài xác thực trước), không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}); "
     f"mỗi phép thử một đột biến hẹp rồi dừng; ghi chép ngắn; lab đang chạy, container mô hình không chạy.")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, phần dở của dòng 8 theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}). "
          f"Bắt đầu bằng: review lần thứ {N['review_no']} ở lưu trữ phần A và quyết định cùng ngày ở phần B, dòng «Việc kế», `tests/test_error_response_hygiene.py` (phép thử 422 hiện chỉ đo `register` và `login`), đoạn xử lý `RequestValidationError` ở cuối `app/main.py`. "
          f"Bước đầu: liệt kê bằng script mọi route nhận thân mà không qua xác thực và mọi router hoặc điểm gắn không xếp trong `app/main.py`; route nào trả lỗi có thân thì viết phép thử âm cho dòng 8, không có thì ghi lý do vào ma trận. Việc dang: {n(N['unswept'])} thao tác của dòng 3 "
          f"và {n(N['open'])} trường `distribution.*` chờ đường ống cần run thật (chưa biết có cần ngân sách mô hình không); cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/test_run_close.py` với tệp đặc tả JSON (mẫu `$W/tmp/r49.json`), chạy `--dry` trước; sáu bộ đếm của mục 0 lấy bằng "
          f"script từ dòng của lượt trước rồi cộng một; nhãn giờ lấy từ giờ ghi thật; tham số đường dẫn viết dạng `<role>`; đột biến: `$W/tmp/code_mutate.py` chỉ chạy SQLite, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`; một lần đỏ chỉ là bằng chứng khi vết đỏ đúng dòng phép so của phép thử; "
          f"còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp, không viết thăm dò mới; chạy trước bộ mặc định. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: "
          f"không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; "
          f"nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- the archive: journal row and decision ------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | Review quản trị tám lượt (lần thứ {N['review_no']}) ở đầu lượt: tám lượt {N['first_run']} đến {N['last_run']} dùng {d(N['real_total'])} phút theo giờ khóa thật, {n(N['commits'])} commit, "
          f"{n(N['test_total'])} phép thử âm mới trong {n(N['test_files'])} tệp, không lỗi nào lộ ra, không gọi mô hình; {n(N['tested'])} trường mã của dòng 3 được đối chiếu thêm, {n(N['reason'])} trường có lý do, {n(N['open'])} trường còn mở. Kết luận: ghi chép vẫn nặng, "
          f"đột biến rẻ về thời gian chạy nhưng sinh nhiều lần lặp; đổi thứ tự trong AD-05 (ba phần nhẹ trước, rồi một đường ống cho phần còn lại của dòng 3 và các đường workforce của dòng 4, dòng 7), mỗi phép thử một đột biến hẹp, ghi chép ngắn lại. "
          f"Sửa `kind` của {n(N['nonselect'])} trường trong bảng xếp loại. Không có phép thử mới. Quyết định ở phần B. | Không có commit mã; `{H['head']}` là HEAD đầu lượt | Không chạy bộ mặc định trong lượt này vì không đổi tệp dưới `tests/` hay `app/`; "
          f"sàn giữ số của lượt 19:05 ngày 12/12/2026 trên cây `c6b89d3`; `$W/logs/AD-05ae-*` (không kể tệp chứa token), `$W/evidence/AD-05/review8-6-facts.json` | Lượt {N['next_run']}: phần dở của dòng 8 (phản hồi {N['http'][2]} của route ngoài xác thực), không mở đầu bằng review |")
c.decision(f"| {TODAY} | Trong AD-05 làm trước ba phần không cần đường ống mới (phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant), rồi dựng một lần đường ống cần run thật cho phần còn lại của dòng 3 "
           f"và các đường workforce của dòng 4, dòng 7; mỗi phép thử âm một đột biến hẹp bằng tệp, còn xanh thì dừng; trường 11 và 14 của phiếu ghi ngắn | Review lần thứ {N['review_no']}: {d(N['real_total'])} phút cho {n(N['test_total'])} phép thử âm không lộ lỗi; "
           f"{n(N['runs_with_result'])} lần chạy đột biến chỉ tốn {n(N['mutation_seconds'])} giây nên thời gian ở đọc mã, dựng fixture và ghi chép; năm trường của phiếu thêm {n(N['fields_added'])} ký tự trong tám lượt; phần đuôi của dòng 3 là cùng một dạng đã có "
           f"{n(N['selectors'])} trường đối chiếu, trong khi ba phần kia che ba dạng tấn công khác nhau | Giữ thứ tự cũ (nhóm cần run thật của dòng 3 trước): phần nhẹ chờ thêm ít nhất hai lượt; bỏ hẳn đột biến: mất cách biết phép thử có đỏ khi lớp bảo vệ bị bỏ | "
           f"Năm route sản xuất Studio và ba trường `distribution.*` chưa có phép thử âm thêm vài lượt; một phép thử còn xanh dưới một đột biến hẹp không cho biết lớp nào giữ; đường ống cần run thật có thể cần ngân sách mô hình (chưa kiểm) | Vòng tự động (AD-05); thứ tự milestone không đổi |")
c.lesson(f"Đo thời gian theo phần việc trước khi cắt: ở review lần thứ {N['review_no']}, {n(N['runs_with_result'])} lần chạy đột biến của tám lượt chỉ tốn {n(N['mutation_seconds'])} giây trong {d(N['real_total'])} phút; phần thời gian là đọc mã, dựng fixture và ghi chép. "
         f"Nên cắt ghi chép và các phép thăm dò viết riêng, không cắt chạy đột biến.")

model_before = (W / "logs" / "AD-05ae-model-before.txt").read_text(encoding="utf-8")
assert "before: 0" in model_before
print(c.write())
