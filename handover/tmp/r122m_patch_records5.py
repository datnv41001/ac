# r122m_patch_records5.py — run 122 (main session): the closing and its tools learn what the arrival of 2026-12-17 brought.
#   1. The lab was REBUILT from empty (Docker Desktop's «Reset to factory defaults» of 16/12/2026 had wiped it): facts read from the
#      logs labrebuild-1-*; the «Lab» row, the checkpoint, a risk row of section 11 and the evidence copies say so.
#   2. The loop was STOPPED between the two locked runs (three arrivals with the environment error, then the stop state); the
#      schedule was enabled again and Docker ran: read from tmp/r122m-state.txt and tmp/r122m-resume-facts.json (the CronList
#      answer of this arrival); the gap of the lock crosses a day; «Lịch», the journal row, «Lượt trước», the checkpoint and a
#      second risk row say so; the assumption (the owner's re-enabling read as «continue») is written as an assumption.
#   3. 004_payments.sql ran first on a SCRATCH COPY; the lab arm was red twice there for two faults of the tests: read from the
#      scratch logs; said once in the journal row and in «Lượt trước», shortly in the lab texts.
#   4. The design's field 8 carried a typed date (16/12/2026): {DAY} now; the sheet tool substitutes it.
#   5. The rehearsal setup rehearses the real shape (lock on another day than the previous release; automation enabled 1, active)
#      and copies the real rebuild and scratch logs; the spot check checks the new sentences (seed 9) and the risk rows.
#   6. r122_fp.sh stamps «started» with the time the arm starts (it was stamped when the arm ended).
# Applied once (marker tmp/r122m-patch-5.marker); originals in tmp/r122m-original-before-patch5/.
# Usage: r122m_patch_records5.py
import re
from pathlib import Path

T = Path(__file__).resolve().parent
BEFORE = T / "r122m-original-before-patch5"
MARK = T / "r122m-patch-5.marker"
if MARK.exists():
    print("patch 5: already applied")
    raise SystemExit(0)
BEFORE.mkdir(exist_ok=True)
for saved in BEFORE.iterdir():  # a second run after a failure further down starts again from the originals of the files it had saved
    if not (T / saved.name).samefile(saved):
        (T / saved.name).write_bytes(saved.read_bytes())
done = []


def load(name):
    raw = (T / name).read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), ("\r\n" in raw)


def save(name, text, crlf):
    (T / name).write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    done.append(name)


def rep1(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:90])
    return text.replace(old, new)


def sub1(text, pattern, new):
    out, n = re.subn(pattern, lambda m: new, text, count=1, flags=re.S)
    assert n == 1, pattern[:90]
    return out


def after_line(text, anchor, block):
    """Insert a block after the one line that holds `anchor`."""
    assert text.count(anchor) == 1, (text.count(anchor), anchor[:80])
    i = text.index(anchor)
    j = text.index("\n", i) + 1
    return text[:j] + block + text[j:]


def before_line(text, anchor, block):
    """Insert a block before the one line that holds `anchor`."""
    assert text.count(anchor) == 1, (text.count(anchor), anchor[:80])
    i = text.rindex("\n", 0, text.index(anchor)) + 1
    return text[:i] + block + text[i:]


def original(name):
    if not (BEFORE / name).exists():
        (BEFORE / name).write_bytes((T / name).read_bytes())


def once(text, old, new):
    """A replacement that a second run of the script (after a failure further down) finds already made."""
    if old in text:
        return rep1(text, old, new)
    assert text.count(new) == 1, ("neither the old nor the new text stands once", new[:90])
    return text


# ================================================================== r122-design.md and r122_sheet.py
name = "r122-design.md"
original(name)
text, crlf = load(name)
text = once(text, "Bổ sung ở lượt 122 ({TIME} ngày 16/12/2026), trước khi viết mã, cho phần ba.",
            "Bổ sung ở lượt 122 ({TIME} ngày {DAY}), trước khi viết mã, cho phần ba.")
save(name, text, crlf)

name = "r122_sheet.py"
original(name)
text, crlf = load(name)
text = once(text, 'WDAY = datetime.now().strftime("%d/%m/%Y")\n',
            'WDAY = datetime.now().strftime("%d/%m/%Y")  # the day of the amendment: the design text of field 8 carries {DAY}\n')
text = once(text, 'AMEND8 = FIELDS["8"].replace("{TIME}", AT)\n', 'AMEND8 = FIELDS["8"].replace("{TIME}", AT).replace("{DAY}", WDAY)\n')
text = once(text, "order names. {TIME} in the text of field 8 is replaced by the write time read from the clock. The growth of fields 10",
            "order names. {TIME} and {DAY} in the text of field 8 are replaced by the write time and the day read from the clock (patch 5:\n"
            "the design had typed 16/12/2026; the sheet is written on another day). The growth of fields 10")
save(name, text, crlf)

# ================================================================== r122.py
name = "r122.py"
original(name)
text, crlf = load(name)

BLOCK_GAP = r'''# The lock of this run came a day after the previous release: the loop was stopped from 14:27 on 16/12/2026 (three arrivals with the
# same environment error) until the schedule was enabled again, so the gap is read across the days (up to three of them).
PREV_DAY = c.fact(prev_release_day=f"{PREVROW.group(1)[8:]}/{PREVROW.group(1)[5:7]}/{PREVROW.group(1)[:4]}")["prev_release_day"]
assert 0 <= GAP <= 60 * 24 * 3 and (PREV_DAY == DAY or GAP > 600), (GAP, PREV_DAY, DAY)
'''

