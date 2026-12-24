"""Run 102: the closing script is adapted to what the run measured after the provisional previews were read.
(1) the default suite is below the floor by one (a failure in a file this run did not touch: the known coarse-clock risk of ledger
    section 11; that test passes alone three times): the floor keeps its numbers, every row says «dưới sàn», the risk row counts
    the second meeting, and the root fix is the first work of the next run (AD-54), page part four the run after;
(2) the turn stalled with the lock held (from 00:10 to 02:32): the stall and the lock minutes are facts of the record;
(3) the time of the suite is the hour of its end, the time of the other rows the hour of the write.
Every substitution is counted. Usage: r102_patch_close3.py <r102.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new):
    global text
    if text.count(old) != 1:
        at = text.rfind(old[:12])
        print("MISMATCH", text.count(old), ascii(old[-24:]), ascii(text[at + len(old) - 34:at + len(old) + 12]) if at >= 0 else "prefix absent")
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)


sub('Usage: r102.py <repo> <W> [--dry] [--provisional]"""',
    'The default suite came back BELOW the floor by one: a failure in a file this run did not touch, the known coarse-clock risk of ledger\n'
    'section 11 (two review events with one timestamp come back in the other order); that test passes alone; the floor keeps its numbers and\n'
    'the root fix is the first work of the next run. The turn stalled with the lock held (from 00:10 to 02:32), so this is a short close.\n'
    'Usage: r102.py <repo> <W> [--dry]"""')
sub('DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"',
    'DLOG = f"{PREFIX}-default.log"  # the real run of this run\'s suite; the provisional placeholder is no longer read')
sub('assert D["exit"] == 0 and DT.rstrip()', 'assert D["exit"] == 1 and DT.rstrip()')
sub('FLOOR = c.fact(floor=[D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]])["floor"]\nassert FLOOR == [1232, 758, 474, 43], FLOOR',
    'FAILED = c.fact(failed=re.search(r"(\\d+) failed", D["line"]).group(1))["failed"]\n'
    'FLOOR = c.fact(floor=[1232, 758, 474, 43])["floor"]  # the floor keeps its numbers: this run is below it\n'
    'assert D["passed"] + D["skipped"] + int(FAILED) == FLOOR[0] and FLOOR[1] - D["passed"] == int(FAILED) == 1 and D["skipped"] == FLOOR[2] and D["subtests"] == FLOOR[3], (D, FAILED)\n'
    'SU = c.fact(suite_passed=D["passed"], suite_failed=int(FAILED), suite_skipped=D["skipped"], below=FLOOR[1] - D["passed"])')
sub('assert (OLD[0], OLD[1]) == (None, "1"), OLD\n',
    'assert (OLD[0], OLD[1]) == (None, "1"), OLD\n'
    + r'''# The red test of the default suite, run alone three times after the suite; the hour its run ended; the stall of this turn.
SOLO = c.fact(solo={n: verdict(f"{PREFIX}-single-{n}.log") for n in ("1", "2", "3")})["solo"]
assert [SOLO[n][0] for n in SOLO] == [None] * 3 and [SOLO[n][1] for n in SOLO] == ["1"] * 3, SOLO
SOL = c.fact(solo_runs=len(SOLO), solo_passed=sum(int(SOLO[n][1]) for n in SOLO))
END = re.search(r"suite end (\d\d:\d\d:\d\d)", DT[-40:])
assert END and END.group(1) < LOCKFULL.group(2) and datetime.now().strftime("%d/%m/%Y") == DAY, END and END.groups()
SUITE_AT = c.fact(suite_at=END.group(1)[:5])["suite_at"]
STALL = c.fact(stall_from=datetime.fromtimestamp((W / "tmp" / "r102-fail-w.txt").stat().st_mtime).strftime("%H:%M"),
              resumed=datetime.fromtimestamp((W / "logs" / f"{PREFIX}-single-1.log").stat().st_mtime).strftime("%H:%M"))
HELD = c.fact(lock_minutes=int((datetime.now() - datetime.fromisoformat(LOCKFULL.group(1) + "T" + LOCKFULL.group(2))).total_seconds() // 60))["lock_minutes"]
REDTEST = "tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]"
SEC11 = c.fact(risk_section=11)["risk_section"]  # the section of the ledger that holds the risk table
''')
sub("next_run=RUN + 1, review_no=", "next_run=RUN + 1, after_next=RUN + 2, review_no=")
# --- sheet fields 11, 14, 15 ---
sub("ba hành trình, {ALL[1]} đạt ở lần chạy lấy ảnh, hành trình hồ sơ thỏa thuận đỏ trên trang cũ; `tests/browser_influence.py` chạy lại {OLD[1]} đạt; bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn không đổi số; ruff đạt trên tệp đã đổi; không có fingerprint mới (tệp dưới `app/static`).\")",
    "ba hành trình, {ALL[1]} đạt, hành trình hồ sơ thỏa thuận đỏ trên trang cũ; `tests/browser_influence.py` chạy lại {OLD[1]} đạt; bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua: dưới sàn {SU['below']} đạt, ở `test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` (rủi ro đồng hồ thô ghi ở mục {SEC11}; tệp lượt này không đổi; riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc còn nợ); ruff đạt; không fingerprint mới.\")")
