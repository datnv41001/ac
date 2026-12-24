"""Run 58: the seventh eight-run review at the head of an AD-05 run. No new test. Every number in a text comes from
review8-7-facts.json (built by r58_facts.py), from the sixth review's facts file or from the ledger row it replaces.
Usage: r58.py <repo> <W> [--dry]"""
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
c = Closing(repo, W, DRY, "r58")
T = c.clock()
AT, TODAY = T["at"], "12/12/2026"
F = json.loads((W / "tmp" / "r58-facts.json").read_text(encoding="utf-8"))
PREV = json.loads((W / "evidence" / "AD-05" / "review8-6-facts.json").read_text(encoding="utf-8"))
G, S, C, K = F["growth"], F["suite_numbers"], F["counters"], F["by_class"]
CLOCK = {row["run"]: row for row in F["clock"]}
assert [row["run"] for row in F["runs"]] == list(range(50, 58)) and (F["checks"], F["checks_red"], F["checks_green"]) == (10, 7, 3), (F["checks"], F["checks_red"], F["checks_green"])
FIELDS = ("6", "10", "11", "14", "15")
fields_then, fields_now = sum(G[key][0] for key in FIELDS), sum(G[key][1] for key in FIELDS)
N = c.fact(
    review_no=7, next_review_no=8, run=58, next_run=59, review_next_run=66, cap_runs=3, limit=1500,
    first_run=F["runs"][0]["run"], last_run=F["runs"][-1]["run"], first=CLOCK[50]["began"][:5], last=CLOCK[57]["released"][:5],
    over_minutes=30, real_total=F["real_total"], real_mean=F["real_mean"], real_longest=F["real_longest"], over30=F["real_over30"], previous_total=PREV["real_total"],
    suite_runs=F["suite_runs"], suite_total=F["suite_total"], suite_minutes=round(F["suite_total"] / 60), share=round(F["suite_total"] / 60 / F["real_total"] * 100),
    suite_min=F["suite_min"], suite_max=F["suite_max"],
    logs=F["mutation_logs"], checks=F["checks"], red=F["checks_red"], green=F["checks_green"], not_evidence=F["not_evidence"], own_failures=K["own failure"], repeats=K["repeat"],
    fixture_errors=K["error"], controls=K["control"], mutation_seconds=F["mutation_seconds"],
    busy=F["busy_in_cycle"], model_zero=F["model_zero_runs"], commits=F["commits"], docs_only=F["kinds"]["documents only"], test_commits=F["kinds"]["tests and documents"],
    tests=F["test_total"], test_files=len(F["changed_tests"]), lines_added=F["by"]["tests"][0], matrix_rows=sum(F["matrix_rows"].values()),
    lessons_then=F["lessons_then"], lessons_now=F["lessons_now"], streak=F["ad05_streak"], scripts=F["tmp_scripts"], dry=F["dry_total"], dry_not_clean=F["dry_not_clean"],
    reruns=F["reruns"], reruns_last=F["closing"][-1]["reruns"], dry_first=F["closing"][0]["not_clean"], dry_second=F["closing"][1]["not_clean"], places=5,
    ledger_then=G["ledger"][0], ledger_now=G["ledger"][1], ledger_added=G["ledger"][1] - G["ledger"][0], ledger_pct=round((G["ledger"][1] - G["ledger"][0]) / G["ledger"][0] * 100),
    fields_then=fields_then, fields_now=fields_now, fields_added=fields_now - fields_then, fields_pct=round((fields_now - fields_then) / fields_then * 100),
    per_run=round((fields_now - fields_then) / len(F["runs"])),
    f6_added=G["6"][1] - G["6"][0], f10_added=G["10"][1] - G["10"][0], f11_added=G["11"][1] - G["11"][0], f14_added=G["14"][1] - G["14"][0], f15_added=G["15"][1] - G["15"][0],
    matrix_then=F["matrix_chars"][0], matrix_now=F["matrix_chars"][1], matrix_added=F["matrix_chars"][1] - F["matrix_chars"][0], matrix_pct=round((F["matrix_chars"][1] - F["matrix_chars"][0]) / F["matrix_chars"][0] * 100),
    collected_then=S["then"]["collected"], collected_now=S["now"]["collected"], passed_then=S["then"]["passed"], passed_now=S["now"]["passed"],
    since32_next=C["now"][5] + 1, nolock_now=C["now"][3], row3=[33, 39, 5], g=[7, 8, 9], http=404, stage3=[6, 9],
)
assert (N["streak"], N["commits"], N["logs"], N["tests"], N["dry"], N["reruns"]) == (37, 14, 24, 10, 49, 24), (N["streak"], N["commits"], N["logs"], N["tests"], N["dry"], N["reruns"])
assert N["not_evidence"] == N["own_failures"] + N["repeats"] + N["fixture_errors"] == 7 and N["logs"] == N["red"] + N["green"] + 1 + N["controls"] + N["not_evidence"] + 2, N
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05am-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05am-automation-check.log")
c.tally_folded()
H = c.head()
floor = [row for row in c.rows if row.startswith("| Sàn test |")]
assert len(floor) == 1 and "(484,78 s)" in floor[0] and "1091 phép thử thu thập, 692 đạt, 399 bỏ qua" in floor[0], floor[0][:80]
FL = c.fact(floor_text="484,78", floor=[1091, 692, 399, 43], floor_code="749295a", floor_at="22:53")
assert f"({FL['floor_text']} s)" in floor[0], floor[0][:200]
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested", "routes", "reason"), map(int, re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
assert (R3["tested"], R3["routes"], R3["reason"]) == tuple(N["row3"]), R3
N.update(c.fact(prefix="AD-05am", code=H["head"], base="56bc3e8", review6_at="19:40", review5_at="15:27", review32_at="10:23", brief_fields=[6, 10, 11, 14, 15], tools=[4, 5]))
d = lambda value: f"{value:.1f}".replace(".", ",")
UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    """A run count in words, lower case (12 → «mười hai», 58 → «năm mươi tám»)."""
    if value < 10:
        return UNITS[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + UNITS[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else UNITS[value % 10])
    return UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(N["nolock_now"])) == ("năm mươi tám", "mười hai"), (words(N["run"]), words(N["nolock_now"]))