BLOCK_STOP = r'''# --- the stop between the two runs and how it ended: read from the state file of the run, from the CronList answer saved at the head of
# --- this arrival (tmp/r122m-resume-facts.json) and from the Docker listing of the same moment. The arrivals without a lock are counted
# --- further down, where the notes of their tally lines are read.
STATE = (W / "tmp" / "r122m-state.txt").read_text(encoding="utf-8")
STOPM = re.search(r"STOP STATE SINCE (\d\d:\d\d) ON (\d{4})-(\d\d)-(\d\d)", STATE)
RESETM = re.search(r"at (\d\d:\d\d:\d\d) «Reset to factory defaults» wiped", STATE)
DOWNM = re.search(r"«backend shutdown after signal» at (\d\d:\d\d:\d\d)", STATE)
OLDM = re.search(r"runCount (\d+), lastRunAt (\d\d:\d\d) local on (\d\d)/(\d\d)", STATE)
assert STOPM and RESETM and DOWNM and OLDM, (bool(STOPM), bool(RESETM), bool(DOWNM), bool(OLDM))
RESUMEF = json.loads((W / "tmp" / "r122m-resume-facts.json").read_text(encoding="utf-8"))
LASTM = re.search(r"(\d{4})-(\d\d)-(\d\d) (\d\d:\d\d):\d\d \+0700", RESUMEF["last_run_at_local"])
assert LASTM and RESUMEF["enabled"] is True and RESUMEF["lifecycle_status"] == "active", RESUMEF
STOP_DAY = f"{STOPM.group(4)}/{STOPM.group(3)}/{STOPM.group(2)}"
RESUME_DAY = f"{LASTM.group(3)}/{LASTM.group(2)}/{LASTM.group(1)}"
STOPF = c.fact(stop_at=STOPM.group(1), stop_day=STOP_DAY, reset_at=RESETM.group(1), down_at=DOWNM.group(1), old_runs=int(OLDM.group(1)),
               old_last_run=f"{OLDM.group(2)} ngày {STOP_DAY}", runs=RESUMEF["run_count"], resume_day=RESUME_DAY, resume_at=LASTM.group(4),
               docker=RESUMEF["docker_server_version"], containers_before=RESUMEF["containers_before_the_rebuild"],
               enabled_now=int(RESUMEF["enabled"]), enabled_before=0)
STOP_AT, RESET_AT, DOWN_AT, RESUME_AT = STOPF["stop_at"], STOPF["reset_at"], STOPF["down_at"], STOPF["resume_at"]
RUN_COUNT, OLD_RUN_COUNT, OLD_LAST_RUN, DOCKER_VERSION = STOPF["runs"], STOPF["old_runs"], STOPF["old_last_run"], STOPF["docker"]
N_CONTAINERS = c.fact(containers=len([line for line in c.log("labrebuild-1-docker-ps.out").split("\n") if line.strip()]))["containers"]
assert N_CONTAINERS == STOPF["containers_before"] and RESUME_DAY != STOP_DAY and STOP_DAY == PREV_DAY, (N_CONTAINERS, RESUME_DAY, STOP_DAY, PREV_DAY)
'''

BLOCK_LAB = r'''# --- the lab of this run was REBUILT from empty before anything else: Docker Desktop's «Reset to factory defaults» had wiped it.
# --- Every fact is read from the logs of the rebuild and of the scratch copy (prefix labrebuild-1-, no run label on purpose: a closing
# --- scans AD-59h-*); nothing is typed.
RB = "labrebuild-1-"
RBSTART = re.search(r"tree ([0-9a-f]{7}) clean \| rebuild start (\d{4})-(\d\d)-(\d\d) (\d\d:\d\d:\d\d)", c.log(RB + "head.out"))
assert RBSTART and RBSTART.group(1) == PREV, c.log(RB + "head.out")
RBST = stamp_of(f"{RBSTART.group(2)}-{RBSTART.group(3)}-{RBSTART.group(4)}", RBSTART.group(5))
RBSTAMP = c.fact(rebuild_day=f"{RBSTART.group(4)}/{RBSTART.group(3)}/{RBSTART.group(2)}", rebuild_at=RBSTART.group(5)[:5])
REBUILD_DAY, REBUILD_AT = RBSTAMP["rebuild_day"], RBSTAMP["rebuild_at"]
RBPORT = int(re.search(r"PostgreSQL ready on 127\.0\.0\.1:(\d+), database amc_test_auto", c.log(RB + "up.out")).group(1))
RBFP = c.log(RB + "fp-check.out")
RBFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", RBFP).group(1)
assert "RESULT: APPROVED" in RBFP and RBFULL[:12] == FPOLDHEAD.group(1), RBFP[-200:]
assert "Migrations and releases are current." in c.log(RB + "migrate.out")
RBVER = [line for line in c.log(RB + "versions.out").strip().splitlines() if line.strip()]
RBREAD = re.search(r"read at (\d\d:\d\d):\d\d on (\d{4})-(\d\d)-(\d\d)", RBVER[0])
assert RBREAD and f"{RBREAD.group(4)}/{RBREAD.group(3)}/{RBREAD.group(2)}" == REBUILD_DAY, RBVER[0]
RBCORE = re.search(r"amc_schema_versions \[([\d, ]+)\] \((\d+) rows\)", RBVER[1])
assert RBCORE and [int(x) for x in RBCORE.group(1).split(", ")] == list(range(2, 28)), RBVER[1]
RBTABLES = int(re.search(r"public tables (\d+) \|", RBVER[2]).group(1))
RBLINES = {m.group(1): json.loads(m.group(2)) for m in (re.match(r"(\w+_versions) (\[.*\])$", line) for line in RBVER[2:]) if m}
assert RBLINES == {"billing_versions": [1, 2, 3], "commercial_versions": [1], "influence_versions": [1, 2, 3, 4, 5, 6, 7], "quote_versions": [1, 2, 3, 4],
                   "support_versions": [1, 2, 3], "webhook_versions": [1]}, RBLINES
c.fact(rebuild_read_at=RBREAD.group(1), rebuild_port=RBPORT, rebuild_rows=int(RBCORE.group(2)), rebuild_tables=RBTABLES, rebuild_lines=RBLINES,
       rebuild_core=list(range(2, 28)), postgres_image_tag=16, rebuild_fingerprint=RBFULL[:12])
# --- 004_payments.sql ran for the FIRST time on a scratch copy of the rebuilt lab, and the lab arm of the item's test files was red
# --- twice there before it was green: two faults of the tests, none of the migration or of the code (read from the logs)
SCRLOG = W / "logs" / (RB + "scratch-apply.out")
SCM = re.search(r"004 applied in one transaction and committed on the scratch copy: versions \[1, 2, 3, 4\] \| new tables \[(.*?)\] \| new functions (\d+)", c.log(SCRLOG.name))
assert SCM and "scratch copy created from the lab database: billing versions [1, 2, 3]" in c.log(RB + "scratch-create.out"), c.log(SCRLOG.name)
SC_TABLES = re.findall(r"'(billing_\w+)'", SCM.group(1))
assert SC_TABLES == ["billing_dunning_attempts", "billing_dunning_policies", "billing_payments", "billing_refunds"], SC_TABLES
SCST = datetime.fromtimestamp(SCRLOG.stat().st_mtime)
SCRATCH = c.fact(scratch_day=SCST.strftime("%d/%m/%Y"), scratch_at=SCST.strftime("%H:%M"), scratch_tables=SC_TABLES, scratch_funcs=int(SCM.group(2)))
assert RBST < SCST and SCRATCH["scratch_day"] == REBUILD_DAY, (RBST, SCST)
ARMS = []  # each arm on the scratch copy: passed, failed, the minute its log line was stamped (when the arm ENDED), the day
for n in (1, 2, 3):
    stext = (W / "tmp" / "r122-w0" / "logs" / f"{PREFIX}-scratch-{n}-lab-1.log").read_text(encoding="utf-8")
    first = stext.split("\n")[0]
    ended = re.search(r"started (\d\d:\d\d):\d\d on (\d{4})-(\d\d)-(\d\d)", first)
    line, seconds = summary_of(stext)
    failed = int((re.search(r"(\d+) failed", line) or re.search(r"(0) failed", "0 failed")).group(1))
    passed = int(re.search(r"(\d+) passed", line).group(1))
    assert ended and "on the SCRATCH copy" in first and f"pytest exit={1 if failed else 0}" in stext, (first, line)
    ARMS.append(c.fact(**{f"scratch_arm{n}": [passed, failed, ended.group(1), f"{ended.group(4)}/{ended.group(3)}/{ended.group(2)}"]})[f"scratch_arm{n}"])
c.fact(scratch_arms=ARMS)
assert [(a[0], a[1]) for a in ARMS] == [(79, 2), (80, 1), (81, 0)] and ARMS[2][0] == int(LV["passed"]), ARMS
assert all(a[3] == SCRATCH["scratch_day"] for a in ARMS) and SCST.strftime("%H:%M") < ARMS[0][2] < ARMS[1][2] < ARMS[2][2], ARMS  # the stamps are HH:MM strings
'''

