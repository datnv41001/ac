"""Run 82: management review 10 at the head of the run, then the rival-insertion tests of AD-58 with the two fixes the red runs forced
(committed on their own before this script runs). The script writes the review into archive part A above review 9, the journal row, one
decision, two measurement rows and two lessons; resets the counter «từ review 8»; records the progress of the item in its sheet; corrects
three stale rows of section 0 that the reader of this run found.
Usage: r82.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-58c", "082a2e1", "32daaa7", "AD-58"
EVIDENCE = W / "evidence" / "AD-58"
c = Closing(repo, W, DRY, "r82")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/quote_models.py", "app/quotes.py", "migrations/registry-runtime.lock.json", "tests/test_quotes.py"]
COUNT_WORD = {3: "ba", 4: "bốn", 5: "năm", 6: "sáu", 7: "bảy", 8: "tám", 9: "chín"}


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def verdict(name):
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- facts: Git, the lock, the model, the automation, the logs of the run -----------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-58b-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
RED = {n: verdict(f"{PREFIX}-rival{n}-sqlite.log") for n in (1, 2, 3)}
assert [(RED[n][0], RED[n][1], RED[n][2]) for n in RED] == [("1", "5", "6"), ("1", "5", "6"), (None, "6", "6")], RED
assert "UNIQUE constraint failed: quotes.tenant_id" in c.log(f"{PREFIX}-rival1-sqlite.log") and "assert 200 == 409" in c.log(f"{PREFIX}-rival2-sqlite.log")
SETUP = c.log(f"{PREFIX}-rival-red-sqlite.log")
assert "2 failed, 2 skipped" in SETUP and "AssertionError: 422" in SETUP
OLDV = verdict(f"{PREFIX}-rival-red2-sqlite.log")
assert (OLDV[0], OLDV[1], OLDV[2]) == ("1", "1", "2") and "UNIQUE constraint failed: quotes.tenant_id" in c.log(f"{PREFIX}-rival-red2-sqlite.log"), OLDV
LAB = verdict(f"{PREFIX}-rival1-lab.log")
assert (LAB[0], LAB[1], LAB[2]) == (None, "12", None), LAB
MUT = c.log(f"{PREFIX}-mutation-summary.log")
assert "RESULT: 6 of 6 mutations killed" in MUT and MUT.count("KILLED") == 6 and "only the ledger open: True" in MUT, MUT[-200:]
MUTS = c.fact(mutations=6, killed=6, branches=5, guards=1)["mutations"]
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log")
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-lock-check-1.log") and "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-1.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-2.log")
APPENDS = [datetime.fromtimestamp((W / "logs" / f"{PREFIX}-lock-append{name}.log").stat().st_mtime).strftime("%H:%M") for name in ("-1",)]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS))["fingerprints"][0]
assert len(KEYS) == 199 and KEYS[-2][:12] == "b3a7888b6d9c" and len({KEYS[-1], KEYS[-2]}) == 2
# --- the floor row is read before the default suite is compared with it -------------------------------------------------------------------
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and HEAD.group(3) == "4b4d231", san[:200]
OLD = c.fact(old=[int(OLDNUM.group(n)) for n in (1, 2, 3, 4)])["old"]
DT = c.log(f"{PREFIX}-default.log")
assert DT.split("\n")[0] == f"tree {CODE} uncommitted=1" and DT.split("\n")[1] == "uncommitted files:  M docs/AMC-AUTO-DEV-LEDGER.md;", DT.split("\n")[:3]
D = c.pytest_log(f"{PREFIX}-default.log")["pytest"]
assert D["exit"] == 0 and "ended" in DT, D
GROWTH = c.fact(growth=[D["passed"] - OLD[1], D["skipped"] - OLD[2]], collected=D["passed"] + D["skipped"])["growth"]
assert GROWTH == [2, 2] and D["passed"] + D["skipped"] - OLD[0] == 4 and D["subtests"] == OLD[3], (D, OLD)
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","), collected=D["passed"] + D["skipped"])["seconds_comma"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
# --- the facts of the review, measured by script --------------------------------------------------------------------------------------------
RV = json.loads((EVIDENCE / "review10-facts.json").read_text(encoding="utf-8"))
ROWS = RV["rows_since_review9"]
assert len(ROWS) == RV["productive_runs"] == 8 and RV["failed_runs"] == 0 and [r["item"] for r in ROWS] == ["AD-19", "AD-19", "AD-56", "AD-56", "AD-56", "AD-56", "AD-58", "AD-58"]
assert sum(r["minutes"] for r in ROWS) == RV["minutes_total"] and RV["commits_since"] == sum(RV["commit_kinds"].values())
assert RV["rec74"] == "e306809" and RV["floor"] == [[1131, 711, 420, 43], [1153, 720, 433, 43]] and RV["items"][1][0] == 62 and RV["items"][1][1]["DONE"] == 21
RECHECK = (EVIDENCE / "review10-archive-recheck.txt").read_text(encoding="utf-8")
RC = re.search(r"counts checked: (\d+) \| add up and found in a log: (\d+) \| not verified: (\d+)", RECHECK)
RCO = re.search(r"rows written before run 80: (\d+) checked, (\d+) verified \| rows written since: (\d+) checked, (\d+) verified", RECHECK)
assert RC and RCO and RC.group(1) == RC.group(2) and RC.group(3) == "0" and RCO.group(1) == RCO.group(2), (RC and RC.group(0), RCO and RCO.group(0))
V = c.fact(total=RV["minutes_total"], longest=RV["minutes_longest"], shortest=RV["minutes_shortest"], over20=RV["over20"], over30=RV["over30"], over60=RV["over60"],
           mean=RV["mean"], hours=f"{RV['minutes_total'] / 60:.1f}".replace(".", ","), commits=RV["commits_since"], kinds=RV["commit_kinds"],
           added=RV["lines_added_by_area"], ledger=RV["ledger_chars"], archive=RV["archive_chars"], lessons=RV["lessons"], floor=RV["floor"], items=RV["items"],
           gaps=RV["gaps_minutes"], gap_min=min(RV["gaps_minutes"]), gap_max=max(RV["gaps_minutes"]), logs=RV["log_files"], scripts=RV["new_scripts"], dry=RV["dry_logs"],
           sheets={s["item"]: (s["fields"]["10"], s["fields"].get("11", 0), s["sum"]) for s in RV["sheets"]},
           recheck=[int(RC.group(1)), int(RCO.group(1)), int(RCO.group(3))], window=[74, 81], previous=278, prior_runs=7, jour96=[9, 8, 2, 6], webhooks_funcs=7)
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [81, 80, 1, 12, 7, 15], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("9", "10", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
assert RUN == int(sched.group(5)), (RUN, sched.group(5))
REVIEW_NO, NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32 = int(sched.group(4)), int(sched.group(4)) + 1, RUN + 8, int(sched.group(8))
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=REVIEW_NO, prev_review_no=int(sched.group(3)), next_review_no=NEXT_REVIEW_NO, next_review_run=NEXT_REVIEW_RUN,
           next_r32=NEXT_R32, since8=values[4], counters=values)
assert (NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32) == (11, 90, 97), N
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 21, 37, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
PAUSED = c.fact(enabled=EN, paused_runs=[RUN - 8, RUN - 7, RUN - 6, RUN - 5, RUN - 4, RUN - 3, RUN - 2, RUN - 1, RUN])["paused_runs"]
assert PAUSED == list(range(74, RUN + 1))
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], 0, values[5] + 1]
NEW_NOTE = f"Sau review quản trị lần thứ {REVIEW_NO}; review gần nhất ở đầu lượt {AT} ngày {DAY}"
RUNLIST = ", ".join(str(n) for n in PAUSED[:-1]) + f" và {RUN}"
MODEL_OLD = "`$W/tmp/r81.py` cho lượt viết mã của một hạng mục đã mở khi phiếu được bổ sung trước mã ở cùng lượt (năm trường của phiếu lớn lên, sàn mới, fingerprint mới, một quyết định và hai số đo),"
MODEL_NEW = "`$W/tmp/r82.py` cho lượt có review 8 kèm việc của hạng mục (review viết theo số của script, ba dòng lỗi thời của mục 0 sửa lại, phép thử chèn đối thủ), " + MODEL_OLD
T = c.fact(functions=7, collected=12, screen=[1440, 820, 390], doc="docs/PR16-ONBOARDING.md", field10=700, field11=500, lines_read=488, versions=6, levels=1, stalled=64, charter=[49, 24], r32_run=65, ledger_delta=21, status=[200, 409, 422, 500])
WRAPPED = (W / "tmp" / "r82-ledger-wrap.txt").read_text(encoding="utf-8").split("\n")
LINES_READ = c.fact(lines_read=len([r for r in WRAPPED if r.strip()]))["lines_read"]

# --- the review (archive part A, above review 9) -------------------------------------------------------------------------------------
S56, S19, S58 = V["sheets"]["AD-56"], V["sheets"]["AD-19"], V["sheets"]["AD-58"]
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {REVIEW_NO}) · viết lúc {AT} ngày {DAY} ở đầu lượt {RUN} · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    f"Phạm vi: tám lượt định kỳ có tiến triển, từ lượt {V['window'][0]} (mở lúc 21:05 ngày 13/12/2026) đến lượt {V['window'][1]} (mở lúc 01:26 ngày {DAY}); không lượt nào thất bại hay không có khóa ở giữa; "
    f"hạng mục của tám dòng: AD-19: 2; AD-56: 4; AD-58: 2. Quy tắc là tám lượt có tiến triển sau một lần review; lần này đúng hạn. Số lấy bằng script từ bảng lượt của phần A, từ Git (từ `{RV['rec74']}`, commit ghi sổ của lượt 74, đến HEAD trước lượt này) và từ tệp của sổ tại hai commit: "
    f"`$W/tmp/r82_review_facts.py`, kết quả ở `$W/evidence/AD-58/review10-facts.json`. Chiến lược đã ghi ở lần rà 32 lần thứ hai (đầu lượt 65), không lặp lại. Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc, không kể dòng trống); phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} (21 dòng của lượt 81) và đọc lại từng dòng mình sửa. "
    f"Việc review 9 giao cho review này: kiểm lại số của các dòng lưu trữ ghi trước lượt 80, khi công cụ ghi sổ chưa kiểm dòng lưu trữ. Làm bằng `$W/tmp/r82_archive_recheck.py`: {V['recheck'][0]} con số test của bảng lượt, bảng số đo và ba dòng sàn của sổ, trong đó {V['recheck'][1]} của các dòng ghi trước lượt 80; mỗi con số phải cộng đúng và phải khớp một dòng verdict thật trong `$W/logs` ({V['recheck'][0]} trên {V['recheck'][0]} khớp, 0 sai); phép kiểm đã bắt một con số gieo sai. Giới hạn: chỉ con số test được kiểm lại; phút, bộ đếm và độ dài của các dòng cũ chưa được kiểm lại. "
    f"Ghi chú vận hành: khoảng trống giữa các lượt từ {V['gap_min']} tới {V['gap_max']} phút; ở đầu mỗi lượt của cửa sổ và của lượt này ứng dụng báo lịch `enabled` {EN}, trạng thái `{ST}` trong khi lượt vẫn tới.",
    f"1. **Giá trị đã tạo.** (a) AD-19 đóng ở mức L3 trong lab (tài liệu threat model của bốn module sandbox và phép thử đọc tài liệu ở lượt 74, mười dòng ma trận dẫn phép thử âm của bốn module ở lượt 75). "
    f"(b) AD-56 đóng ở mức L3 trong lab sau bốn lượt: bộ nhận webhook có chữ ký và sổ ghi hiệu ứng, trang cho nhân viên với hành trình Chromium, tài liệu module, dòng 5 bắt buộc của ma trận có phép thử; lúc đóng tìm ra hai lỗi thật của bộ nhận (thứ tự của hai sự kiện cùng dấu giờ; nhánh đua trả lỗi máy chủ trên PostgreSQL) và sửa kèm phép thử hồi quy. "
    f"(c) AD-58 mở bằng phiếu và phần một có mã: biểu giá dịch vụ, báo giá có dòng chụp giá theo phiên bản, đơn hàng của khách theo digest, thao tác lập SOW từ đơn hàng. (d) Bộ mặc định từ {V['floor'][0][0]} phép thử thu thập ({V['floor'][0][1]} đạt, {V['floor'][0][2]} bỏ qua) lên {V['floor'][1][0]} ({V['floor'][1][1]} đạt, {V['floor'][1][2]} bỏ qua) tại sàn của lượt 81. "
    f"(e) Hạng mục từ {V['items'][0][0]} lên {V['items'][1][0]}, đã đóng từ {V['items'][0][1]['DONE']} lên {V['items'][1][1]['DONE']}; bài học từ {V['lessons'][0]} lên {V['lessons'][1]}. (f) Một lỗi của công cụ ghi sổ của mọi lượt trước tìm thấy ở lượt 80 (dòng lưu trữ chưa từng được kiểm) và sửa. (g) Chưa có người dùng thật nào được hỏi hay hưởng lợi; giá trị tới nay là khả năng kiểm trong lab.",
    f"2. **Thời gian.** Tám lượt giữ khóa {V['total']} phút ({V['hours']} giờ): trung bình {V['mean']}, dài nhất {V['longest']} (lượt 79, đóng AD-56 sau khi tìm ra hai lỗi), ngắn nhất {V['shortest']} (lượt 75); {V['over20']} lượt trên 20 phút, {V['over30']} trên 30, {V['over60']} quá 60. "
    f"Cửa sổ trước dùng {V['previous']} phút cho {V['prior_runs']} lượt (review lần thứ {N['prev_review_no']}, có một lượt giữ khóa 64 phút mà không ra kết quả). Tám lượt không gọi mô hình.",
    f"3. **Vấn đề lặp lại.** (a) Phép thử mới cần nhiều lần chạy vì kỳ vọng của người viết sai, không phải vì mã sai: lượt giao diện của AD-56 chạy hành trình {V['jour96'][0]} lần trước commit (1 đạt, {V['jour96'][1]} lỗi: {V['jour96'][3]} của phép thử, {V['jour96'][2]} của trang); lượt viết mã của AD-58 chạy sáu lần trên SQLite và ba lần trên lab (hai lần đầu đỏ vì hàm đọc số liệu của phép thử). Cùng dạng với review lần thứ 8 và 9. "
    f"(b) Lỗi chỉ hiện trên PostgreSQL lab ở mỗi module mới: lượt đóng AD-56 (nhánh đua trả lỗi máy chủ), lượt viết mã AD-58 (chính sách dòng trả 0 cho phép thử đọc không có tác tử). (c) Phép kiểm của khâu chốt thất bại trước ở lỗi của chính phép kiểm: lượt 81 ba script kiểm, mỗi lần bản ghi vẫn đúng. "
    f"(d) Lịch của ứng dụng báo tạm dừng ở cả tám lượt của cửa sổ (và ở lượt này): báo mỗi lượt, chưa được gỡ. (e) Mới ở lượt này: khi đọc mã để viết phép thử chèn đối thủ cho AD-58 thì thấy trường 11 của phiếu đòi phép thử đó mà lượt 81 chưa viết và không ghi là còn nợ; phép thử cháy tìm ra một lỗi thật (lượt ghi đầu của báo giá nằm ngoài khối bắt lỗi nên cùng khóa yêu cầu tới đồng thời gây lỗi máy chủ) và một guard thiếu ở SQLite (xem mục 10). "
    f"(f) Cũng mới: một nhận định của phiên làm việc rút lại ngay trong lượt (xem bài học của lượt này).",
    f"4. **Quá phức tạp.** Có, ở chỗ ghi chép: sổ từ {V['ledger'][0]} lên {V['ledger'][1]} ký tự, lưu trữ từ {V['archive'][0]} lên {V['archive'][1]} trong tám lượt; phiếu của AD-56 sau khi đóng dài {S56[2]} ký tự, riêng trường tiêu chí {S56[0]} và trường phép thử {S56[1]}; phiếu AD-19 {S19[2]} (trường tiêu chí {S19[0]}); phiếu AD-58 {S58[2]} khi còn đang làm (trường tiêu chí {S58[0]}). "
    f"Mã sản phẩm trong {V['commits']} commit: thêm {V['added']['app/']} dòng dưới `app/`, {V['added']['migrations/']} dưới `migrations/`, {V['added']['tests/']} dưới `tests/`, {V['added']['docs/']} dưới `docs/`; {V['kinds']['code']} commit chạm `app/` hoặc `migrations/`, {V['kinds']['tests']} chỉ phép thử, {V['kinds']['docs']} chỉ tài liệu ghi chép. Từ lượt {N['next_run']}: mỗi lượt thêm tối đa {T['field10']} ký tự ở trường 10 và {T['field11']} ký tự ở trường 11 của một phiếu, con số của phép thử để ở bảng số đo (quyết định ở phần B).",
    "5. **Đào sâu một trường hợp.** Không. AD-19 hai lượt, AD-56 bốn lượt (hai lỗi thật tìm ra lúc đóng), AD-58 hai lượt rồi phần còn lại. Phép thử chèn đối thủ của lượt này là làm nốt điều phiếu đã đòi, không phải việc mới.",
    f"6. **Chức năng quan trọng đang bị bỏ.** Không đổi so với review lần thứ {N['prev_review_no']}: (a) năng lực AI: không lượt gọi mô hình nào kể từ lượt 23:01 ngày 11/12/2026; đề xuất G-10 (một hạng mục về chất lượng đầu ra của các vai AI) chờ chủ dự án; (b) vòng khách duyệt bản bàn giao (AD-42) và vòng đời run sau khi chia sẻ (AD-39); (c) ma trận 49 module × tín hiệu nghiệm thu và 24 workflow × phép kiểm (AD-10 đến AD-13); (d) nhu cầu thị trường: chưa có bằng chứng nào (AD-20 chưa có phiếu; đề xuất G-8 chờ); (e) hai lỗi thật đang mở: AD-53 (cần Linux) và AD-44 (ba phép thử của bản lịch sử). "
    f"(f) Ba dòng lỗi thời của mục 0 do tác tử đọc sổ tìm ra trong lượt này: dòng «Milestone» còn dừng ở review lần thứ 8, dòng «Lab» thiếu hai dòng migration đã cài (bộ nhận webhook, báo giá), dòng «Chờ chủ dự án» thiếu đề xuất G-10; ba dòng sửa trong commit sổ của lượt này, số của lab đọc bằng lệnh từ các bảng phiên bản ({T['versions']} dòng, mỗi dòng ở mức {T['levels']}).",
    f"7. **Test chỉ chứng minh fixture.** Mọi bằng chứng dùng tài khoản và dữ liệu tổng hợp trong lab. Đường dương chỉ được cho thấy bởi hành trình Chromium với tài khoản tổng hợp; các hành trình không thuộc bộ mặc định và không có CI. Lớp cơ sở dữ liệu của các module được tin theo phép thử âm ở API và SQL thô. "
    f"Về đột biến: AD-56 có một đột biến vẫn xanh trên lab (T-09); báo giá chưa được đo đột biến ở lượt 81. Lượt này đo: {MUTS} đột biến (mỗi nhánh bắt lỗi của một đường ghi, và guard SQLite mới), {MUTS} trên {MUTS} bị phép thử bắt. "
    f"Phép thử nghiệm thu của AD-58 đạt ở cả hai nhánh ở lượt 81 trong khi cùng khóa yêu cầu tới đồng thời gây lỗi máy chủ: phép thử đạt chưa có nghĩa là đủ, phép thử chèn đối thủ của trường 11 phải viết trong cùng lượt với mã.",
    "8. **Đơn giản hóa.** (a) Giữ: mô tả một lần mỗi lượt ở bảng lượt; mỗi module đi theo phiếu → mã → trang → tài liệu và đóng. (b) Ghi chép: từ lượt kế mỗi lượt thêm tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 của phiếu; con số để ở bảng số đo. "
    "(c) Trước khi viết «Chưa làm» ở trường 10: đối chiếu từng yêu cầu của trường 10 và trường 11 với tệp phép thử bằng lệnh (tìm cấu trúc phép thử tương ứng), rồi ghi phần còn nợ. (d) Một phép thử chạy trên mã cũ mà đạt thì không phải bằng chứng của một lỗi: chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    "(e) Mỗi guard của SQLite đặt cạnh luật của trigger PostgreSQL mà nó phản chiếu; danh sách luật không có bản phản chiếu ghi ở trường 9 của phiếu.",
    f"9. **Chuyển trọng tâm.** Không đổi: AD-58 (trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab), rồi AD-57, AD-60, AD-59; AD-61 sau nhóm đó. Khoảng trống lớn nhất vẫn là năng lực AI; đề xuất G-10 chờ chủ dự án kể từ lượt 74.",
    f"10. **Đổi cách làm từ lượt này.** (1) Lượt này viết review rồi làm phép thử chèn đối thủ của AD-58: phép thử cháy trước trên mã cũ cho thấy lượt ghi đầu của báo giá nằm ngoài khối bắt lỗi (cùng khóa yêu cầu tới đồng thời gây lỗi máy chủ thay vì 409) và guard SQLite thiếu luật «báo giá đã đóng không bị đổi lại» (một lần từ chối tới sau trả 200 trên SQLite, 409 trên PostgreSQL); hai sửa đổi tối thiểu ở `{CODE}` kèm phép thử ghim giá trị toàn dấu cách là thân không hợp lệ. "
    f"(2) Bộ đếm «từ review 8» đặt lại bằng review này; lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (tám lượt có tiến triển sau lượt này; mỗi lượt thất bại hoặc không có khóa dời thêm một lượt). (3) Ứng dụng báo lịch tạm dừng ở đầu lượt này trong khi lượt vẫn được kích hoạt: vòng tự động không tự tạo lịch mới và báo chủ dự án. "
    "(4) Một nhận định sai của phiên làm việc được rút lại trong cùng lượt: đọc định nghĩa trường của mô hình yêu cầu thì tưởng giá trị toàn dấu cách gây lỗi máy chủ ở ba route; phép thử chạy trên mã cũ đạt ngay vì mô hình đã cắt khoảng trắng ở đầu cuối. Ghi ở đây để lượt sau không lặp lại cách kết luận khi chưa chạy phép thử.",
]
c.review(REVIEW)
c.decision(f"| {DAY} | Từ lượt {N['next_run']}: mỗi lượt thêm tối đa {T['field10']} ký tự ở trường 10 và {T['field11']} ký tự ở trường 11 của một phiếu, con số của phép thử để ở bảng số đo; trước khi viết «Chưa làm» đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ | "
           f"Phiếu của AD-56 sau khi đóng dài {S56[2]} ký tự (trường tiêu chí {S56[0]}); con số lặp lại giữa phiếu, dòng «Sàn test» và bảng số đo; lượt 81 bỏ sót một yêu cầu của trường 11 mà không ghi là còn nợ; một nhận định về giá trị toàn dấu cách bị rút lại vì kết luận khi chưa chạy phép thử "
           f"| Giữ nhịp ghi như cũ (mỗi lượt một đoạn ở trường 10 và trường 11); dời toàn bộ tiến độ sang lưu trữ (phiếu mất phần lịch sử của hạng mục) | Thước mới chưa được công cụ ghi sổ kiểm: phải đo bằng script ở mỗi lượt đóng; một lượt có nhiều kết quả thật có thể cần hai lượt để ghi hết | Vòng tự động theo ủy quyền của review; chủ dự án có thể bác |")
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Review quản trị lần thứ {REVIEW_NO} ở đầu lượt (viết sau tám lượt có tiến triển kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa; tám lượt giữ khóa {V['total']} phút; kiểm lại {V['recheck'][0]} con số test của lưu trữ và của sổ bằng script, {V['recheck'][1]} trong các dòng ghi trước lượt 80, 0 sai; ba dòng lỗi thời của mục 0 sửa lại: «Milestone», «Lab», «Chờ chủ dự án»; quy định ghi ngắn lại từ lượt {N['next_run']}). "
    f"Rồi việc của AD-58: phép thử chèn đối thủ cho từng nhánh bắt lỗi của đường ghi (đối thủ ghi qua kết nối khác đúng lúc tra trước khi ghi) và phép thử ghim giá trị toàn dấu cách là thân không hợp lệ. Phép thử cháy trên mã cũ: cùng khóa yêu cầu của một báo giá tới đồng thời gây lỗi máy chủ vì lượt ghi đầu nằm ngoài khối bắt lỗi; sau sửa, một lần từ chối tới sau trả 200 trên SQLite vì guard thiếu luật của báo giá đã đóng. "
    f"Hai sửa đổi tối thiểu ở `{CODE}`. `tests/test_quotes.py` với {T['functions']} hàm, {T['collected']} phép thử thu thập: SQLite {RED[3][1]} đạt, {RED[3][2]} bỏ qua (ba lần chạy: hai đỏ như trên); PostgreSQL lab {LAB[1]} đạt ở lần chạy đầu; {MUTS} đột biến, {MUTS} bị bắt. "
    f"Bộ mặc định trên cây `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s); sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua; ruff đạt; fingerprint `{FP12}` ghi trước khi migrate của lab. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ chín liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc, không kể dòng trống); phiên làm việc đọc các dòng mình sửa. | `{CODE}` (phép thử, hai sửa đổi, tệp khóa runtime) và commit sổ của lượt này | bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest) trên cây `{CODE}`; `$W/evidence/AD-58/review10-facts.json`, `review10-archive-recheck.txt`, `$W/logs/AD-58c-*` (không kể tệp chứa token) | Lượt {N['next_run']}: trang của phần một `{ITEM}` với hành trình Chromium, rồi tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab |")
c.measure(f"| `tests/test_quotes.py` trên PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`, lượt {AT} ngày {DAY}; đột biến | {LAB[1]} đạt, 0 bỏ qua, 0 lỗi ({LAB[4]} s theo pytest) ở lần chạy đầu. Trên SQLite: {RED[3][1]} đạt, {RED[3][2]} bỏ qua ở lần thứ ba; lần thứ nhất: {RED[1][0]} lỗi, {RED[1][1]} đạt (cùng khóa yêu cầu của một báo giá tới đồng thời: lỗi máy chủ vì lượt ghi đầu nằm ngoài khối bắt lỗi, lỗi thật của mã); lần thứ hai: {RED[2][0]} lỗi, {RED[2][1]} đạt (một lần từ chối tới sau trả 200: guard SQLite thiếu luật «báo giá đã đóng không bị đổi lại»). "
          f"Trước đó hai lần chạy của lượt không kể: một lệnh thiếu biến (không phép thử nào chạy) và một lần cả hai phép thử mới đỏ vì lỗi của chính phép thử (vai ghi «Editor» thay vì «editor»). Đột biến bằng `$W/tmp/r82_mutate.py`: {MUTS} ({MUTS - 1} nhánh bắt lỗi của một đường ghi bị vô hiệu, 1 guard SQLite bị tắt), {MUTS} trên {MUTS} làm phép thử đỏ, mỗi lần tệp được hoàn nguyên |")
c.measure(f"| Bộ mặc định trên SQLite, cây `{CODE}` (chỉ sổ điều hành chưa commit: phần bổ sung phiếu của lượt này), lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). Sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua: hai hàm phép thử mới của AD-58 dùng fixture `api` (mỗi hàm một đạt và một bỏ qua). Ruff trên bốn thư mục đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa), ghi sau fingerprint `{KEYS[-2][:12]}` của lượt 81, trước khi chạy migrate của lab |")

# --- the sheet of AD-58 (ledger section 8): five fields grow by what this run measured --------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)] and "Sửa ở lượt 82, trước khi sửa mã" in FIELDS["11"]
trust_text(*FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Sửa ở lượt {RUN}: câu «mỗi trigger của PostgreSQL có bản giữ tương ứng trong SQLite» của lượt {N['prev']} chưa chính xác. Bản phản chiếu của SQLite có các luật không cần vai trò: danh tính cố định (hai bảng), điều khoản chỉ đổi khi còn nháp, bảng chuyển trạng thái, dòng và đơn hàng chỉ nhận thêm, và từ lượt này luật «báo giá đã đóng không bị đổi lại». Chưa có bản phản chiếu (luật cần vai trò hoặc giờ do ứng dụng đặt): chỉ nhân viên đổi điều khoản, vai trong chuyển trạng thái, đổi trạng thái kèm đổi điều khoản, giờ gửi và giờ đóng bắt buộc.")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY}: tiêu chí mới đạt trên SQLite và PostgreSQL lab; {MUTS} đột biến bị bắt. Lỗi thật tìm ra bởi phép thử cháy: lượt ghi đầu của báo giá ngoài khối bắt lỗi (lỗi máy chủ thay vì 409 khi cùng khóa yêu cầu tới đồng thời) và guard SQLite thiếu cho báo giá đã đóng; cả hai đã sửa ở `{CODE}`. Chưa làm: trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, phần đóng.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: tệp có {T['functions']} hàm, {T['collected']} phép thử thu thập; SQLite {RED[3][1]} đạt, {RED[3][2]} bỏ qua (ba lần chạy); PostgreSQL lab {LAB[1]} đạt ở lần đầu; {MUTS} đột biến, {MUTS} bị bắt; bộ mặc định {COLLECTED} thu thập ({PASSED} đạt, {SKIPPED} bỏ qua). Phần còn nợ của lượt {N['prev']} đã xong.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/evidence/AD-58/review10-facts.json` (số của review), `review10-archive-recheck.txt` (kiểm lại số lưu trữ), `$W/logs/AD-58c-rival-red2-sqlite.log`, `AD-58c-rival1-sqlite.log` đến `AD-58c-rival3-sqlite.log`, `AD-58c-rival1-lab.log`, `AD-58c-mut-1.log` đến `AD-58c-mut-6.log`, `AD-58c-mutation-summary.log`, `AD-58c-default.log`; công cụ `$W/tmp/r82_review_facts.py`, `r82_archive_recheck.py`, `r82_mutate.py`, `r82.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và làm trang của phần một với hành trình Chromium ở {T['screen'][0]} px, {T['screen'][1]} px và {T['screen'][2]} px (mẫu `$W/tmp/r78.py`, `r64.py`; import fixture `client` của `tests/browser_c3_content_gate.py`), rồi tài liệu của phần theo cấu trúc của `{T['doc']}`, rồi hợp đồng và phụ lục, rồi đóng ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= T["field10"] and GROWN["11"] <= T["field11"] and max(GROWN.values()) <= T["field10"] + 200, GROWN
c.fact(grown=GROWN)

# --- the ledger: section 7, counters, schedule, previous run, item in progress, next work, floors, fingerprint, checkpoint ---------------
c.swap(f"| {ITEM} |", "thao tác lập SOW từ đơn hàng, năm hàm phép thử; còn trang, tài liệu của phần, hợp đồng và phụ lục, phần đóng | IN_PROGRESS",
       f"thao tác lập SOW từ đơn hàng; lượt {RUN}: phép thử chèn đối thủ cho từng nhánh bắt lỗi và hai sửa đổi (`{CODE}`); còn trang, tài liệu của phần, hợp đồng và phụ lục, phần đóng | IN_PROGRESS")
c.counters(*NEW_COUNTERS, NEW_NOTE)
PAUSEDOLD = re.search(r"ở đầu (ba|bốn|năm|sáu|bảy|tám|chín) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
for old, new in (
        (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt"),
        (sched.group(0), sched.group(0).replace(f"ở đầu lượt {sched.group(1)} ngày {sched.group(2)} (lần thứ {sched.group(3)})", f"ở đầu lượt {AT} ngày {DAY} (lần thứ {REVIEW_NO})").replace(
            f"lần thứ {sched.group(4)} mở ở đầu lượt {sched.group(5)}", f"lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN}"))):
    c.swap("| Lịch |", old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt (sau tám lượt có tiến triển kể từ review lần thứ {N['prev_review_no']}; {V['total']} phút giữ khóa; kiểm lại {V['recheck'][0]} con số test của lưu trữ và của sổ bằng script, 0 sai; ba dòng lỗi thời của mục 0 sửa lại; quy định ghi ngắn lại từ lượt {N['next_run']}). "
    f"Việc của hạng mục: phép thử chèn đối thủ cho từng nhánh bắt lỗi của đường ghi và phép thử ghim giá trị toàn dấu cách; phép thử cháy trên mã cũ tìm ra lượt ghi đầu của báo giá ngoài khối bắt lỗi và một guard thiếu ở SQLite; hai sửa đổi tối thiểu (`{CODE}`). "
    f"`tests/test_quotes.py` với {T['functions']} hàm: SQLite {RED[3][1]} đạt, {RED[3][2]} bỏ qua; PostgreSQL lab {LAB[1]} đạt; {MUTS} đột biến, {MUTS} bị bắt. Bộ mặc định trên cây `{CODE}`: {COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, {SUBTESTS} subtest đạt ({SECS} s); sàn tăng {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua. Ruff đạt; fingerprint `{FP12}` ghi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ chín liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS), mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `{CODE}` (lượt {AT} ngày {DAY}): biểu giá dịch vụ, báo giá, đơn hàng của khách, thao tác lập SOW từ đơn hàng, {T['functions']} hàm phép thử đã có; còn trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, phần đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và làm trang của phần một theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
ms = c.rows[c._line("| Milestone |")]
MSOLD = "Review quản trị sau tám lượt có tiến triển: lần thứ 8 viết ở lượt 09:19 ngày 13/12/2026, lần thứ 7 ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A)."
assert ms.count(MSOLD) == 1
c.swap("| Milestone |", MSOLD, f"Review quản trị sau tám lượt có tiến triển: lần thứ {REVIEW_NO} viết ở lượt {AT} ngày {DAY}, lần thứ {N['prev_review_no']} ở lượt 21:42 ngày 13/12/2026, lần thứ 8 ở lượt 09:19 ngày 13/12/2026 và lần thứ 7 ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A).")
LBOLD = "Đo ở lượt 12:04 ngày 13/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; dòng migration của support desk ở mức 1, của thương mại ở mức 1, của thanh toán ở mức 1 và của PR & Influence ở mức 1)"
assert c.rows[c._line("| Lab |")].count(LBOLD) == 1
c.swap("| Lab |", LBOLD, f"Đo ở lượt {AT} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; sáu dòng migration của support desk, thương mại, thanh toán, PR & Influence, bộ nhận webhook và báo giá, mỗi dòng ở mức 1, đọc bằng lệnh từ các bảng phiên bản của lab)")
CHOLD = "ba đề xuất chờ duyệt ở lưu trữ phần G: G-7 (phiên giữ khóa bị gián đoạn rồi tiếp tục), G-8 (một lượt nghiên cứu của AD-20 xen giữa các nhóm của AD-05) và G-9 (độ rộng của phép quét dòng 3)."
assert c.rows[c._line("| Chờ chủ dự án |")].count(CHOLD) == 1
c.swap("| Chờ chủ dự án |", CHOLD, "bốn đề xuất chờ duyệt ở lưu trữ phần G: G-7 (phiên giữ khóa bị gián đoạn rồi tiếp tục), G-8 (một lượt nghiên cứu của AD-20 xen giữa các nhóm của AD-05), G-9 (độ rộng của phép quét dòng 3) và G-10 (một hạng mục về chất lượng đầu ra của các vai AI trước AD-58, AD-57, AD-60, AD-59; đề xuất ở lượt 74, ghi vào dòng này ở lượt 82).")
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
OPENED = re.search(r"đã có mã phần một ở `4b4d231` \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}\): [^;]+; năm hàm phép thử đạt trên SQLite và PostgreSQL lab\.", vk)
assert OPENED, "the sentence about AD-58 of run 81 must be in the row"
c.swap(VK, OPENED.group(0), f"đã có mã phần một ở `4b4d231` (lượt 01:58 ngày {DAY}) và từ lượt {AT} ngày {DAY} phép thử chèn đối thủ cho từng nhánh bắt lỗi với hai sửa đổi ở `{CODE}`; {T['functions']} hàm phép thử đạt trên SQLite và PostgreSQL lab, {MUTS} đột biến bị bắt.")
c.swap(VK, "Review quản trị lần thứ 9 viết ở đầu lượt 74 (sau sáu lượt có tiến triển và một lượt không ra kết quả ở giữa), lần thứ 10 mở ở đầu lượt 82 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt), lần rà 32 kế tiếp ở đầu lượt 97.",
       f"Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt {RUN} (sau tám lượt có tiến triển, không lượt nào thất bại hay không có khóa ở giữa), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt), lần rà 32 kế tiếp ở đầu lượt {NEXT_R32}.")
c.swap(VK, MODEL_OLD, MODEL_NEW)
TAILOLD = re.search(r"Việc kế: phần còn lại của `AD-58` \([^)]*\), rồi AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "the tail of the next work must be in the row"
c.swap(VK, TAILOLD.group(0), f"Việc kế: trang của phần một của `AD-58` (hành trình Chromium), rồi tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ {REVIEW_NO}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (thêm hai hàm phép thử của AD-58 trong `tests/test_quotes.py`: {T['functions']} hàm, {T['collected']} phép thử thu thập, {RED[3][1]} đạt, {RED[3][2]} bỏ qua; sổ điều hành của lượt chưa commit khi đo, không ảnh hưởng bộ thử): {COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({SECS} s). So với sàn trước đó ({OLD[1]} đạt, {OLD[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do hai hàm phép thử mới (mỗi hàm dùng fixture `api` cho một đạt và một bỏ qua); không phép thử nào khác đổi trạng thái. "
    f"Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8. Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-58 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56 ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:200]
c.swap("| Kiểm thử |", KHEAD.group(0), KHEAD.group(0).replace(re.search(r"lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `[0-9a-f]{7}`", KHEAD.group(0)).group(0), f"lượt {AT} ngày {DAY}, cây `{CODE}`")
         .replace(re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt", KHEAD.group(0)).group(0),
                           f"Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt"))
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
OLD_FP = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ", fp)
assert OLD_FP and KEYS[-2][:12] == OLD_FP.group(1), (OLD_FP and OLD_FP.groups(), KEYS[-2][:12])
c.swap("| Fingerprint runtime |", f"fingerprint mới nhất `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}",
       f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPENDS[0]} ngày {DAY} sau khi sửa lượt ghi đầu của báo giá của AD-58 (đưa vào khối bắt lỗi) và thêm guard SQLite cho báo giá đã đóng (`app/quotes.py`, `app/quote_models.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `{OLD_FP.group(1)}` ghi ở lượt {OLD_FP.group(2)} ngày {OLD_FP.group(3)}")
c.swap("| Fingerprint runtime |", f"{len(KEYS) - 1} fingerprint trong tệp khóa;", f"{len(KEYS) - 1} fingerprint trong tệp khóa lúc đó;")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 81 \(\d\d:\d\d\): mã phần một của AD-58 \(`4b4d231`\): [^;]+; 5 hàm phép thử đạt trên SQLite và PostgreSQL lab", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-200:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): review quản trị lần thứ {REVIEW_NO}, kiểm lại số của lưu trữ bằng script (0 sai), phép thử chèn đối thủ cho từng nhánh bắt lỗi của báo giá với hai sửa đổi (`{CODE}`), ba dòng lỗi thời của mục 0 sửa lại")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `{CODE}`) và làm trang của phần một cho đúng người nhận theo phiếu ở mục 8 (mẫu: `$W/tmp/r78.py` cho lượt chỉ có giao diện của một hạng mục đã mở, `$W/tmp/r64.py`): "
    f"(1) ở `app/static`: nhân viên (từ vai editor) thấy biểu giá, báo giá nháp, sửa, gửi, rút và thao tác lập SOW từ đơn hàng; người liên hệ của khách chỉ thấy báo giá đã gửi của khách mình, từ chối hoặc đặt hàng kèm digest và số đơn đặt hàng; đạt ở {T['screen'][0]} px, {T['screen'][1]} px và {T['screen'][2]} px, sáng và tối, bằng bàn phím, với hành trình Chromium (trong phép thử duyệt phải import fixture `client` của `tests/browser_c3_content_gate.py`; trước khi viết hành trình in tên truy cập của các điều khiển trong trang rồi viết kỳ vọng theo đó); "
    f"(2) tài liệu của phần theo cấu trúc của `{T['doc']}`, ghi mức L đã đạt và phần chưa làm; (3) hợp đồng và phụ lục: bổ sung phiếu ở trường 6, trường 8 và trường 10 trước khi viết mã (câu hỏi cho chủ dự án đã ghi ở dòng «Chờ chủ dự án» và ở trường 15; không tự quyết), rồi phép thử cháy trước, migration, API; "
    "(4) rà từng tiêu chí của trường 10, viết «Thách thức dành cho người phản biện», đóng ở mức L3 trong lab (phiếu sang lưu trữ phần E); mỗi lần đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason` trước khi chạy migrate của lab; commit tệp của hạng mục trước guard. "
    f"Quy định của review lần thứ {REVIEW_NO} từ lượt này: mỗi lượt thêm tối đa {T['field10']} ký tự ở trường 10 và {T['field11']} ký tự ở trường 11 của phiếu, con số để ở bảng số đo; trước khi viết «Chưa làm» đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    f"Không gọn trong một lượt thì dừng ở trạng thái nhất quán và để IN_PROGRESS. Sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ {REVIEW_NO}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, mã ở `app/quotes.py` và `tests/test_quotes.py`, trang gần nhất cùng dạng (`app/static/webhook-desk.js` và `tests/browser_webhooks.py`). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (ba|bốn|năm|sáu|bảy|tám|chín) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (ba|bốn|năm|sáu|bảy|tám|chín) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD and REST.count(MODEL_OLD) == 1, (bool(SCHEDOLD), REST.count(MODEL_OLD))
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace(MODEL_OLD, MODEL_NEW)
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Một phép thử chạy trên mã cũ mà đạt thì không phải bằng chứng của một lỗi: lượt {RUN} đọc định nghĩa trường của mô hình yêu cầu thì ghi với chủ dự án rằng ba route trả lỗi máy chủ hay 409 cho giá trị toàn dấu cách; phép thử viết ra đạt ngay trên mã cũ vì mô hình đã cắt khoảng trắng ở đầu cuối, nhận định được rút lại trong cùng lượt. Chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ, và trước khi viết «Chưa làm» ở phiếu hãy đối chiếu từng yêu cầu của trường 10 và trường 11 với tệp phép thử bằng lệnh. Lượt {RUN}.")
c.lesson(f"Bản phản chiếu của SQLite cho một trigger PostgreSQL phải được đối chiếu luật nào với luật ấy: trigger `quote_step` giữ «báo giá đã đóng không bị đổi lại» nhưng guard của SQLite thiếu luật đó, nên một lần từ chối tới sau trả 200 trên SQLite và 409 trên PostgreSQL cho tới khi phép thử chèn đối thủ của lượt {RUN} lộ ra. Khi viết «mỗi trigger có bản phản chiếu», liệt kê từng luật ở trường 9 của phiếu. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "red": RED, "lab": LAB, "mutations": MUTS, "fingerprint": FP12,
             "fingerprints_before": KEYS[-2][:12], "fingerprint_count": len(KEYS), "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
             "gap": GAP, "prev_release": PREV_RELEASE, "grown": GROWN, "appends": APPENDS, "files": sorted(FILES), "lines_read": LINES_READ, "review_facts": RV,
             "recheck": V["recheck"], "new_note": NEW_NOTE}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-82.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