n = num


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


# --- the seventh eight-run review, written above the earlier reviews -----------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {N['review_no']}) · viết lúc {AT} ngày {TODAY} ở đầu lượt AD-05 · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    "",
    f"Phạm vi: tám lượt định kỳ có tiến triển từ lượt mở lúc {N['first']} ngày {TODAY} (lượt {N['first_run']}) đến lượt đóng lúc {N['last']} ngày {TODAY} (lượt {N['last_run']}), tất cả là AD-05. "
    f"Số lấy bằng script từ bảng lượt, từ giờ khóa thật của từng lượt (bản sao đã che token của tệp khóa và nhật ký nhả khóa), từ Git (`{N['base']}` đến `{N['code']}`), từ {n(N['logs'])} tệp nhật ký đột biến và thăm dò "
    f"(mỗi tệp xếp loại theo đoạn ma trận ghi của lượt đó, vì dòng tóm tắt pytest không phân biệt được lỗi của chính thăm dò với lỗi của phép thử) và từ {n(N['dry'])} lần chạy thử của script chốt; script ở `$W/tmp/r58_facts.py`, kết quả ở "
    f"`$W/evidence/AD-05/review8-7-facts.json`. Phần chiến lược đã ghi ở lần rà 32 (lưu trữ phần A), không lặp lại. Sổ của lượt này được một agent chỉ đọc đọc trọn; tôi đối chiếu bằng khác biệt với commit ghi sổ (0 dòng đổi) và đọc lại các dòng tôi sửa.",
    "",
    f"1. **Giá trị đã tạo.** (a) Đóng được trong tám lượt: phần dở của dòng 8 (lượt {N['first_run'] + 1}), nhánh «khối đúng được chấp nhận» của dòng 9 (lượt {N['first_run'] + 2}), bốn đường duyệt khác của dòng 2 và ghi tri thức giữa hai tenant của dòng 1 "
    f"(lượt {N['first_run'] + 3}), sáu thao tác cuối của dòng 3 (lượt {N['first_run'] + 4}), ba trường `distribution.*` (lượt {N['first_run'] + 5}) và trường `visit_id` (lượt {N['first_run'] + 6}): dòng 3 hết phần thiếu ({N['row3'][0]} trên {N['row3'][1]} thao tác có phép thử, "
    f"{N['row3'][2]} đóng bằng lý do, một không áp dụng); bốn đường duyệt còn lại của dòng 2 (lượt {N['last_run']}). (b) {n(N['tests'])} phép thử âm mới trong {n(N['test_files'])} tệp (thêm {n(N['lines_added'])} dòng phép thử); bộ mặc định từ {N['collected_then']} lên "
    f"{N['collected_now']} phép thử thu thập ({N['passed_then']} lên {N['passed_now']} đạt). (c) Không lỗi sản phẩm nào lộ ra: {n(N['commits'])} commit của tám lượt ({n(N['docs_only'])} chỉ tài liệu, {n(N['test_commits'])} có phép thử), không commit nào chạm tệp dưới "
    f"`app/`, `migrations/` hay `catalog/`. (d) AD-05 là hạng mục của {n(N['streak'])} dòng lượt liên tiếp và chưa đóng; tiêu chí (2) của M3 còn: các đường workforce của dòng 4 và dòng 7, chiều ngược của duyệt đơn giá.",
    "",
    f"2. **Thời gian.** Tám lượt giữ khóa {d(N['real_total'])} phút theo giờ khóa thật (trung bình {d(N['real_mean'])}; dài nhất {d(N['real_longest'])}; {n(N['over30'])} lượt trên {n(N['over_minutes'])} phút); tám lượt trước dùng {d(N['previous_total'])} phút. "
    f"Bộ mặc định chạy {n(N['suite_runs'])} lần, tổng {n(N['suite_total'])} giây ({n(N['suite_minutes'])} phút): {n(N['share'])}% thời gian giữ khóa; nhanh nhất {n(N['suite_min'])} giây, chậm nhất {n(N['suite_max'])}. "
    f"{n(N['logs'])} tệp log đột biến và thăm dò chỉ dùng {n(N['mutation_seconds'])} giây. {n(N['busy'])} lượt định kỳ tới trong lúc giữ khóa. Cả tám lượt không gọi mô hình.",
    "",
    f"3. **Vấn đề lặp lại.** (a) Bản nháp khâu chốt: {n(N['dry'])} lần chạy thử trong tám lượt, {n(N['dry_not_clean'])} lần chưa sạch (riêng lượt {N['first_run']} và {N['first_run'] + 1}: {n(N['dry_first'])} và {n(N['dry_second'])} lần). "
    f"(b) Lặp lại khi chạy phép thử và thăm dò: {n(N['reruns'])} tệp log tên `try` hoặc `probe` (lượt {N['last_run']}: {n(N['reruns_last'])}); trong {n(N['logs'])} tệp đột biến và thăm dò có {n(N['not_evidence'])} tệp không là bằng chứng ({n(N['own_failures'])} lỗi của chính thăm dò, "
    f"{n(N['repeats'])} lặp lại, {n(N['fixture_errors'])} lỗi dựng fixture), {n(N['controls'])} tệp là chạy đối chứng trước và sau khi hoàn nguyên. (c) Đột biến còn xanh: {n(N['green'])} trên {n(N['checks'])} lần kiểm (cổng tenant của route duyệt yêu cầu hành động ở lượt {N['first_run'] + 3}; "
    f"vai ghi của duyệt đơn giá và vai của route duyệt nhóm Studio ở lượt {N['last_run']}), cả ba vì lớp khác giữ; ở lượt {N['last_run']} lời giải thích bằng cách đọc mã của tôi chỉ sai lớp, phải ghi khung chương trình mới đúng. (d) Ghi chép vẫn dài (mục 4); số và mỏ neo gõ tay vẫn bị assert của script chốt bắt trước khi ghi. "
    f"(e) Mỗi lượt vẫn sinh script riêng: {n(N['scripts'])} tệp `r50` đến `r57` trong `$W/tmp` cho tám lượt.",
    "",
    f"4. **Quá phức tạp.** Có, ở ghi chép, và nặng hơn lần trước: sổ dài từ {n(N['ledger_then'])} lên {n(N['ledger_now'])} ký tự (thêm {n(N['ledger_added'])}, {n(N['ledger_pct'])}%); năm trường 6, 10, 11, 14 và 15 của phiếu AD-05 từ {n(N['fields_then'])} lên "
    f"{n(N['fields_now'])} ký tự (thêm {n(N['fields_added'])}, {n(N['fields_pct'])}%; trung bình {n(N['per_run'])} mỗi lượt), trong đó trường 6 thêm {n(N['f6_added'])}, trường 11 thêm {n(N['f11_added'])}, trường 10 thêm {n(N['f10_added'])}, trường 14 thêm {n(N['f14_added'])}, "
    f"trường 15 thêm {n(N['f15_added'])}; ma trận thêm {n(N['matrix_added'])} ký tự ({n(N['matrix_pct'])}%). Lý do: từ lượt {N['first_run'] + 5} mỗi lượt chép cùng một câu mô tả việc đã làm vào {n(N['places'])} chỗ (hai dòng mục 0, dòng hạng mục của mục 7, trường 6, dòng bảng lượt). "
    f"Thước «trường 14 chỉ ghi tiền tố log» giữ được; thước «ghi chép ngắn lại» không đạt.",
    "",
    f"5. **Đào sâu một trường hợp.** Có: {n(N['streak'])} dòng lượt liên tiếp chỉ làm AD-05; {n(N['tests'])} phép thử âm mới trong tám lượt này không lộ lỗi nào. Phần còn lại của M3 theo tiêu chí (2): các đường workforce của dòng 4 và dòng 7 (fixture `pool` không cần mô hình) "
    f"và chiều ngược của duyệt đơn giá; tiêu chí cho phép ghi lý do cho phần không làm được. Ước lượng của tôi, không phải số đo: hai đến ba lượt kể cả báo cáo đóng M3.",
    "",
    f"6. **Chức năng quan trọng đang bị bỏ.** Như sáu lần trước: vòng khách duyệt hoặc từ chối bản bàn giao (AD-42); khối truy nguồn và trạng thái run sau khi chia sẻ (AD-39); bốn module của giai đoạn 3 (AD-06 đến AD-09); nghiên cứu nhu cầu người dùng (AD-20, chờ đề xuất G-8). "
    f"Hai lỗi thật đang mở có thứ tự ưu tiên thấp hơn M3: AD-54 và AD-53. Ba đề xuất G-{N['g'][0]}, G-{N['g'][1]} và G-{N['g'][2]} chờ chủ dự án.",
    "",
    f"7. **Test chỉ chứng minh fixture.** {n(N['tests'])} phép thử âm mới đều chứng minh bằng mã trạng thái kèm một đối chứng dương. {n(N['checks'])} lần kiểm đột biến: {n(N['red'])} lần đỏ khi bỏ đúng một lớp; {n(N['green'])} lần còn xanh vì lớp khác giữ (ghi «lớp khác giữ» ở lượt {N['first_run'] + 3}; "
    f"truy vết bằng khung chương trình ở lượt {N['last_run']}). Ba phép thử của lượt {N['first_run'] + 1} chung một đột biến; hai phép thử của lượt {N['last_run']} có đột biến ở hai trong bốn đường. Chưa phép thử nào cho thấy người dùng thật dùng được đường dương; ba phép thử của lượt "
    f"{N['first_run'] + 5}, {N['first_run'] + 6} và {N['last_run']} chạy trong một hành trình dựng sẵn trên lab với mô hình giả.",
    "",
    f"8. **Đơn giản hóa.** (a) Ghi chép: mỗi lượt mô tả việc đã làm một lần, ở dòng bảng lượt của lưu trữ; các dòng mục 0, dòng hạng mục của mục 7 và trường 6, 10, 15 của phiếu chỉ nhận một câu ngắn trỏ tới. Thước đo: năm trường 6, 10, 11, 14 và 15 cùng tăng không quá {n(N['limit'])} ký tự một lượt, "
    f"đọc lại ở review lần thứ {N['next_review_no']}. (b) Thăm dò: viết một lần một công cụ thăm dò trong bộ nhớ nhận tệp đặc tả (hàm của route hoặc phương thức, chữ cũ, chữ mới, nhánh chạy), có sẵn ghi khung chương trình; từ lần cần đột biến kế tiếp không viết thăm dò mới. "
    f"(c) Chấm dứt AD-05 trong tối đa {n(N['cap_runs'])} lượt: dòng 4 và dòng 7 bằng `pool` (nếu một đường cần mô hình thì ghi ngân sách ở trường 9 trước, hoặc ghi lý do); chiều ngược của duyệt đơn giá nếu dựng được trong cùng lượt, không thì ghi lý do; rồi báo cáo đóng M3. Không mở nhóm quét mới. "
    f"(d) Bài học: từ {n(N['lessons_then'])} lên {n(N['lessons_now'])} trong tám lượt.",
    "",
    f"9. **Chuyển trọng tâm.** Không đổi thứ tự milestone: M3 là việc bắt buộc theo lộ trình đã duyệt và chưa đạt tiêu chí (2). Đổi cách kết thúc AD-05: phần còn lại bị chặn bởi số lượt, không bởi danh sách; phần nào chưa có phép thử sau {n(N['cap_runs'])} lượt thì báo cáo đóng M3 nêu lý do. "
    "Hạng mục kế sau báo cáo đó theo thứ tự mục 7, không quyết ở đây.",
    "",
    f"10. **Đổi cách làm từ lượt {N['next_run']}.** (1) Thứ tự như mục 8, đoạn c. (2) Ghi chép một lần mỗi lượt, thước như mục 8, đoạn a. (3) Một công cụ thăm dò dùng chung, như mục 8, đoạn b. (4) Bộ đếm «từ review 8» đặt lại bằng review này; lần thứ {N['next_review_no']} mở ở lượt {N['review_next_run']}. "
    f"{n(N['commits'])} commit của tám lượt: {n(N['docs_only'])} chỉ tài liệu, {n(N['test_commits'])} có phép thử, không commit nào chạm tệp dưới `app/` hay `migrations/`. Lượt này không có phép thử mới và không chạy bộ mặc định vì không đổi tệp dưới `tests/` hay `app/`.",
    "",
]
c.review(REVIEW)