BLOCK_MIGRATED = r'''MIGRATED = ((f"migration `004_payments.sql` chạy lần đầu lúc {SCRATCH['scratch_at']} ngày {SCRATCH['scratch_day']} trên bản sao nháp của lab (`amc_test_r122_scratch`), "
             f"rồi áp lên lab ở lượt tập dượt trước khóa ({REHDT.strftime('%H:%M')} ngày {REHDT.strftime('%d/%m/%Y')}, trên bản sao có bản ghi khóa riêng), "
             f"nên lệnh migrate dưới khóa thấy hiện hành và không áp gì thêm; lab trả `{LABVER}`")
            if REHDT is not None else
            f"migration `004_payments.sql` chạy lần đầu lúc {SCRATCH['scratch_at']} ngày {SCRATCH['scratch_day']} trên bản sao nháp của lab (`amc_test_r122_scratch`), "
            f"rồi áp lên lab ở lượt tập dượt trước khóa trên bản sao, nên lệnh migrate dưới khóa thấy hiện hành")
'''

BLOCK_REBUILD_NOTE = r'''REBUILD_NOTE = (f"Lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY} sau khi Docker Desktop bị «Reset to factory defaults» lúc {RESET_AT} ngày {STOP_DAY} xóa mọi image, container và volume của Docker trên máy (không do vòng lặp; {N_CONTAINERS} container còn lại lúc kiểm trước khi dựng lại): "
                f"`auto_lab.py up` tạo lại `amc-auto-pg` từ `postgres:16-alpine` (tải lại; PostgreSQL sẵn sàng trên loopback ở cổng {RBPORT}), fingerprint của cây `{PREV}` (`{RBFULL[:12]}`) APPROVED trước khi migrate, `migrate` áp cả chuỗi lên cơ sở dữ liệu trống và kết thúc «Migrations and releases are current.»; "
                f"đọc bằng lệnh lúc {RBREAD.group(1)}: lõi 2 đến 27 ({RBCORE.group(2)} dòng), thanh toán [1, 2, 3], thương mại [1], PR & Influence [1 đến 7], support desk [1, 2, 3], bộ nhận webhook [1], báo giá [1, 2, 3, 4], {RBTABLES} bảng ở lược đồ public (`$W/logs/labrebuild-1-versions.out`); bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại. ")
c.swap("| Lab |", "| Lab | Đo ở lượt 13:58 ngày 15/12/2026: `amc-auto-pg` đang chạy trên loopback", f"| Lab | {REBUILD_NOTE}Đo ở lượt 13:58 ngày 15/12/2026: `amc-auto-pg` đang chạy trên loopback")
'''

BLOCK_NOTES = r'''# the arrivals without a lock since the last closing: the three that ended with the environment error and the ones of the stop state (their notes say which)
STOPCAUSE = (W / "tmp" / "r122-lockless-cause-stop.txt").read_text(encoding="utf-8").strip()
STOPTIMES = sorted(note["tally"] for note in NOTES if note["cause"] == STOPCAUSE)
ERRTIMES = sorted(note["tally"] for note in NOTES if note["cause"] != STOPCAUSE)
N_STOPF = c.fact(stop_arrivals=len(STOPTIMES), error_arrivals=len(ERRTIMES))
N_STOP, N_ERR = N_STOPF["stop_arrivals"], N_STOPF["error_arrivals"]
assert N_STOP + N_ERR == TALLY_DELTA and N_ERR == 3 and N_STOP > 0, (N_STOP, N_ERR, TALLY_DELTA)
assert all(t[:10] == f"{STOPM.group(2)}-{STOPM.group(3)}-{STOPM.group(4)}" for t in STOPTIMES + ERRTIMES), STOPTIMES + ERRTIMES
FIRST_STOP, LAST_STOP = STOPTIMES[0][11:16], STOPTIMES[-1][11:16]
SCRATCH_NOTE = (f"trên bản sao nháp đó `004_payments.sql` tạo {len(SC_TABLES)} bảng (`{'`, `'.join(SC_TABLES)}`) và {SCRATCH['scratch_funcs']} hàm mới; "
                f"nhánh lab của năm tệp phép thử trên bản sao nháp đỏ hai lần rồi xanh ({ARMS[0][0]} đạt {ARMS[0][1]} lỗi, xong lúc {ARMS[0][2]}; {ARMS[1][0]} đạt {ARMS[1][1]} lỗi, xong lúc {ARMS[1][2]}; "
                f"{ARMS[2][0]} đạt, xong lúc {ARMS[2][2]} ngày {ARMS[2][3]}) vì hai lỗi của phép thử, không phải của migration hay của mã: "
                "`tests/test_billing.py` ghim số chính sách dòng của bốn bảng là 10 trong khi `004` thêm đúng hai chính sách của chủ bảng trên `subscriptions` (đọc và thay đổi, đúng thiết kế), "
                "và phép thử «luật đã chuyển xuống cơ sở dữ liệu» ghi thẳng `active` sang `unpaid` để chứng minh sự từ chối sau khi chính nó tạo một lần thanh toán thất bại đưa thuê bao sang `past_due`, từ đó sang `unpaid` là một bước hợp lệ; "
                "sửa ở hai tệp phép thử (số 12 kèm danh sách năm chính sách của `subscriptions`; phép ghi `active` sang `unpaid` đọc lúc thuê bao còn `active`, kèm phép đối chứng `past_due` sang `ended` bị từ chối), mã và migration không đổi. ")
c.fact(old_policy_pin=10, new_policy_pin=12, policies_of_subscriptions=5, scratch_note=SCRATCH_NOTE)
RESUME_NOTE = (f"Giữa hai lượt có khóa vòng lặp dừng từ {STOP_AT} ngày {STOP_DAY} vì {N_ERR} lượt liên tiếp cùng lỗi môi trường (Docker Desktop hỏng: backend ngừng từ {DOWN_AT} ngày {STOP_DAY}, rồi «Reset to factory defaults» lúc {RESET_AT} cùng ngày xóa mọi image, container và volume của Docker trên máy, lab AMC kể cả; không do vòng lặp): "
               f"`CronPauseSelf` trả `paused:false` vì lịch đã tạm dừng từ trước (`enabled` {STOPF['enabled_before']}, {OLD_RUN_COUNT} lần chạy, lần cuối lúc {OLD_LAST_RUN}), nên {N_STOP} lượt đến từ {FIRST_STOP} đến {LAST_STOP} ngày {STOP_DAY} không lấy khóa, không sửa sổ, không phát triển và dòng «Trạng thái lịch» của sổ không đổi; "
               f"lịch được bật lại và Docker chạy lại (engine {DOCKER_VERSION}, {N_CONTAINERS} container) trước lượt này: `CronList` lúc đầu lượt báo `enabled` {EN}, trạng thái `{STATUS}`, {RUN_COUNT} lần chạy, lần gần nhất lúc {RESUME_AT} ngày {RESUME_DAY}; "
               f"vòng lặp đọc việc chủ dự án khắc phục Docker và bật lại lịch là lời tiếp tục, vì không có lời nhắn «tiếp tục» riêng — giả định ghi ở đây. "
               f"Lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY} trước mọi việc khác (ghi ở «Lab»); {SCRATCH_NOTE}"
               f"Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại. ")
c.fact(resume_note=RESUME_NOTE)
'''