sub("`AD-60k-journey-old.log`, `AD-60k-default.log`; ", "`AD-60k-journey-old.log`, `AD-60k-default.log`, `AD-60k-single-1.log` đến `AD-60k-single-3.log`; ")
sub("Bàn giao từ lượt {RUN}: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần bốn",
    "Bàn giao từ lượt {RUN}: lượt {N['next_run']} lấy khóa bằng mã `AD-54` để sửa gốc rủi ro đồng hồ thô của lịch sử duyệt (phép thử `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` đỏ ở lượt {RUN}: hai sự kiện cùng dấu thời gian quay lại đảo thứ tự; viết phép thử hồi quy tất định, sửa gốc, commit, chạy lại cả bộ mặc định, ghi cả hai lần), rồi lượt {N['after_next']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần bốn")
# --- archive journal, measurement ---
sub("f\"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({SECS} s), sàn không đổi số; ruff đạt trên tệp đã đổi; không đổi tệp Python dưới `app/` hay `migrations/`, không fingerprint mới. Sổ đọc trọn",
    "f\"Bộ mặc định trên cây sạch `{CODE}` (xong lúc {SUITE_AT}): {FLOOR[0]} thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, {FLOOR[3]} subtest đạt ({SECS} s): dưới sàn {FLOOR[1]} đạt, sàn giữ nguyên; lỗi ở `{REDTEST}` (nhận `['approved', 'comment']`, mong `['comment', 'approved']`: khớp rủi ro đồng hồ thô đã ghi ở mục {SEC11}; tệp lượt này không đổi, máy đang tải tiến trình của dự án khác; chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt); gốc chưa sửa. Ruff đạt trên tệp đã đổi; không đổi tệp Python dưới `app/` hay `migrations/`, không fingerprint mới. Lượt giữ khóa {HELD} phút: bị treo từ {STALL['stall_from']} tới {STALL['resumed']} rồi chốt ngắn; cây sạch suốt, không thao tác ghi dở. Sổ đọc trọn")
sub("bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest) trên cây `{CODE}`;",
    "bộ mặc định {FLOOR[0]} thu thập ({SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, {FLOOR[3]} subtest; dưới sàn {SU['below']}) trên cây `{CODE}`;")
sub("| Lượt {N['next_run']}: giao diện phần bốn (việc của sự kiện) của trang `#/influence` |\")",
    "| Lượt {N['next_run']}: sửa gốc rủi ro đồng hồ thô (AD-54); lượt {N['after_next']}: giao diện phần bốn (việc của sự kiện) của trang `#/influence` |\")")
sub("lượt {AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn trước đó: không đổi số; tệp hành trình mới không thuộc bộ mặc định (AD-38) |\")",
    "xong lúc {SUITE_AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua): dưới sàn {SU['below']} đạt, sàn giữ nguyên. Phép thử đỏ: `{REDTEST}` ở tệp lượt này không đổi (nhận `['approved', 'comment']`, mong `['comment', 'approved']`; rủi ro đồng hồ thô ở mục {SEC11}, mở từ lúc ghi ở dòng đó); chạy riêng {SOL['solo_runs']} lần sau đó: {SOL['solo_passed']} đạt ({SOLO['1'][4].replace('.', ',')} s, {SOLO['2'][4].replace('.', ',')} s, {SOLO['3'][4].replace('.', ',')} s) |\")")
# --- floor row, test row, risk row, journal row of the ledger ---
sub("Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch", "Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {DAY} trên cây sạch")
sub("f\"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn trước đó ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua): không đổi số. \" + EARLIER)",
    "f\"{FLOOR[0]} phép thử thu thập, {SU['suite_passed']} đạt, {SU['suite_skipped']} bỏ qua, {SU['suite_failed']} lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s): dưới sàn {FLOOR[1]} đạt, sàn giữ nguyên; lỗi ở `{REDTEST}` (thứ tự hai sự kiện cùng dấu thời gian: rủi ro đồng hồ thô ở mục {SEC11}, đã gặp lần hai; tệp lượt {RUN} không đổi; chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc chưa sửa). \" + EARLIER)")