# --- the ledger: one short description per row --------------------------------------------------------------------------------------------
milestone = c.rows[c._line("| Milestone |")]
old_review = re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ \d viết ở lượt \d\d:\d\d ngày 12/12/2026, lần thứ 5 ở lượt 15:27 \(lưu trữ phần A\)\.", milestone)
assert old_review, milestone[:300]
c.swap("| Milestone |", old_review.group(0), f"Review quản trị sau tám lượt có tiến triển: lần thứ {N['review_no']} viết ở lượt {AT} ngày {TODAY}, lần thứ 6 ở lượt {N['review6_at']} (lưu trữ phần A).")
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: review quản trị tám lượt (lần thứ {N['review_no']}) ở đầu lượt, không có phép thử mới. Tám lượt {N['first_run']} đến {N['last_run']}: {d(N['real_total'])} phút theo giờ khóa thật, "
          f"{n(N['tests'])} phép thử âm mới trong {n(N['test_files'])} tệp, không lỗi nào lộ ra, không gọi mô hình. Kết luận: ghi chép vẫn nặng (năm trường của phiếu thêm {n(N['fields_added'])} ký tự); AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3, phần không có phép thử thì ghi lý do. "
          "Không sửa mã sản phẩm. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 58: ", "viết báo cáo đóng milestone ở lưu trữ phần A theo 8 câu."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("mở đầu bằng review quản trị lần thứ 7") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", head,
       f"`AD-05`, từ lượt {N['next_run']}: theo review lần thứ {N['review_no']}, AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3. Lượt {N['next_run']}: các đường workforce còn lại của dòng 4 và dòng 7 (thử `pool` trước, fixture này không cần mô hình; nếu một đường cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi, hoặc ghi lý do vì sao không áp dụng); "
       f"chiều ngược của duyệt đơn giá nếu dựng được khách thứ hai trong cùng tenant trong cùng lượt, không thì ghi lý do. Đột biến trong bộ nhớ bằng một công cụ nhận tệp đặc tả, có ghi khung chương trình; còn xanh thì ghi «lớp khác giữ». Sau đó: đóng M3: đối chiếu năm tiêu chí ở mục 9, đọc lại đoạn «Khi đóng một milestone» "
       f"(đối chiếu điều lệ, 18 nhóm nghiệp vụ, 10 hành trình, tiêu chí năng lực AI; ghi việc còn thiếu thành hạng mục mới ở mục 7), viết báo cáo đóng milestone ở lưu trữ phần A theo 8 câu, nêu lý do cho phần không có phép thử. "
       f"Ghi chép: mỗi lượt mô tả việc đã làm một lần ở bảng lượt của lưu trữ; trường 6, 10, 15 mỗi lượt một câu trỏ tới; năm trường 6, 10, 11, 14, 15 cùng tăng không quá {n(N['limit'])} ký tự một lượt.")