BLOCK_SCHEDULE_TIE = 'assert (EN, STATUS) == (STOPF["enabled_now"], RESUMEF["lifecycle_status"]) and (EN_BEFORE, PREV_STATUS) == (STOPF["enabled_before"], "paused") and not SAME, (EN, STATUS, EN_BEFORE, PREV_STATUS, SAME)  # patch 5: the schedule was enabled again between the two runs\n'

BLOCK_GAPNOTE = r'''if PREV_DAY != DAY:  # the lock came on another day than the previous release: the row says the gap in a sentence of its own
    GAPNOTE = (f" Khoảng cách {GAP} phút từ lúc lượt {values[0]} nhả khóa ngày {PREV_DAY} đến lúc lượt {RUN} lấy khóa đi qua lần dừng của vòng lặp "
               f"(từ {STOP_AT} ngày {STOP_DAY} đến {RESUME_AT} ngày {RESUME_DAY}; ghi ở «Lượt trước»).")
    c.swap("| Lịch |", f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED}).", f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED}).{GAPNOTE}")
'''

BLOCK_RISKS = r'''RISK_RESET = (f"| Docker Desktop bị «Reset to factory defaults» lúc {RESET_AT} ngày {STOP_DAY} (không do vòng lặp; backend của nó đã ngừng từ {DOWN_AT} cùng ngày): mọi image, container và volume của Docker trên máy bị xóa, lab AMC kể cả; "
              f"{N_ERR} lượt làm việc liên tiếp của lượt {RUN} kết thúc không có khóa vì cùng lỗi môi trường và vòng lặp dừng từ {STOP_AT} ngày {STOP_DAY} đến {RESUME_AT} ngày {RESUME_DAY} "
              f"| Lab mất dữ liệu hành trình (dựng lại từ rỗng được); các dự án khác trên máy mất container và volume của họ; vòng lặp mất hơn một ngày "
              f"| Chủ dự án (không dùng lại nút reset; sao lưu volume của các dự án khác) | Đã xử lý một phần: lab dựng lại lúc {REBUILD_AT} ngày {REBUILD_DAY}, các dòng ở đúng phiên bản cuối; bộ PostgreSQL đầy đủ chưa chạy lại trên lab mới |")
RISK_STOP = (f"| `CronPauseSelf` trả `paused:false` khi lịch đã tạm dừng từ trước mà lời gọi vẫn đến liên tục ({N_STOP} lượt không có khóa từ {FIRST_STOP} đến {LAST_STOP} ngày {STOP_DAY}, gần như mỗi phút): vòng lặp không tự dừng được các lượt và không ghi được dòng «YÊU CẦU DỪNG» vào sổ khi không có khóa, còn mỗi lần đến buộc phiên đọc lại toàn bộ lịch sử "
             f"| Chi phí phiên tăng theo số lần đến; trạng thái dừng chỉ nằm ở nhật ký đếm và các ghi chú cho lần chốt sau "
             f"| Chủ dự án (dừng phiên hoặc lịch trong ứng dụng) | Đã xử lý ở lượt {RUN}: các lượt được đếm ở `$W/logs/run-tally.log` và gộp vào bộ đếm «không có khóa»; lịch được bật lại lúc {RESUME_AT} ngày {RESUME_DAY} |")
assert cells(RISK_RESET) == cells(RISK_STOP) == 4, (cells(RISK_RESET), cells(RISK_STOP))
r0 = c._line("| Rủi ro | Ảnh hưởng | Chủ quyết định | Trạng thái |")
rb_ = c._line("Blocker: việc đang không tiến được.")
rlast = max(i for i in range(r0, rb_) if c.rows[i].startswith("| ") and not c.rows[i].startswith("|---"))
assert c.rows[rlast].startswith("| Lượt 96 (AD-60, ghi lúc 17:17 ngày 14/12/2026): route gán người phụ trách"), c.rows[rlast][:90]
c.rows[rlast + 1:rlast + 1] = [RISK_RESET, RISK_STOP]  # two risk rows at the end of the risk table of section 11
c.fact(risk_rows_added=2)
c.counters(*NEW_COUNTERS, review_note)
'''

BLOCK_CP_RULE = r'''CP_LAB_RULE = (f"nếu máy khởi động lại nữa, hoặc Docker Desktop bị reset, cài lại hay mất lab (như ngày {STOP_DAY}), thì đầu lượt phải `up`, kiểm fingerprint APPROVED, rồi `migrate`, "
              f"và đọc phiên bản các dòng bằng lệnh trước khi dùng lab (lần này lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY}); bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại, "
              "chia một lượt đo sau khi phần ba xong.")
'''

BLOCK_RUNNEW_OLD = '          f"migration `004_payments.sql` `[1, 2, 3, 4]`). ")\n'
BLOCK_RUNNEW_NEW = '          f"migration `004_payments.sql` `[1, 2, 3, 4]`; lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY} sau lần reset Docker Desktop ngày {STOP_DAY}, các dòng ở đúng phiên bản cuối, đọc bằng lệnh trước khi dùng). ")\n'

