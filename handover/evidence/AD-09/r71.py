"""Run 71: AD-09 keeps its lock, reads the ledger in full and changes no code: after the lock was taken the turn stood still for
most of an hour while the next scheduled activations arrived, so the run stops by the two-hour rule before the page work (many
files) and is counted as «had the lock, no verified result». The item stays IN_PROGRESS. Every number comes from the logs, the
file times, the ledger rows it replaces or the clock.
Usage: r71.py <repo> <W> [--dry]"""
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
PREFIX = "AD-09b"
BRIEF = "### AD-09 · MKT-14 PR & Influence trong sandbox"
c = Closing(repo, W, DRY, "r71")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))


def git(*args):
    import subprocess
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def words(value):
    """A count in words, lower case (12 → «mười hai», 71 → «bảy mươi mốt»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


HEAD = git("rev-parse", "--short=7", "HEAD")
assert git("status", "--porcelain") == "" and git("rev-parse", "--abbrev-ref", "HEAD") == "main", "the tree must be clean before the records"
assert git("log", "-1", "--format=%s").startswith("Record run 70"), git("log", "-1", "--format=%s")
PREV = HEAD
FLOOR = c.fact(floor=git("rev-parse", "--short=7", "73eebe9"))["floor"]
changed = sorted(git("diff", "--name-only", FLOOR, HEAD).split())
assert changed == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"], changed
c.fact(doc_files=len(changed))
lock = (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")
started_full = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
LOCK_DAY, started = started_full.group(1), started_full.group(2)[:5]
resume = (W / "logs" / f"{PREFIX}-resume.log").read_text(encoding="utf-8")
marker = datetime.strptime(re.search(r"resume marker written (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", resume).group(1), "%Y-%m-%d %H:%M:%S")
taken = datetime.strptime(started_full.group(1) + " " + started_full.group(2), "%Y-%m-%d %H:%M:%S")
HELD = c.fact(held=int((marker - taken).total_seconds() // 60))["held"]
assert 55 <= HELD <= 75, HELD
WRAP = c.fact(wrapped=(W / "tmp" / "r71-ledger-wrapped.txt").read_text(encoding="utf-8").count("\n"))["wrapped"]
assert WRAP == 487, WRAP
assert "APPROVED" in c.log(f"{PREFIX}-lock-check-before.log")
APPF = c.automation(f"{PREFIX}-prelock.log")
c.tally_folded()
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [70, 70, 0, 12, 4, 5], values
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt 09:19 ngày 13/12/2026", review_note
c.fact(review_note=review_note, started=started, lock_day=LOCK_DAY)
N = c.fact(run=values[0] + 1, prev=values[0], next_run=values[0] + 2, review8_run=74, next_r32=97, prefix=PREFIX, head=HEAD, code=FLOOR)
assert (N["run"], N["next_run"]) == (71, 72), N
lich = c.rows[c._line("| Lịch |")]
r32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\)", lich)
review_part = re.search(r"review 8 gần nhất ở đầu lượt 09:19 ngày 13/12/2026 \(lần thứ 8\), lần thứ 9 mở ở lượt 74", lich)
assert r32 and review_part, lich[-260:]
c.fact(r32_at=r32.group(1), r32_day=r32.group(2), review_part=review_part.group(0))
assert (words(N["run"]), words(values[0]), words(values[3])) == ("bảy mươi mốt", "bảy mươi", "mười hai")

# --- section 0 ---------------------------------------------------------------------------------------------------------------------------------
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ {LOCK_DAY}, {started} đến {AT}: `AD-09` (IN_PROGRESS), không gọi mô hình, có khóa mà không ra kết quả kiểm chứng. Kiểm tra trước khóa sạch, lời gọi trùng khít với bản sao, đọc trọn sổ ({WRAP} dòng bọc) bằng một tác nhân chỉ đọc cùng các dòng lượt này tự đọc; runtime `APPROVED`; cây mã bằng cây `{FLOOR}` của sàn (chỉ khác {words(len(changed))} tệp ghi sổ). "
          f"Sau đó lượt bị đứng: từ lúc lấy khóa tới dấu mốc tiếp tục là {HELD} phút, trong khi các kích hoạt định kỳ kế tiếp tới; lượt dừng theo quy tắc hai giờ, không bắt đầu phần giao diện nhiều tệp, không đổi mã, không chạy test. AD-09 vẫn còn giao diện, hai tài liệu và phần đóng |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có khóa tính đến lượt này, trong đó {words(values[1])} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt {AT} ngày {DAY['day']}); "
          f"{words(values[3])} lượt không có khóa; {review_part.group(0)}; lần rà 32 gần nhất ở đầu lượt {r32.group(1)} ngày {r32.group(2)} (lần thứ hai), lần kế ở đầu lượt {N['next_r32']} |")
c.counters(values[0] + 1, values[1], values[2] + 1, values[3], values[4], values[5], review_note)
c.pipe("| Việc kế |",
       f"Lượt {N['run']} ({AT}): có khóa, đọc sổ, không đổi mã, không ra kết quả kiểm chứng (giữ khóa {HELD} phút, phần lớn lượt bị đứng khi các kích hoạt định kỳ kế tiếp tới); AD-09 vẫn còn giao diện với hành trình duyệt, hai tài liệu và phần đóng.")
CP = "**Checkpoint cho lượt kế (ghi lúc"
c.swap(CP, "(ghi lúc 12:04 ngày 13/12/2026)", f"(ghi lúc {AT} ngày {DAY['day']})")
c.swap(CP, "lượt 71 lấy khóa với mã `AD-09`", f"lượt {N['next_run']} lấy khóa với mã `AD-09`")
OLD_POINT = "nên chỉ trỏ sang). "
assert c.rows[c._line(CP)].count(OLD_POINT) == 1
c.swap(CP, OLD_POINT, OLD_POINT + f"Điều kiện thời gian (thêm ở lượt {AT}): đọc `date` ngay sau khi lấy khóa, trước mỗi lần ghi và trước khi bắt đầu một việc nhiều tệp; lượt {N['run']} giữ khóa {HELD} phút mà lượt bị đứng gần hết thời gian đó khi các kích hoạt định kỳ kế tiếp tới, nên không kịp làm phần giao diện; nếu đồng hồ đã nhảy hơn ba mươi phút so với lần đọc trước thì chốt sổ và nhả khóa sớm thay vì bắt đầu việc mới. ")

# --- the sheet: field 15 carries the handoff; field 10 is left as it is (its pointer sentence stays true) ------------------------------------
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in ("11. Test requirements", "15. Stop, rollback, handoff") if c.rows[k].startswith(f"| {field} |")}
c.brief(BRIEF, "15. Stop, rollback, handoff", f"Lượt {AT} ngày {DAY['day']}: có khóa, không đổi mã, không ra kết quả kiểm chứng (lượt bị đứng khoảng một giờ sau khi đọc sổ; dừng theo quy tắc hai giờ trước phần giao diện); không có việc dang, cây sạch. Lượt {N['next_run']} làm y như lời bàn giao ở trên.")
after = {field: len(c.rows[k]) for k in range(h, e) for field in ("11. Test requirements", "15. Stop, rollback, handoff") if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in before}, lengths=list(after.values()))["grown"]
assert max(after.values()) <= 1500, after

# --- section 11 and 12 -------------------------------------------------------------------------------------------------------------------------
risk_anchor = "| MKT-14 ở sandbox (AD-09, lượt 12:04):"
assert c.rows[c._line(risk_anchor) + 1] == "", c.rows[c._line(risk_anchor) + 1][:60]
RISK = (f"| Quy tắc hai giờ của khóa (ghi ở lượt {AT} ngày {DAY['day']}): một kích hoạt định kỳ tới trong lúc lượt đang chạy có thể làm lượt đứng nhiều phút, mà khóa vẫn tính tuổi nên lượt không làm được việc; từ nay mỗi lượt đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước khi bắt đầu một việc nhiều tệp, rồi chốt sớm khi đồng hồ nhảy xa "
        f"| Lượt {N['run']} giữ khóa {HELD} phút mà phần lớn thời gian đó lượt bị đứng, nên không có kết quả; đứng đủ lâu thì lượt kế chỉ được báo «BLOCKED — khóa cũ cần xác nhận thu hồi» và vòng chờ chủ dự án "
        f"| Chương trình lịch tự bỏ qua kích hoạt khi trong phiên đã có lượt đang chạy (đổi cách chạy của lịch); khi khóa đã quá hai giờ thì chủ dự án xác nhận thu hồi | Mở từ lượt {AT} ngày {DAY['day']} |")
c.after(risk_anchor, [RISK])
ke = c.rows[c._line("| Kế tiếp |")]
OLD_KE = re.search(r"Lượt 70 \(12:04\): mở AD-09 bằng phiếu \(`[0-9a-f]{7}`\), dữ liệu và API của MKT-14 với phép thử đạt trên SQLite và PostgreSQL lab \(`[0-9a-f]{7}`\)$", ke.rstrip()[:-2].rstrip())
assert OLD_KE, ke[-300:]
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(OLD_KE.group(0)))
c.swap("| Kế tiếp |", OLD_KE.group(0),
       f"{OLD_KE.group(0)}; Lượt {N['run']} ({AT}): có khóa, không đổi mã, không ra kết quả kiểm chứng (lượt bị đứng khi các kích hoạt định kỳ kế tiếp tới)")

# --- the archive: one journal row; one lesson -----------------------------------------------------------------------------------------------------
c.journal(f"| {LOCK_DAY}, {started} đến {AT} | AD-09 | Lượt có khóa mà không ra kết quả kiểm chứng, không đổi mã. Kiểm tra trước khóa sạch; lời gọi trùng khít với bản sao; đọc trọn sổ ({WRAP} dòng bọc) bằng một tác nhân chỉ đọc và tự đọc các dòng sẽ sửa; runtime `APPROVED`; cây mã bằng cây `{FLOOR}` của sàn. "
          f"Sau khi lấy khóa, lượt bị đứng: từ {started} tới dấu mốc tiếp tục là {HELD} phút, trong khi các kích hoạt định kỳ kế tiếp tới trong cùng phiên. Dừng theo quy tắc hai giờ trước khi bắt đầu phần giao diện nhiều tệp (trang, các điểm nối và hành trình Chromium); không chạy test, không commit mã. "
          f"| Không có commit mã; phần ghi sổ của lượt này | Không chạy test trong lượt này (sàn vẫn là số của cây `{FLOOR}`); `$W/logs/{PREFIX}-*` | Lượt {N['next_run']}: giao diện của module PR & Influence cho nhân viên và cho người liên hệ của khách, hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím, rồi hai tài liệu, rà sáu tiêu chí và đóng hạng mục |")
c.lesson(f"Đọc `date` ngay sau khi lấy khóa, trước mỗi lần ghi và trước khi bắt đầu một việc nhiều tệp: lượt {N['run']} giữ khóa {HELD} phút mà lượt bị đứng gần hết thời gian đó sau khi đọc sổ, khi các kích hoạt định kỳ kế tiếp tới trong cùng phiên. Khi đồng hồ đã nhảy xa so với lần đọc trước, chốt sổ và nhả khóa sớm, ghi «có khóa, không ra kết quả kiểm chứng» thay vì bắt đầu một việc không kịp chốt; một khóa quá hai giờ chặn cả vòng cho tới khi chủ dự án xác nhận.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
for line in fresh:
    if line.startswith("| Quy tắc hai giờ của khóa ("):
        assert line.count(" | ") == 3, ("a risk row must have four cells", line[:90])
    if line.startswith(f"| {LOCK_DAY}, {started} đến {AT} | AD-09 |"):
        assert line.count(" | ") == 5, ("the journal row must have six cells", line[:90])
print(c.write())
FACTS = {"run": N["run"], "prefix": PREFIX, "day": DAY["day"], "at": AT, "started": started, "lock_day": LOCK_DAY, "item": "AD-09", "held": HELD, "wrapped": WRAP,
         "commits": {"head_before": PREV, "floor": FLOOR, "records": "after this script"},
         "counters": [values[0] + 1, values[1], values[2] + 1, values[3], values[4], values[5]], "growth": GROWN, "lengths": after, "model_calls": CALLS["calls"]}
if not DRY:
    (W / "evidence" / "AD-09" / f"closing-facts-{N['run']}.json").write_text(__import__("json").dumps(FACTS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("facts written")