c.swap("| Việc kế |", f"(mẫu mới nhất `$W/tmp/r57.py` cho lượt có phép thử,", f"(mẫu mới nhất `$W/tmp/r57.py` cho lượt có phép thử, `$W/tmp/r{N['run']}.py` cho lượt review,")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). Review quản trị tám lượt (lần thứ {N['review_no']}) ở đầu lượt: tám lượt {N['first_run']} đến {N['last_run']} dùng {d(N['real_total'])} phút theo giờ khóa thật; "
          f"{n(N['tests'])} phép thử âm mới trong {n(N['test_files'])} tệp; không lỗi nào lộ ra; không commit nào chạm mã sản phẩm. Kết luận và cách làm mới ở lưu trữ phần A (review lần thứ {N['review_no']}) và phần B. Không có phép thử mới, không chạy bộ mặc định vì không đổi tệp dưới `tests/` hay `app/`. "
          f"Bộ mặc định giữ số của lượt {FL['floor_at']} ngày 12/12/2026: {FL['floor'][0]} thu thập, {FL['floor'][1]} đạt, {FL['floor'][2]} bỏ qua, 0 lỗi, {FL['floor'][3]} subtest đạt ({FL['floor_text']} s) trên cây `{FL['floor_code']}` |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['app']['checked']}). Ứng dụng báo `enabled` {APP['app']['enabled']}, trạng thái `{APP['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(N['nolock_now'])} lượt không có khóa; review 8 gần nhất ở đầu lượt {AT} ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review_next_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(N["run"], N["run"], 0, N["nolock_now"], 0, N["since32_next"], f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt {AT} ngày 12/12/2026")