LESSON_OLD = "đọc đối chiếu hai trường của phiếu bằng lệnh trước khi viết hàm trạng thái. Lượt {RUN}.\")"
LESSON_NEW = ("đọc đối chiếu hai trường của phiếu bằng lệnh trước khi viết hàm trạng thái. Bài học thứ hai của lượt, trả giá bằng hai lần đỏ của nhánh lab trên bản sao nháp: "
              "một phép thử chỉ chạy trên PostgreSQL, lần đầu chạy, có thể sai thứ tự ở chính phép thử — phép thử tạo một lần thanh toán thất bại làm thuê bao `past_due`, rồi ghi thẳng `active` sang `unpaid` để chứng minh sự từ chối, "
              "trong khi `past_due` sang `unpaid` là một bước hợp lệ — nên trước khi khẳng định một sự từ chối, đọc trạng thái thật bằng lệnh và đặt phép đối chứng dương cạnh nó; "
              "và một số ghim về chính sách dòng phải ghim kèm danh sách chính sách, vì migration thêm chính sách của chủ bảng là đúng thiết kế nhưng làm số đếm lệch. Lượt {RUN}.\")")

FACTS_OLD = '         "lab": {"rehearsal_migrate_at": (REHDT.strftime("%H:%M") if REHDT else None), "version_after_migrate": LABVER}}\n'
FACTS_NEW = r'''         "lab": {"rehearsal_migrate_at": (REHDT.strftime("%H:%M") if REHDT else None), "rehearsal_migrate_day": (REHDT.strftime("%d/%m/%Y") if REHDT else None),
                 "version_after_migrate": LABVER, "rebuild_day": REBUILD_DAY, "rebuild_at": REBUILD_AT, "rebuild_port": RBPORT, "rebuild_tables": RBTABLES,
                 "rebuild_rows": int(RBCORE.group(2)), "rebuild_lines": RBLINES, "rebuild_read_at": RBREAD.group(1), "rebuild_fingerprint": RBFULL[:12],
                 "scratch_day": SCRATCH["scratch_day"], "scratch_at": SCRATCH["scratch_at"], "scratch_tables": SC_TABLES, "scratch_funcs": SCRATCH["scratch_funcs"], "scratch_arms": ARMS},
         "stop": {"at": STOP_AT, "day": STOP_DAY, "resume_at": RESUME_AT, "resume_day": RESUME_DAY, "reset_at": RESET_AT, "down_at": DOWN_AT, "runs": RUN_COUNT,
                  "old_runs": OLD_RUN_COUNT, "old_last_run_at": OLD_LAST_RUN, "docker": DOCKER_VERSION, "containers_before": N_CONTAINERS,
                  "error_arrivals": N_ERR, "stop_arrivals": N_STOP, "first_stop_at": FIRST_STOP, "last_stop_at": LAST_STOP, "cronlist": RESUMEF,
                  "assumption": "the schedule enabled again and Docker repaired are read as the owner's «continue»; no message said «tiếp tục»"},
         "risk_rows_added": 2}
'''

text = rep1(text, "from run_close import Closing, NUMBER, cells, git, words_to_number  # noqa: E402\n",
            "from run_close import Closing, NUMBER, cells, git, words_to_number  # noqa: E402\nfrom run_docs_lib import summary_of  # noqa: E402\n")
text = rep1(text, "assert 0 <= GAP <= 600, GAP\n", BLOCK_GAP)
text = after_line(text, 'CHECKED_DAY = c.fact(checked_day=datetime.fromtimestamp(AUTOSTAT.st_mtime).strftime("%d/%m/%Y"))["checked_day"]', BLOCK_STOP)
text = rep1(text, 'REHLOGS = sorted((W / "tmp" / "r122-w0" / "logs").glob(f"{PREFIX}-rehearsal-*-lab-migrate.out"))', BLOCK_LAB + 'REHLOGS = sorted((W / "tmp" / "r122-w0" / "logs").glob(f"{PREFIX}-rehearsal-*-lab-migrate.out"))')
text = after_line(text, "REHDT = datetime.fromtimestamp(REHLOGS[-1].stat().st_mtime) if REHLOGS else None",
                  'assert REHDT is None or SCST < REHDT < stamp_of(LOCKFULL.group(2), LOCKFULL.group(3)), (SCST, REHDT)  # scratch copy, then the lab, then the lock\n')
text = sub1(text, r'MIGRATED = \(\(f"migration `004_payments\.sql` áp lên lab lần đầu ở lượt tập dượt trước khóa.*?thấy hiện hành"\)\n', BLOCK_MIGRATED)
text = after_line(text, 'c.swap("| Lab |", LABOLD, f"dòng thanh toán ở mức 4 ({MIGRATED})")', BLOCK_REBUILD_NOTE)
text = after_line(text, "assert NEW_COUNTERS == [122, 120, 2, 27 + TALLY_DELTA, 7, 23], NEW_COUNTERS", BLOCK_NOTES)
text = after_line(text, "assert STATUS in STREAK_OF and PREV_STATUS in STREAK_OF, (STATUS, PREV_STATUS)", BLOCK_SCHEDULE_TIE)
text = after_line(text, '    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")', BLOCK_GAPNOTE)
text = rep1(text, "c.counters(*NEW_COUNTERS, review_note)\n", BLOCK_RISKS)
text = rep1(text, "    + LOCKLESS_NOTE\n    + (f\"Bộ mặc định trên cây sạch `{CODE}`:", "    + LOCKLESS_NOTE + RESUME_NOTE\n    + (f\"Bộ mặc định trên cây sạch `{CODE}`:")
text = rep1(text, "    + LOCKLESS_NOTE\n    + READNOTE\n", "    + LOCKLESS_NOTE + RESUME_NOTE\n    + READNOTE\n")
text = before_line(text, 'RUNNEW = (f"Lượt {RUN} bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã', BLOCK_CP_RULE)
text = rep1(text, BLOCK_RUNNEW_OLD, BLOCK_RUNNEW_NEW)
text = rep1(text, '        ("của thanh toán ở mức 3", "của thanh toán ở mức 4"),  # the migrate of this run brings the billing line of the lab to version 4\n',
            '        ("của thanh toán ở mức 3", "của thanh toán ở mức 4"),  # the migrate of this run brings the billing line of the lab to version 4\n'
            '        ("nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`.", CP_LAB_RULE),  # patch 5: the lab was rebuilt from empty in this run\n')
text = rep1(text, LESSON_OLD, LESSON_NEW)
text = rep1(text, FACTS_OLD, FACTS_NEW)
text = rep1(text, "AD-59 stays IN_PROGRESS (the page of part three, the `except` mutations of part three and the fixed acceptance\njourney of part three are still owed).",
            "`AD-59` stays IN_PROGRESS (the page of part three, the `except` mutations of part three and the fixed acceptance\njourney of part three are still owed). Patch 5 (17/12/2026): the lab was rebuilt from empty before this run and the loop had been\nstopped between the two locked runs; both are read from files and written into the «Lab» row, «Lịch», «Lượt trước», the journal, the\ncheckpoint and two risk rows of section 11; the lab arm was red twice on a scratch copy for two faults of the tests (said once).")
assert "đọc đối chí" not in text and "đọc đối chiếu hai trường" in text
compile(text, name, "exec")
save(name, text, crlf)