sub("c.swap(\"| Kiểm thử |\", KT.group(0), f\"lượt {AT} ngày {DAY}, cây `{CODE}`\")",
    "c.swap(\"| Kiểm thử |\", KT.group(0), f\"lần đạt sàn gần nhất: {KT.group(0)}; lượt {SUITE_AT} ngày {DAY} trên cây `{CODE}`: {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua, {FLOOR[3]} subtest đạt, dưới sàn {SU['below']} đạt (lỗi ở `{REDTEST}`, tệp lượt {RUN} không đổi, riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc còn nợ)\")\n"
    "RISKROW = c.rows[c._line(\"| Trên máy có đồng hồ thô\")]\n"
    "trust_text(RISKROW)\n"
    "assert RISKROW.count(\"(đã gặp một lần ở lượt 01:19)\") == 1, RISKROW[-160:]\n"
    "c.swap(\"| Trên máy có đồng hồ thô\", \"(đã gặp một lần ở lượt 01:19)\", f\"(đã gặp hai lần: lượt 01:19 ngày 12/12/2026 và lượt {RUN}, {SUITE_AT} ngày {DAY} trên cây `{CODE}`, khi máy còn tải; lần sau chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; sửa gốc ở lượt {N['next_run']})\")")
sub("f\"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, sàn không đổi số; ruff đạt trên tệp đã đổi. Ứng dụng báo lịch",
    "f\"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập, {SU['suite_passed']} đạt, {SU['suite_failed']} lỗi, {SU['suite_skipped']} bỏ qua: dưới sàn {SU['below']} đạt (lỗi ở `test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]`, rủi ro đồng hồ thô ở mục {SEC11}; tệp lượt này không đổi; chạy riêng {SOL['solo_runs']} lần {SOL['solo_passed']} đạt; gốc còn nợ); ruff đạt trên tệp đã đổi. Lượt bị treo khi giữ khóa (từ {STALL['stall_from']} tới {STALL['resumed']}), tiếp lại rồi chốt ngắn; cây sạch, không thao tác ghi dở. Ứng dụng báo lịch")
# --- next work, checkpoint, lesson ---
sub("NEXT_NEW = f\"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần bốn (việc của sự kiện) của trang `#/influence`\"",
    "NEXT_NEW = f\"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-54` để sửa gốc rủi ro đồng hồ thô (phép thử `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]`), rồi lượt {N['after_next']} dựng giao diện phần bốn (việc của sự kiện) của trang `#/influence`\"")
sub("nối «Trước đó» của «Sàn test» sửa lại)\")",
    "nối «Trước đó» của «Sàn test» sửa lại; bộ mặc định dưới sàn {SU['below']} lỗi ở `test_review_lifecycle.py` (rủi ro đồng hồ thô đã ghi ở mục {SEC11}, gốc còn nợ); lượt treo từ {STALL['stall_from']} tới {STALL['resumed']} rồi chốt ngắn)\")")
sub("Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở",
    "Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-54` và sửa gốc rủi ro đồng hồ thô của lịch sử duyệt (phép thử `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` đỏ ở lượt {RUN} lúc {SUITE_AT}: hai sự kiện cùng dấu thời gian quay lại đảo thứ tự, rủi ro ghi ở mục {SEC11}; đọc phiếu `AD-54` và mã lịch sử duyệt trước, viết phép thử hồi quy tất định ghim đồng hồ và mã, sửa gốc, chạy phép thử trên SQLite và PostgreSQL lab, fingerprint mới vì đổi `app/`, commit, chạy lại cả bộ mặc định, ghi cả hai lần chạy), rồi lượt {N['after_next']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở")
sub("(một phần trang một lượt là đủ tiến triển). \"",
    "(một phần trang một lượt là đủ tiến triển). Một lượt bị treo khi giữ khóa mà tiếp lại được (lượt {RUN}: treo từ {STALL['stall_from']} tới {STALL['resumed']}) thì chốt ngắn theo số đo thật rồi nhả khóa, không mở việc mới. \"")
sub("và chỉ chạy lại khi script vá thoát 0. Lượt {RUN}.\")",
    "và chỉ chạy lại khi script vá thoát 0. Một lượt bị treo khi giữ khóa (lượt {RUN}: tiếp lại sau hơn hai tiếng) thì chốt ngắn theo số đo thật rồi nhả khóa; một phép thử đỏ ở tệp lượt không đụng tới được ghi là dưới sàn, không chạy lại để lấy xanh. Lượt {RUN}.\")")
# --- facts json ---
sub('"kind": "page part three (no Python change) and one repaired link",', '"kind": "page part three (no Python change), one repaired link, default suite below the floor by one (known coarse-clock risk), stalled turn, short close",')
sub('"default": D, "floor": FLOOR,', '"default": D, "failed": FAILED, "solo": SOLO, "suite_at": SUITE_AT, "stall": STALL, "lock_minutes": HELD, "floor": FLOOR,')
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("closing script patched for the red suite, the stall and the next work")