c.items(55, 13)
c.tail("| AD-05 |", "| IN_PROGRESS", f"; lượt {AT} ngày 12/12/2026: review quản trị tám lượt (lần thứ {N['review_no']}), không có phép thử mới; AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3 | IN_PROGRESS")
# The tail helper keeps the space that stood before the status cell, so each appended note opens with " ;"; the same slip is in the notes of runs 56 and 57.
sheet = c._line("| AD-05 |")
spaces = c.fact(spaces_before_semicolon=c.rows[sheet].count(" ; lượt"))
assert spaces["spaces_before_semicolon"] >= 2, c.rows[sheet].count(" ; lượt")
c.rows[sheet] = c.rows[sheet].replace(" ; lượt", "; lượt")
nxt = c.rows[c._line("| Kế tiếp |")]
OLD_OPEN = re.search(r"\(dòng 3 hết phần thiếu ở lượt 56, bốn đường duyệt còn lại của dòng 2 có phép thử ở lượt 57, còn chiều ngược của duyệt đơn giá chưa đo và các đường workforce còn lại của dòng 4 và dòng 7; rồi báo cáo đóng M3\)", nxt)
OLD_SENTENCE = re.search(r"Review 8 lần thứ 6 ở lượt 19:40: [^;]*; lần thứ 7 mở ở lượt 58\.", nxt)
assert OLD_OPEN and OLD_SENTENCE and nxt.count(OLD_OPEN.group(0)) == 1 and nxt.count(OLD_SENTENCE.group(0)) == 1, (bool(OLD_OPEN), bool(OLD_SENTENCE))
c.swap("| Kế tiếp |", OLD_OPEN.group(0), f"(dòng 3 hết phần thiếu từ lượt 56, bốn đường duyệt còn lại của dòng 2 có phép thử từ lượt 57; còn các đường workforce của dòng 4 và dòng 7 và chiều ngược của duyệt đơn giá, chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3 theo review lần thứ {N['review_no']})")
c.swap("| Kế tiếp |", OLD_SENTENCE.group(0), f"Review 8 lần thứ {N['review_no']} ở lượt {AT}: AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3, ghi chép một lần mỗi lượt, một công cụ thăm dò dùng chung; lần thứ {N['next_review_no']} mở ở lượt {N['review_next_run']}.")