# ================================================================== r122_fp.sh: «started» is the start of the arm
name = "r122_fp.sh"
original(name)
text, crlf = load(name)
text = rep1(text, r'''FIRST="tree $(git rev-parse --short HEAD)+part3 uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part three, targeted tests on SQLite, AMC_TEST_PG unset, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r122-sqlite-1-body.log" 2>&1; PX=$?
''', r'''T0="$(date '+%H:%M:%S')"; D0="$(date '+%Y-%m-%d')"  # patch 5: the start of the arm (the line used to be stamped when the arm had ended)
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r122-sqlite-1-body.log" 2>&1; PX=$?
FIRST="tree $(git rev-parse --short HEAD)+part3 uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part three, targeted tests on SQLite, AMC_TEST_PG unset, started $T0 on $D0"
''')
text = rep1(text, r'''FIRST="tree $(git rev-parse --short HEAD)+part3 uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part three, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r122-lab-1-body.log" 2>&1
LX=$?
''', r'''T1="$(date '+%H:%M:%S')"; D1="$(date '+%Y-%m-%d')"  # the start of the lab arm
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r122-lab-1-body.log" 2>&1
LX=$?
FIRST="tree $(git rev-parse --short HEAD)+part3 uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 part three, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $T1 on $D1"
''')
save(name, text, crlf)

# ================================================================== r122_rehearse_setup.py
name = "r122_rehearse_setup.py"
original(name)
text, crlf = load(name)
text = rep1(text, '''# 4. the fictitious logs of this run (the lock starts after run 121 released at RELEASE and within the six-hour window)
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
LOCK_S = max(sec(RELEASE) + 3 * 60, min(sec(NOW.strftime("%H:%M:%S")) - 120, sec(RELEASE) + 55 * 60))
if LOCK_S >= 24 * 3600:  # the lock may fall after midnight: keep the same day for the rehearsal labels
    LOCK_S = sec(RELEASE) + 8 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
gap = (LOCK_S - sec(RELEASE)) // 60
assert 0 < gap <= 600, gap
''', '''# 4. the fictitious logs of this run. Patch 5: the real lock of run 122 came on the day AFTER the release of run 121 (the loop was
#    stopped between the two), so the rehearsal puts its lock two minutes ago on TODAY and reads the gap across the days.
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
LOCK_S = max(sec(RELEASE) + 3 * 60, sec(NOW.strftime("%H:%M:%S")) - 120)
if LOCK_S >= 24 * 3600:  # the lock may fall after midnight: keep the same day for the rehearsal labels
    LOCK_S = sec(RELEASE) + 8 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
gap = 24 * 60 + (LOCK_S - sec(RELEASE)) // 60  # the release of run 121 was on 16/12/2026, the lock of this rehearsal is on TODAY
assert 0 < gap <= 60 * 24 * 3, gap
''')
text = rep1(text, '''        "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 0 | status: paused\\n"
        "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\\nIDENTICAL\\n(rehearsal placeholder log: the real run writes its own output)\\n",
        encoding="utf-8", newline="\\n")
    out.append("automation log: placeholder with `enabled: 0 | status: paused` (the state the schedule stands in; the real file was not there yet)")
''', '''        "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\\n"
        "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\\nIDENTICAL\\n(rehearsal placeholder log: the real run writes its own output)\\n",
        encoding="utf-8", newline="\\n")
    out.append("automation log: placeholder with `enabled: 1 | status: active` (the state CronList answered at the head of the arrival of 17/12/2026; the real file was not there yet)")
''')
text = rep1(text, '''for name in ("r122-design.md", "r122-item-files.txt", "r122-item-tests.txt", "r122-fp-reason.txt", "r122-ledger-w.txt"):''',
            '''for name in ("r122-design.md", "r122-item-files.txt", "r122-item-tests.txt", "r122-fp-reason.txt", "r122-ledger-w.txt",
             "r122m-state.txt", "r122m-resume-facts.json", "r122-lockless-cause-stop.txt"):  # patch 5: the stop, the resume and the cause of the stop-state arrivals''')
text = rep1(text, '''    for path in sorted(REHSRC.glob(f"{LB}-rehearsal-*")):
        shutil.copyfile(path, WS / "tmp" / "r122-w0" / "logs" / path.name)
    out.append(f"pre-lock rehearsal logs copied: {len(list(REHSRC.glob(f'{LB}-rehearsal-*')))}")
''', '''    for path in sorted(REHSRC.glob(f"{LB}-rehearsal-*")):
        shutil.copy2(path, WS / "tmp" / "r122-w0" / "logs" / path.name)  # copy2: the closing reads the moment of the migrate from the file time
    out.append(f"pre-lock rehearsal logs copied: {len(list(REHSRC.glob(f'{LB}-rehearsal-*')))}")
    # patch 5: the arms on the scratch copy (the lab branch was red twice there for two faults of the tests, then green), with their file times
    for path in sorted(REHSRC.glob(f"{LB}-scratch-*")):
        shutil.copy2(path, WS / "tmp" / "r122-w0" / "logs" / path.name)
    out.append(f"scratch-arm logs copied: {len(list(REHSRC.glob(f'{LB}-scratch-*')))}")
# patch 5: the rebuild of the lab (no run-label prefix on purpose) with its file times; the closing reads the rebuild from these files
for path in sorted(LOGS.glob("labrebuild-1-*")):
    if path.name != "labrebuild-1-status.out":  # the one step of the rebuild script that failed on a flag (status takes no --env-file); its redo is status2
        shutil.copy2(path, WS / "logs" / path.name)
out.append(f"lab-rebuild logs copied: {len(list(LOGS.glob('labrebuild-1-*')))}")
''')
text = rep1(text, "when it exists, else a placeholder with `enabled: 0 | status: paused` as the schedule stands —, the targeted log of the lab",
            "when it exists, else a placeholder with `enabled: 1 | status: active` as CronList answered on 17/12/2026 —, the targeted log of the lab")
compile(text, name, "exec")
save(name, text, crlf)

# ================================================================== r122_spotcheck.py
name = "r122_spotcheck.py"
original(name)
text, crlf = load(name)
text = rep1(text, "faults in memory first, ONE per run (--seed=1 … 8: a counter, the item hash in «Hạng mục đang làm», a doubled not-made list, a",
            "faults in memory first, ONE per run (--seed=1 … 9: a counter, the item hash in «Hạng mục đang làm», a doubled not-made list, a")
