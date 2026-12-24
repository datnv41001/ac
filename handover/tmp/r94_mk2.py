"""Run 94: stage 2 of deriving r94.py — replace everything from the sheet update to the end by the text of run 94."""
import sys
from pathlib import Path

W = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp")
p = W / "r94.py"
s = p.read_text(encoding="utf-8")
marker = "# --- AD-60 sheet update (strictly inside the review caps: <=700 added to field 10, <=500 to field 11) ---------------------------------"
head, sep, _ = s.partition(marker)
assert sep, "marker missing"
TAIL = r'''# --- code counts of the committed files (never typed from memory) ----------------------------------------------------------------
_sql = (repo / "migrations/influence/003_drafts.sql").read_text(encoding="utf-8")
_app = (repo / "app/influence_execution.py").read_text(encoding="utf-8")
_mod = (repo / "app/influence_execution_models.py").read_text(encoding="utf-8")
_tst = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
_draft_app = _app[_app.index("DRAFT_POLICY = "):]
_draft_mod = _mod[_mod.index("DRAFT_GUARDS = ("):]
INV = c.fact(code_counts={
    "tables": len(re.findall(r"^CREATE TABLE ", _sql, re.M)),
    "policies": len(re.findall(r"^CREATE POLICY ", _sql, re.M)),
    "functions": len(re.findall(r"^CREATE FUNCTION ", _sql, re.M)),
    "triggers": len(re.findall(r"^CREATE TRIGGER ", _sql, re.M)),
    "guards": _draft_mod.count("CREATE TRIGGER IF NOT EXISTS "),
    "routes": len(re.findall(r"^@router\.", _draft_app, re.M)),
    "excepts": len(re.findall(r"^\s*except\b", _draft_app, re.M)),
    "test_funcs": len(re.findall(r"^def test_", _tst, re.M)),
})["code_counts"]
assert INV == {"tables": 3, "policies": 7, "functions": 4, "triggers": 5, "guards": 13, "routes": 6, "excepts": 6, "test_funcs": 10}, INV
NEW_FUNCS = c.fact(new_test_funcs=INV["test_funcs"] - 6)["new_test_funcs"]
COLLECT = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests/test_influence_execution.py"],
                         cwd=repo, capture_output=True, text=True, encoding="utf-8").stdout
EXEC_COLLECTED = c.fact(exec_collected=len([line for line in COLLECT.split("\n") if "::test_" in line]))["exec_collected"]
assert EXEC_COLLECTED == 19, EXEC_COLLECTED
WIDTHS = c.fact(widths=21)["widths"]

# --- AD-60 sheet update (strictly inside the review caps: <=700 added to field 10, <=500 to field 11) ---------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
OLD_FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
assert sorted(OLD_FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*OLD_FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Lượt {RUN} (`{CODE}`): cài `migrations/influence/003_drafts.sql` (`amc_acl.influence_versions=[1, 2, 3]`; {INV['tables']} bảng, {INV['policies']} chính sách dòng, {INV['functions']} hàm trigger, một chỉ mục duy nhất từng phần giữ một kết quả `within_scope` mỗi bản), thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite phản chiếu luật không cần vai) và `app/influence_execution.py` ({INV['routes']} route bản thảo; luật kiểm và digest do ứng dụng tính; không `FOR UPDATE` hàng cha).")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): phần hai đạt trọn trên SQLite và PostgreSQL lab (thư trích phát ngôn đã duyệt kèm một số liệu ngoài claim → kiểm trả `outside_scope` nêu đúng số liệu; trích sai một chữ → nêu đúng đoạn trích; đánh dấu «đã kiểm» bị từ chối; bản kế tiếp bỏ số liệu → `within_scope` của đúng digest → đánh dấu được nhận; digest của bản cũ trả 409; chéo tenant và chéo khách trả 404 gửi hai lần; SQL thô; audit nhân viên một; chèn đối thủ và {MUTS}/{MUTS} đột biến bị bắt; cổng mức 3). Chưa làm: giao diện phần một và hai, các phần ba đến năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_influence_execution.py` ({INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập) + `test_influence.py` đạt SQLite {SQ[1]}/{SQ[2]} bỏ qua và PostgreSQL lab {LAB[1]}/{LAB[1]}; {MUTS}/{MUTS} đột biến bị bắt (`r94_mutate.py`, {INV['excepts']} nhánh `except`); kiểm kê 1 đạt; {WIDTHS} cột varchar đạt (`r94_widths.py`); bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, +{GROWTH[0]}/+{GROWTH[1]}); ruff đạt; fingerprint `{FP12}`.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60c-red.log`, `AD-60c-sqlite-3.log`, `AD-60c-lab-final.log`, `AD-60c-mutate.log`, `AD-60c-widths.log`, `AD-60c-inventory.log`, `AD-60c-lab-versions.log`, `AD-60c-fingerprint-append.log`, `AD-60c-default.log`, `AD-60c-crosscheck.log`; công cụ `$W/tmp/r94_widths.py`, `r94_mutate.py`, `r94_crosscheck.py`, `r94.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần hai ở `{CODE}` (`influence_versions=[1, 2, 3]`); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` viết mã phần ba (hồ sơ quyền, hợp đồng, giá và thù lao: `influence_agreements`, `004_agreements.sql` mức 4, phép thử cháy trước, API, SQLite/lab, đột biến), rồi các phần bốn và năm, giao diện `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(OLD_FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= 700 and GROWN["11"] <= 500, GROWN
c.fact(grown=GROWN)

# --- archive: 1 journal row, 1 decision, 2 measurement rows -----------------------------------------------------------------------------
row = (
    f"| {DAY} | Cách phần hai của `AD-60` giữ ý nghĩa của phép kiểm: kết quả kiểm chỉ thêm và gắn với số bản cùng digest của bản thảo; `within_scope` nhiều nhất một lần mỗi bản (chỉ mục duy nhất từng phần); dấu «đã kiểm» nằm trên dòng bản thảo, chỉ nhận khi có `within_scope` của đúng digest, chỉ tiến tới bản sau và không bao giờ bị xóa; hiệu lực của dấu tính lúc đọc (có bản mới thì dấu hết đếm); luật kiểm là quy tắc xác định (mọi đoạn trích trong « » và mọi số liệu phải có nguyên văn trong bản đang được duyệt của mục brief), do nhân viên chạy, không gọi mô hình | Cùng cách nói với phần một và `AD-09` (gắn theo digest, tính lúc đọc); một kết quả thông qua mỗi bản giữ lịch sử sạch và không ghi trùng khi gửi lại; dấu nằm trên dòng bản thảo để cơ sở dữ liệu giữ điều kiện của nó bằng trigger | Bảng riêng cho dấu (thêm bảng thứ tư ngoài phạm vi phiếu); lưu trạng thái `within_scope` tính sẵn trên bản thảo (trái trường 12: không lưu kết quả tính sẵn); để khách chạy kiểm (khách không có thao tác ghi ở phần này) | Mọi số trong thư đều bị coi là số liệu, kể cả ngày giờ, số điện thoại hay địa chỉ: sau khi brief đã bàn giao thì không thêm mục được nữa, nên bản thư có ngày tự viết sẽ ở ngoài phạm vi trừ khi brief ghi sẵn ngày đó; xem lại khi làm phần bốn (hậu cần): tách «ngày và địa chỉ hậu cần» khỏi «số liệu», hoặc ghi sẵn ngày sự kiện trong brief | Vòng tự động |")
assert row.count(" | ") == 5 and "{" not in row, row[:60]
c.decision(row)
BUSY = f"Gộp {tally_delta} lượt BUSY (tổng {NEW_COUNTERS[3]}). " if tally_delta else ""
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Mã phần hai của AD-60 (bản thảo có bản đánh số và kiểm «giữ đúng phạm vi» bằng quy tắc trên brief đã bàn giao: `influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp). "
    f"Phép thử cháy trước `tests/test_influence_execution.py` ({RED[0]} lỗi, {RED[1]} đạt, {RED[2]} bỏ qua trên mã cũ). Triển khai `migrations/influence/003_drafts.sql` ({INV['tables']} bảng, {INV['policies']} chính sách dòng, {INV['functions']} hàm trigger với `IF wanted = 'nobody' OR (...)`, một chỉ mục duy nhất từng phần, nâng `amc_acl.influence_versions` lên `[1, 2, 3]`), `migrations/apply.py`, `migrations/influence_contract.py`, thêm vào `app/influence_execution_models.py` ({INV['guards']} guard SQLite) và `app/influence_execution.py` ({INV['routes']} route, {INV['excepts']} nhánh `except`, không `FOR UPDATE` hàng cha), cổng mức 3 của hai tệp phép thử. "
    f"Bốn lần chạy lab sửa phép thử chứ không sửa sản phẩm: đối chứng ghi nhiều câu thô rời nhau trong khi mỗi câu thô bị hoàn nguyên, và đối chứng nêu bản đã có `within_scope`. Kiểm {WIDTHS} cột varchar (`r94_widths.py`: 0 hẹp), kiểm kê 1 đạt (0 route phải ghim), SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua, ghi fingerprint `{FP12}` ({len(KEYS)} khóa) trước `auto_lab.py migrate` (đạt ở lần đầu), PostgreSQL lab {LAB[1]} đạt, {MUTS}/{MUTS} đột biến bị bắt (`r94_mutate.py`), ruff đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SECS} s, xong lúc {D['ended']}), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt ({GAP} phút sau lượt trước). Sổ do một tác tử chỉ đọc đọc thay phiên chính, trọn {LINES_READ} dòng bọc ({NONEMPTY} dòng không trống). | `{CODE}` (mã phần hai, migration v3, phép thử, khóa runtime) và commit sổ của lượt này | `test_influence_execution.py` + `test_influence.py` SQLite {SQ[1]}/{SQ[2]} bỏ qua, lab {LAB[1]}/{LAB[1]}; {MUTS}/{MUTS} đột biến; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua); `$W/logs/AD-60c-*` | Lượt {N['next_run']}: mã phần ba (hồ sơ quyền, hợp đồng, giá và thù lao) rồi các phần bốn và năm, giao diện và đóng ở mức L3 trong lab |")
c.measure(
    f"| `tests/test_influence_execution.py` + `tests/test_influence.py` trên SQLite và PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm kê, bề rộng và đột biến | PostgreSQL lab: {LAB[1]} đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s, sau khi các đối chứng của phép thử được sửa); SQLite: {SQ[1]} đạt, {SQ[2]} bỏ qua ({SQ[4]} s). Lần cháy trước mã: {RED[0]} lỗi, {RED[1]} đạt, {RED[2]} bỏ qua ({RED[4]} s). Kiểm kê mã định danh: 1 đạt (không route mới có trường định danh trong thân); bề rộng 21 cột varchar: 0 cột quá hẹp (`r94_widths.py`). Đột biến `$W/tmp/r94_mutate.py`: {INV['excepts']} nhánh `except` ({MUTS}/{MUTS} bị bắt trên cả hai nhánh), cây hoàn nguyên sạch |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s; chạy với `-q`). Sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua: `tests/test_influence_execution.py` có {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua). Ruff đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa) ghi ở lượt {APPEND_AT} sau mã phần hai của AD-60, trước `{FP1}` của lượt 93 ở mức 208; ghi trước `migrate` của lab (`amc_acl.influence_versions=[1, 2, 3]`) |")
c.lesson(f"Phép thử SQL thô trên PostgreSQL lab: mỗi câu lệnh thô chạy trong một giao dịch riêng rồi bị hoàn nguyên, nên đối chứng gồm nhiều câu phụ thuộc nhau (thêm bản rồi dời con trỏ; có kết quả `within_scope` rồi đánh dấu) phải chạy trong một giao dịch, và đối chứng phải nêu hàng chưa mang điều mà phép từ chối giữ (một bản đã có `within_scope` không làm đối chứng cho phép thêm kết quả). Bốn lần chạy lab của lượt {RUN} trả giá cho điều này. Dùng `raw_sequence` cho các câu thuộc cùng một giao dịch, và đặt trạng thái cần có bằng API trước khi thử câu thô. Lượt {RUN}.")

# --- ledger: section 7, 11, counters, schedule, lab, previous run, item in progress, next work, floors, fingerprint, checkpoint --------------
c.swap(f"| {ITEM} |",
       "còn giao diện phần một, các phần hai đến năm, tài liệu và đóng L3 | IN_PROGRESS",
       f"lượt {RUN}: mã phần hai (bản thảo `influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`, kiểm «giữ đúng phạm vi» bằng quy tắc, dấu «đã kiểm», migration v3, {NEW_FUNCS} hàm phép thử, {MUTS}/{MUTS} đột biến, `{CODE}`); còn giao diện phần một và hai, các phần ba đến năm, tài liệu và đóng L3 | IN_PROGRESS")
c.swap("| MKT-14 ở sandbox (AD-09, lượt 12:04): ",
       "ghi trên brief đã bàn giao, ở `7f27941` từ lượt 13:42 ngày 14/12/2026; quyết định của khách gắn với digest của nội dung",
       f"ghi trên brief đã bàn giao, ở `7f27941` từ lượt 13:42 ngày 14/12/2026; mã phần hai, bản thảo với kiểm «giữ đúng phạm vi» bằng quy tắc và dấu «đã kiểm», ở `{CODE}` từ lượt {AT} ngày {DAY}; quyết định của khách gắn với digest của nội dung")
c.counters(*NEW_COUNTERS, review_note)
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED_AT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba|bốn|năm|sáu) liên tiếp báo hoạt động trở lại\.", lich)
COUNTS = re.search(r"[.;] ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển", lich)
ORDINAL = {"hai": "ba", "ba": "bốn", "bốn": "năm", "năm": "sáu", "sáu": "bảy"}
assert CHECKED and OPENED_AT and COUNTS and (OPENED_AT.group(2), OPENED_AT.group(5)) == (str(values[0]), str(values[0] - 1)), (CHECKED and CHECKED.groups(), OPENED_AT and OPENED_AT.groups())
assert (COUNTS.group(1).lower(), COUNTS.group(2)) == (words(values[0]), words(values[1])), (COUNTS.groups(), words(values[0]), words(values[1]))
for old, new in (
    (CHECKED.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
    (OPENED_AT.group(0), OPENED_AT.group(0).replace(f"ở đầu lượt {values[0]} (", f"ở đầu lượt {RUN} (").replace(
        f"lượt này mở lúc {OPENED_AT.group(3)}, {OPENED_AT.group(4)} phút sau khi lượt {OPENED_AT.group(5)} nhả khóa lúc {OPENED_AT.group(6)}",
        f"lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}").replace(f"lượt thứ {OPENED_AT.group(7)} liên tiếp", f"lượt thứ {ORDINAL[OPENED_AT.group(7)]} liên tiếp")),
    (f"{COUNTS.group(1)} lượt định kỳ có khóa tính đến lượt này; trong đó {COUNTS.group(2)} lượt có tiến triển",
     f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
):
    c.swap("| Lịch |", old, new)
LBOLD = "Đo ở lượt 13:42 ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 2, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60b-lab-versions.log`)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD,
       f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức 3, dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60c-lab-versions.log`)")
LTAIL = "Lượt 93 (AD-60): `auto_lab.py migrate` đạt ở cả hai lần;"
assert c.rows[c._line("| Lab |")].count(LTAIL) == 1
c.swap("| Lab |", LTAIL,
       f"Lượt {RUN} (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60c-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3]`); fingerprint được ghi trước migrate. Về lượt 93 (AD-60): `auto_lab.py migrate` đạt ở cả hai lần;")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần hai (`{CODE}`): bản thảo có bản đánh số và kiểm «giữ đúng phạm vi» bằng quy tắc trên brief đã bàn giao (`influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`, dấu «đã kiểm» chỉ nhận sau `within_scope` của đúng digest), `003_drafts.sql` mức 3, thêm vào `app/influence_execution.py` và `app/influence_execution_models.py`. "
    f"21 cột varchar khớp, kiểm kê 1 đạt, `test_influence_execution.py` + `test_influence.py`: SQLite {SQ[1]} đạt / {SQ[2]} bỏ qua, PostgreSQL lab {LAB[1]} đạt; {MUTS}/{MUTS} đột biến bị bắt (`r94_mutate.py`). Bộ mặc định trên cây sạch `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi ({SECS} s), sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi trước migrate. {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS; phiếu 15 trường ở mục 8 lập trước khi viết mã ở lượt 11:12 ngày 14/12/2026): năm phần theo các bước của WF-15 — nghiên cứu và danh sách chọn; bản thảo với kiểm «giữ đúng phạm vi»; hồ sơ quyền, hợp đồng, giá và thù lao; hậu cần sự kiện; đo lường. Lượt bàn giao của brief mở pha thực thi. "
    f"Mã phần một (nghiên cứu và danh sách chọn, migration v2) ở `7f27941` từ lượt 13:42 ngày 14/12/2026; mã phần hai (bản thảo, kiểm bằng quy tắc, dấu «đã kiểm», migration v3, {NEW_FUNCS} hàm phép thử, {MUTS}/{MUTS} đột biến) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần một và hai, các phần ba đến năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Quyết định thiết kế ở lưu trữ phần B. "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và viết mã phần ba (hồ sơ quyền, hợp đồng, giá và thù lao). `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
TAILOLD = re.search(r"Việc kế: viết mã phần hai của `AD-60` \(bản thảo và kiểm «giữ đúng phạm vi»: phép thử cháy trước, migration v3, API\), rồi các phần ba đến năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS\.md` và đóng ở mức L3 trong lab \(mã phần một ở `7f27941`\), rồi AD-59 theo review 8 lần thứ \d+;", vk)
assert TAILOLD, "tail missing"
c.swap(VK, TAILOLD.group(0),
       f"Việc kế: viết mã phần ba của `AD-60` (hồ sơ quyền, hợp đồng, giá và thù lao: phép thử cháy trước, migration v4, API), rồi các phần bốn và năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab (mã phần một ở `7f27941`, phần hai ở `{CODE}`), rồi AD-59 theo review 8 lần thứ {N['review_no']};")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (mã phần hai của AD-60: `tests/test_influence_execution.py` {INV['test_funcs']} hàm, {EXEC_COLLECTED} thu thập; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới ({NEW_FUNCS} hàm mới dùng fixture `api` cho {NEW_FUNCS} đạt và {NEW_FUNCS} bỏ qua); không phép thử nào khác đổi trạng thái. Lý do ghi ở trường 11 của phiếu AD-60 ở mục 8. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu [^)]*\)\.", kt)
assert KHEAD, kt[:260]
c.swap("| Kiểm thử |", KHEAD.group(0),
       f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUB} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E).")
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPEND_AT} ngày {DAY} sau khi thêm mã phần hai của AD-60 (`app/influence_execution.py`, `app/influence_execution_models.py`, `migrations/influence/003_drafts.sql`, `migrations/apply.py`, `migrations/influence_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", "208 fingerprint trong tệp khóa; trước đó fingerprint `965093d92aac`", "208 fingerprint trong tệp khóa lúc đó; trước đó fingerprint `965093d92aac`")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 93 \(\d\d:\d\d\): mã phần một của AD-60 \(danh sách nghiên cứu và danh sách chọn, quyết định của khách theo digest của nội dung, migration v2, 6 hàm phép thử, 5/5 đột biến, `[0-9a-f]{7}`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-240:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã phần hai của AD-60 (bản thảo có bản đánh số, kiểm «giữ đúng phạm vi» bằng quy tắc, dấu «đã kiểm», migration v3, {NEW_FUNCS} hàm phép thử, {MUTS}/{MUTS} đột biến, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = "".join((
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, mã phần hai ở `{CODE}`, `influence_versions=[1, 2, 3]`) và viết mã **phần ba: hồ sơ quyền, hợp đồng, giá và thù lao** (`influence_agreements`, chỉ thêm, theo ứng viên). Thứ tự: ",
    f"(1) TRƯỚC khi viết mã: mở ghi chú phản hồi về bảng mới (`feedback/amc-new-table-sqlite-vs-postgres.md`) và về đồng hồ/rollback (`feedback/amc-ordering-clock-and-rollback-expiry.md`); phép thử SQL thô cho mọi ràng buộc dùng `OR`; đối chứng dương nêu hàng chưa mang điều mà phép từ chối giữ, và các câu lệnh thô phụ thuộc nhau chạy trong MỘT giao dịch (`raw_sequence`), vì `raw_sqlstate` hoàn nguyên mỗi câu (bài học {LESSON_NO} của lượt {RUN}). ",
    "(2) viết phép thử cháy trước trong `tests/test_influence_execution.py` (dòng hồ sơ theo ứng viên: tham chiếu biểu mẫu đồng ý quyền hình ảnh và digest của nó, trạng thái hợp đồng `drafted` → `sent_outside` → `signed`, mức phí khai theo tiền tệ và đơn vị; mỗi dòng do người liên hệ của khách duyệt theo số bản và digest trước khi ghi `signed`; `signed` khi chưa có lần duyệt trả 409, không ghi gì; chéo tenant và chéo khách gửi hai lần có đối chứng; SQL thô; audit nhân viên một và khách không; chèn đối thủ và đột biến từng nhánh `except`; cổng mức 4); ",
    "(3) `migrations/influence/004_agreements.sql` (`amc_acl.influence_versions=[1, 2, 3, 4]`), `migrations/apply.py`, `migrations/influence_contract.py`, cổng của `tests/test_influence.py` và `tests/test_influence_execution.py`, `app/influence_execution_models.py` (GUARDS SQLite), `app/influence_execution.py`; ",
    f"(4) đo bề rộng `varchar` bằng script (`$W/tmp/r94_widths.py` là mẫu), chạy kiểm kê riêng, chạy SQLite, ghi fingerprint runtime TRƯỚC `auto_lab.py migrate`, chạy PostgreSQL lab, đột biến từng nhánh `except` trên lab, ruff, commit tệp hạng mục rồi chạy bộ mặc định trên cây sạch ở tiến trình nền nhưng chờ bằng vòng lặp foreground (không kết thúc phiên khi còn giữ khóa). ",
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. ",
    f"Sau phần ba: phần bốn hậu cần sự kiện, phần năm đo lường, rồi giao diện `#/influence` của cả năm phần (hành trình Chromium ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím), tài liệu `docs/INFLUENCE-OPERATIONS.md`, cập nhật dòng MKT-14 và đóng `AD-60` ở mức L3 trong lab; hành trình nghiệm thu đóng của từng phần ở quyết định thứ sáu của hạng mục (lưu trữ phần B). Câu hỏi mang theo từ phần hai: ngày giờ, địa chỉ và số điện thoại trong thư cũng bị coi là số liệu của phép kiểm (quyết định của lượt {RUN} ở lưu trữ phần B); xem lại khi làm phần bốn. ",
    f"Sau `AD-60`: AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. Lần review 8 kế (lần thứ {N['next_review_no']}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế ở đầu lượt {N['next_r32']}. ",
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). ",
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8 (trường 6, trường 8, trường 9), `app/influence.py`, `app/influence_execution.py`, `migrations/influence/003_drafts.sql` và `migrations/influence_contract.py`, `$W/tmp/r93.py` và `r94.py` (mẫu lượt viết mã của một hạng mục đã mở). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ",
))
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.", REST)
assert SCHEDOLD and [SCHEDOLD.group(n) for n in (1, 2, 3)] == [str(values[0] - 1), str(values[0]), str(RUN)], (SCHEDOLD and SCHEDOLD.groups())
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới."))
assert REST.count("của PR & Influence ở mức 2,") == 1
REST = REST.replace("của PR & Influence ở mức 2,", "của PR & Influence ở mức 3,")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
print(c.write())
if not DRY:
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    facts = {
        "run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL,
        "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
        "review": N, "default": D, "collected": COLLECTED, "subtests": SUB, "red": RED, "sqlite": SQ, "lab": LAB,
        "mutations": MUTS, "mutations_killed": MUTS, "widths": 21, "code_counts": INV, "new_test_funcs": NEW_FUNCS, "exec_collected": EXEC_COLLECTED,
        "fingerprint": FP12, "fingerprint_before": KEYS[-2][:12], "fingerprint_count": len(KEYS), "append_at": APPEND_AT,
        "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE,
        "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ, "lines_nonempty": NONEMPTY, "crossed": CROSSED,
        "hold_minutes": HOLD_MIN, "tally_delta": tally_delta,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-94.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
'''
p.write_text(head + TAIL, encoding="utf-8")
compile(head + TAIL, "r94.py", "exec")
print("stage 2 ok; lines:", (head + TAIL).count("\n"))