def brief(field, text):
    """Append one sentence to a field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: review quản trị tám lượt (lần thứ {N['review_no']}), không có phép thử mới; chi tiết ở lưu trữ phần A. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: các đường workforce của dòng 4 và dòng 7, chiều ngược của duyệt đơn giá.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: không đổi số; AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3, phần không có phép thử thì ghi lý do.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{N['prefix']}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ `review8-{N['review_no']}-facts.json` và bản sao của `r{N['run']}_facts.py`, `r{N['run']}.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['next_run']} làm các đường workforce của dòng 4 và dòng 7 bằng `pool`, không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review_next_run']}).")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, các đường workforce còn lại của dòng 4 và dòng 7 bằng fixture `pool` (`call_model` giả của `tests/test_workforce.py`, không cần mô hình, không cần ngân sách), rồi chiều ngược của duyệt đơn giá nếu dựng được trong cùng lượt, rồi đóng M3; "
          f"khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review_next_run']}). Bắt đầu bằng: review lần thứ {N['review_no']} ở lưu trữ phần A và quyết định cùng ngày ở phần B, dòng «Việc kế», các phép thử có sẵn dùng `pool` trong `tests/test_storyboard_distribution.py`. "
          f"AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3: phần nào không có phép thử thì báo cáo nêu lý do. Ghi chép: mô tả việc đã làm một lần, ở dòng bảng lượt của lưu trữ; mọi dòng khác một câu trỏ tới; năm trường 6, 10, 11, 14, 15 của phiếu cùng tăng không quá {n(N['limit'])} ký tự một lượt. "
          f"Việc dang: các đường workforce của dòng 4, dòng 7 và chiều ngược của duyệt đơn giá; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r{N['run']}.py` cho lượt review, `$W/tmp/r57.py` cho lượt có phép thử (dùng thẳng lớp `Closing` của `run_close.py`, số lấy từ log), `$W/tmp/r54.py` cho lượt chỉ ghi chép; "
          f"ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r57_matrix.py`); chạy `--dry` và đọc bản xem trước (`$W/tmp/r57_spots.py`) rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một (sau lượt review bộ đếm «từ review 8» bằng 0 nên lượt kế ghi 1); nhãn giờ lấy từ giờ ghi thật. "
          f"Đột biến cho hành trình dùng `pool` thì trong bộ nhớ: đến lần cần kế tiếp viết một công cụ dùng chung nhận tệp đặc tả, có ghi khung chương trình (một route trong nhóm router có hai `dependant`, đổi cả hai rồi khẳng định đã đổi); còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp. "
          f"Trước khi viết phép thử cho một route, đọc một phép thử có sẵn gọi route đó với thân hợp lệ. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. "
          f"Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. "
          f"Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới. Đóng M3 thì đọc lại đoạn «Khi đóng một milestone» ở mục 9 và viết báo cáo 8 câu ở lưu trữ phần A.")

# --- the archive: journal row, decision, lesson ------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | Review quản trị tám lượt (lần thứ {N['review_no']}) ở đầu lượt: tám lượt {N['first_run']} đến {N['last_run']} dùng {d(N['real_total'])} phút theo giờ khóa thật, {n(N['commits'])} commit, {n(N['tests'])} phép thử âm mới trong {n(N['test_files'])} tệp, không lỗi nào lộ ra, không gọi mô hình; "
          f"{n(N['checks'])} lần kiểm đột biến: {n(N['red'])} đỏ, {n(N['green'])} còn xanh vì lớp khác giữ. Kết luận: ghi chép vẫn nặng (năm trường của phiếu thêm {n(N['fields_added'])} ký tự); AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3; ghi chép một lần mỗi lượt; một công cụ thăm dò dùng chung. Không có phép thử mới. Quyết định ở phần B. "
          f"| Không có commit mã; `{H['head']}` là HEAD đầu lượt | Không chạy bộ mặc định trong lượt này vì không đổi tệp dưới `tests/` hay `app/`; sàn giữ số của lượt {FL['floor_at']} ngày 12/12/2026 trên cây `{FL['floor_code']}`; `$W/logs/{N['prefix']}-*` (không kể tệp chứa token), `$W/evidence/AD-05/review8-{N['review_no']}-facts.json` "
          f"| Lượt {N['next_run']}: các đường workforce của dòng 4 và dòng 7 bằng `pool`, không mở đầu bằng review |")
c.decision(f"| {TODAY} | AD-05 chấm dứt trong tối đa {n(N['cap_runs'])} lượt kể cả báo cáo đóng M3 (dòng 4 và dòng 7 bằng `pool`, chiều ngược của duyệt đơn giá nếu dựng được, phần còn lại ghi lý do); mỗi lượt mô tả việc đã làm một lần, năm trường của phiếu tăng không quá {n(N['limit'])} ký tự một lượt; một công cụ thăm dò trong bộ nhớ dùng chung "
           f"| Review lần thứ {N['review_no']}: {n(N['streak'])} dòng lượt liên tiếp cho AD-05, {n(N['tests'])} phép thử âm mới không lộ lỗi; năm trường của phiếu thêm {n(N['fields_added'])} ký tự trong tám lượt vì cùng một câu được chép vào {n(N['places'])} chỗ; {n(N['logs'])} tệp đột biến và thăm dò có {n(N['not_evidence'])} tệp không là bằng chứng "
           f"| Tiếp tục quét đến khi mọi đường có phép thử, không chặn bằng số lượt: phần còn lại nhỏ nhưng mỗi lượt hiện sinh thêm ghi chép và script riêng; giữ cách ghi hiện tại: sổ dài thêm khoảng {n(N['ledger_added'])} ký tự cho mỗi tám lượt "
           f"| Phần đường workforce của dòng 4, dòng 7 có thể chỉ có lý do chứ không có phép thử nếu không dựng được trong {n(N['cap_runs'])} lượt; công cụ thăm dò dùng chung phải được kiểm ở lần dùng đầu "
           f"| Vòng tự động (AD-05); thứ tự milestone không đổi |")
c.lesson(f"Mỗi lượt mô tả việc đã làm đúng một lần, ở dòng bảng lượt của lưu trữ; mọi dòng khác chỉ nhận một câu trỏ tới. Ở review lần thứ {N['review_no']}, cùng một câu được chép vào {n(N['places'])} chỗ làm năm trường của phiếu thêm {n(N['fields_added'])} ký tự trong tám lượt, trong khi review lần thứ 6 đã định ghi ngắn lại.")
print(c.write())