text = rep1(text, "a lost erratum row) and at least one check", "a lost erratum row, a lost lab-rebuild sentence) and at least one check")
text = rep1(text, 'FP_LINE = row(LED_LINES, "| Fingerprint runtime |")\n', 'FP_LINE = row(LED_LINES, "| Fingerprint runtime |")\nLAB_LINE = row(LED_LINES, "| Lab |")\n')
text = rep1(text, '''    8: lambda l, a: (l, "\\n".join(r for r in a.split("\\n") if not r.startswith(ERRATUM_ANCHOR))),
}
''', '''    8: lambda l, a: (l, "\\n".join(r for r in a.split("\\n") if not r.startswith(ERRATUM_ANCHOR))),
    9: lambda l, a: ("\\n".join((LAB_LINE.replace("Lab dựng lại từ rỗng lúc", "Lab dựng lại lúc (seed 9) ", 1) if r == LAB_LINE else r) for r in l.split("\\n")), a),
}
''')
text = rep1(text, '''               "8": lambda: sum(1 for r in arc.split("\\n") if r.startswith(ERRATUM_ANCHOR)) == 1}[str(SEED)]()
''', '''               "8": lambda: sum(1 for r in arc.split("\\n") if r.startswith(ERRATUM_ANCHOR)) == 1,
               "9": lambda: f"Lab dựng lại từ rỗng lúc {facts['lab']['rebuild_at']} ngày {facts['lab']['rebuild_day']}" in LAB_LINE}[str(SEED)]()
''')
text = rep1(text, '''check(f"the lab row of the ledger names level 4 with the sentence about the pre-lock rehearsal, and «Lượt trước» says the same",
      "dòng thanh toán ở mức 4" in row(led_lines, "| Lab |") and "trước khóa" in row(led_lines, "| Lab |")
      and ("áp lên lab lần đầu ở lượt tập dượt trước khóa" in prev_row or "đã áp lên lab ở lượt tập dượt trước khóa" in prev_row))
''', '''LB_, ST_ = facts["lab"], facts["stop"]
check("the lab row of the ledger names level 4 with the sentence about the pre-lock rehearsal and the rebuild from empty (seed 9 drops its words), and «Lượt trước» says the same and names the scratch copy and the stop",
      "dòng thanh toán ở mức 4" in LAB_LINE and "trước khóa" in LAB_LINE
      and f"Lab dựng lại từ rỗng lúc {LB_['rebuild_at']} ngày {LB_['rebuild_day']}" in LAB_LINE and "`$W/logs/labrebuild-1-versions.out`" in LAB_LINE
      and f"«Reset to factory defaults» lúc {ST_['reset_at']} ngày {ST_['day']}" in LAB_LINE and "bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại" in LAB_LINE
      and "áp lên lab ở lượt tập dượt trước khóa" in prev_row and "trên bản sao nháp của lab (`amc_test_r122_scratch`)" in prev_row
      and f"vòng lặp dừng từ {ST_['at']} ngày {ST_['day']}" in prev_row and f"đến {ST_['resume_at']} ngày {ST_['resume_day']}" in prev_row
      and f"{ST_['error_arrivals']} lượt liên tiếp cùng lỗi môi trường" in prev_row and f"{ST_['stop_arrivals']} lượt đến từ {ST_['first_stop_at']} đến {ST_['last_stop_at']}" in prev_row
      and "giả định ghi ở đây" in prev_row and prev_row.count("Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại") == 1)
check("section 11 gains the two risk rows of this run: the Docker Desktop reset (with the lab rebuilt) and the lockless arrivals of the stop state",
      sum(1 for r in led.split("\\n") if r.startswith(f"| Docker Desktop bị «Reset to factory defaults» lúc {ST_['reset_at']} ngày {ST_['day']}")) == 1
      and sum(1 for r in led.split("\\n") if r.startswith("| `CronPauseSelf` trả `paused:false`")) == 1
      and all(cells(r) == 4 for r in led.split("\\n") if r.startswith(("| Docker Desktop bị «Reset to factory defaults»", "| `CronPauseSelf` trả `paused:false`"))))
check("«Lịch» says that the gap of this run crosses a day (the stop of the loop) in a sentence of its own",
      f"Khoảng cách {facts['gap']} phút từ lúc lượt 121 nhả khóa ngày 16/12/2026 đến lúc lượt 122 lấy khóa đi qua lần dừng của vòng lặp" in lich
      and f"từ {ST_['at']} ngày {ST_['day']} đến {ST_['resume_at']} ngày {ST_['resume_day']}" in lich)
''')
text = rep1(text, '''      and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp)
''', '''      and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp
      and f"lab dựng lại từ rỗng lúc {LB_['rebuild_at']} ngày {LB_['rebuild_day']} sau lần reset Docker Desktop ngày {ST_['day']}" in cp
      and "thì đầu lượt phải `up`, kiểm fingerprint APPROVED, rồi `migrate`" in cp and "bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại, chia một lượt đo" in cp)
''')
compile(text, name, "exec")
save(name, text, crlf)

# ================================================================== r122m_post.py and r122m_rehrun.sh: seed 9
name = "r122m_post.py"
original(name)
text, crlf = load(name)
text = rep1(text, "for seed in range(1, 9):", "for seed in range(1, 10):  # patch 5: seed 9 drops the words of the lab-rebuild sentence")
text = rep1(text, "token scan, spot check, its eight seeds,", "token scan, spot check, its nine seeds,")
save(name, text, crlf)
name = "r122m_rehrun.sh"
original(name)
text, crlf = load(name)
text = rep1(text, "for s in 1 2 3 4 5 6 7 8; do", "for s in 1 2 3 4 5 6 7 8 9; do")
save(name, text, crlf)

# ================================================================== r122_messages.py
name = "r122_messages.py"
original(name)
text, crlf = load(name)
text = rep1(text, 'A = F["agents"]\n', 'A = F["agents"]\nST, LB = F["stop"], F["lab"]\n')
text = rep1(text, '''        f"The lock was taken {F['gap']} minutes after run 121 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
''', '''        f"The lock was taken {F['gap']} minutes after run 121 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"Between the two locked runs the loop was stopped from {ST['at']} on {ST['day']} ({ST['error_arrivals']} arrivals with the same environment error: Docker Desktop broken, "
        f"its lab wiped by a factory reset at {ST['reset_at']} on {ST['day']}; {ST['stop_arrivals']} further arrivals took no lock while the schedule was paused, CronPauseSelf answering paused:false) "
        f"until the schedule was enabled again and Docker ran (engine {ST['docker']}) at {ST['resume_at']} on {ST['resume_day']}: read as the owner's continue, said as an assumption in the ledger. "
        f"The lab was rebuilt from empty at {LB['rebuild_at']} on {LB['rebuild_day']} (up, fingerprint APPROVED, the whole chain migrated on an empty database, every line read by command); "
        f"004_payments.sql ran first on a scratch copy of it ({LB['scratch_at']}, the lab arm red twice for two faults of the tests, then {LB['scratch_arms'][-1][0]} passed) and the pre-lock rehearsal applied it to the lab. "
''')
compile(text, name, "exec")
save(name, text, crlf)

# ================================================================== r122_evidence.py
name = "r122_evidence.py"
original(name)
text, crlf = load(name)
text = rep1(text, '''    "lab-version-before-lock-122.txt": "AD-59h-labver-before-lock.out", "lab-version-after-migrate-122.txt": "AD-59h-labver-after-migrate.out",
}
''', '''    "lab-version-before-lock-122.txt": "AD-59h-labver-before-lock.out", "lab-version-after-migrate-122.txt": "AD-59h-labver-after-migrate.out",
    # patch 5: the rebuild of the lab from empty (logs without a run label) and the scratch copy
    "lab-rebuild-122-head.log": "labrebuild-1-head.out", "lab-rebuild-122-up.log": "labrebuild-1-up.out", "lab-rebuild-122-fingerprint-check.log": "labrebuild-1-fp-check.out",
    "lab-rebuild-122-migrate.log": "labrebuild-1-migrate.out", "lab-rebuild-122-versions.log": "labrebuild-1-versions.out", "lab-rebuild-122-status.log": "labrebuild-1-status2.out",
    "lab-rebuild-122-scratch-create.log": "labrebuild-1-scratch-create.out", "lab-rebuild-122-scratch-apply.log": "labrebuild-1-scratch-apply.out",
}
''')
text = rep1(text, '''if not REH:
    copied.append("skip pre-lock rehearsal logs (absent)")
''', '''if not REH:
    copied.append("skip pre-lock rehearsal logs (absent)")
SCR = sorted(REHDIR.glob("AD-59h-scratch-*")) if REHDIR.exists() else []  # patch 5: the arms on the scratch copy (red twice, then green)
for path in SCR:
    if re.search(r"\\d+ failed", text(path)):  # a red arm prints its traceback with the account dicts of the fixtures: that log stays under $W/tmp
        copied.append(f"skip scratch-arm-122-{path.name.replace('AD-59h-scratch-', '')} (a red arm; its log stays in $W/tmp)")
    else:
        copied.append(put("scratch-arm-122-" + path.name.replace("AD-59h-scratch-", ""), path))
if not SCR:
    copied.append("skip scratch-arm logs (absent)")
''')
text = rep1(text, 'T_, S_, F2, A = facts["tests"], facts["sheet"], facts["fingerprint"], facts["agents"]\n',
            'T_, S_, F2, A = facts["tests"], facts["sheet"], facts["fingerprint"], facts["agents"]\nST, LB_, ARMS = facts["stop"], facts["lab"], facts["lab"]["scratch_arms"]\n')
text = rep1(text, "f\"migrate kết thúc «Migrations and releases are current.» và không áp gì thêm: `004_payments.sql` đã áp lên lab ở lượt tập dượt trước khóa trên bản sao ({facts['lab']['rehearsal_migrate_at'] or 'chưa đọc được giờ'} ngày 16/12/2026, nhật ký chép ở bằng chứng), \"",
            "f\"migrate kết thúc «Migrations and releases are current.» và không áp gì thêm: `004_payments.sql` chạy lần đầu lúc {LB_['scratch_at']} ngày {LB_['scratch_day']} trên bản sao nháp của lab (`amc_test_r122_scratch`), rồi áp lên lab ở lượt tập dượt trước khóa trên bản sao ({LB_['rehearsal_migrate_at'] or 'chưa đọc được giờ'} ngày {LB_['rehearsal_migrate_day'] or 'chưa đọc được ngày'}, nhật ký chép ở bằng chứng), \"")
text = rep1(text, '''    SUITE_LINE,
    f"Hai dòng mới ở lưu trữ phần B:''', '''    SUITE_LINE,
    f"Lab và vòng lặp giữa hai lượt có khóa: Docker Desktop bị «Reset to factory defaults» lúc {ST['reset_at']} ngày {ST['day']} (không do vòng lặp) xóa mọi image, container và volume của Docker trên máy, lab AMC kể cả; "
    f"{ST['error_arrivals']} lượt làm việc liên tiếp kết thúc không có khóa vì cùng lỗi môi trường, `CronPauseSelf` trả `paused:false`, vòng lặp dừng từ {ST['at']} ngày {ST['day']} đến {ST['resume_at']} ngày {ST['resume_day']} với {ST['stop_arrivals']} lượt không có khóa trong trạng thái dừng (ghi chú của từng lượt ở `$W/tmp/r122-lockless.json`, gộp ở lượt này); "
    f"lịch được bật lại và Docker chạy lại (engine {ST['docker']}) — vòng lặp đọc đó là lời tiếp tục của chủ dự án, ghi là giả định ở «Lượt trước»; "
    f"lab dựng lại từ rỗng lúc {LB_['rebuild_at']} ngày {LB_['rebuild_day']} (`up`, fingerprint `{LB_['rebuild_fingerprint']}` APPROVED trước khi migrate, `migrate` cả chuỗi lên cơ sở dữ liệu trống: lõi 2 đến 27, thanh toán [1, 2, 3] trước `004`, {LB_['rebuild_tables']} bảng; đọc bằng lệnh ở `labrebuild-1-versions.out`); "
    f"nhánh lab trên bản sao nháp: {ARMS[0][0]} đạt {ARMS[0][1]} lỗi lúc {ARMS[0][2]}, {ARMS[1][0]} đạt {ARMS[1][1]} lỗi lúc {ARMS[1][2]}, {ARMS[2][0]} đạt lúc {ARMS[2][2]} ngày {ARMS[2][3]} — hai lỗi của phép thử (số chính sách ghim 10 thành 12 kèm danh sách; phép ghi `active` sang `unpaid` đọc sau khi lần thanh toán thất bại của chính phép thử đã đưa thuê bao sang `past_due`), sửa ở hai tệp phép thử, mã và migration không đổi; bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại.",
    f"Hai dòng mới ở lưu trữ phần B:''')
compile(text, name, "exec")
save(name, text, crlf)

# ================================================================== r122_item_message.py and r122_title.py
name = "r122_item_message.py"
original(name)
text, crlf = load(name)
text = rep1(text, '''that command found the lab already at version 4: 004_payments.sql had first been applied during the pre-lock rehearsal on a
scratch clone whose own lock record carried the same runtime tree;
''', '''that command found the lab already at version 4: 004_payments.sql ran first on a scratch copy of the rebuilt lab database (where the
lab arm of the tests was red twice for two faults of the tests — the pinned policy count of the subscription tables, and the state read
of the moved-rules test — then green; the migration and the code were not changed for it) and was then applied to the lab during the
pre-lock rehearsal on a scratch clone whose own lock record carried the same runtime tree;
''')
compile(text, name, "exec")
save(name, text, crlf)
name = "r122_title.py"
original(name)
text, crlf = load(name)
text = rep1(text, "the migrate after the append found the lab already at level 4, \"\n         f\"first applied in the pre-lock rehearsal); {suite}; \"",
            "the migrate after the append found the lab already at level 4, \"\n         f\"first run on a scratch copy of the rebuilt lab, then applied in the pre-lock rehearsal); {suite}; \"")
compile(text, name, "exec")
save(name, text, crlf)

MARK.write_text("patch 5 applied\n", encoding="utf-8", newline="\n")
print("patched:", ", ".join(done))
