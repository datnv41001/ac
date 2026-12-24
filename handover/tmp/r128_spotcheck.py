"""Run 128: the spot check of the committed records of the run, by commands that share no code with r128.py (the reading is
done from Git, the logs, the facts file and the lock file). Measurement-run checks: ONE commit after b17a914 holding the
ledger and the archive only; the head of «Bộ đầy đủ có PostgreSQL» names this run with the tree b17a914 and the same numbers
as the part-D row and the journal row; «Trước đó, chạy ở lượt 13:58 đến 15:02 ngày 15/12/2026» stands right behind it with no
doubled lead; the six cells of the journal row; the FAILED ids of the PG log equal the failed ids of the facts file and the
skip reasons of the log equal the ones the ledger names; the floor head of «Sàn test» unchanged; AD-59 still IN_PROGRESS.
With --seed=N the texts are given deliberate faults in memory first, ONE per run (--seed=1 … 7: a counter, the journal row
of run 128, the measurement numbers of «Lượt trước», the plan sentence of «Hạng mục đang làm», the tree of the new PG head,
the tail of field 10, the priority sentence of the checkpoint) and at least one check is required to go RED: a control that
never fires proves nothing. Every fault is planted on WHOLE lines (a line replaced or removed, never a newline glued to a
prefix) and every seed asserts it is plantable on this ledger before the fault is applied.
Usage: r128_spotcheck.py <repo> <W> [--seed=N]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 and sys.argv[3].startswith("--seed=") else 0  # one deliberate fault per run
OUT, RED = [], []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def check(name, ok):
    OUT.append(f"{'RED ' if not ok else 'ok  '}{name}")
    if not ok:
        RED.append(name)


def cells(row):
    return len(row.strip()[1:-1].split("|"))


def row(lines, prefix):
    found = [line for line in lines if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def sheet_row(lines, prefix):
    start = next(i for i, l in enumerate(lines) if l.startswith("### AD-59 · "))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
    found = [lines[i] for i in range(start, end) if lines[i].startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")
log = lambda name: (W / "logs" / name).read_text(encoding="utf-8", errors="replace")  # noqa: E731
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-128.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)
CODE, PREV = facts["head"], facts["prev"]
assert CODE == PREV == "b17a914"
PG, J, FL, FP = facts["pg"], facts["journeys"], facts["floor"], facts["fingerprint"]
LED_LINES = led.split("\n")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_arc = git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md")
prev_les = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
HD_LINE = row(LED_LINES, "| Hạng mục đang làm |")
LP_LINE = row(LED_LINES, "| Lượt trước |")
PGROW_LINE = row(LED_LINES, "| Bộ đầy đủ có PostgreSQL |")
F10_LINE = sheet_row(LED_LINES, "| 10. Acceptance criteria |")
PGHEAD = f"Mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`), lược đồ 27, cơ sở dữ liệu lab; chạy ở lượt {LOCK_AT} đến {PG['ended']} ngày {facts['day']} trên cây sạch `{CODE}`"
HD_PLAN_NEW = f"Việc kế: lượt {facts['next_run']} là lượt ghi đóng hạng mục"
T10_TAIL = f"Lượt {facts['run']} ({facts['at']} ngày {facts['day']}):"
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |"
MUTATIONS = {
    1: lambda l, a: "\n".join((COUNTER_LINE.replace("| 128 |", "| 129 |", 1) if r == COUNTER_LINE else r) for r in l.split("\n")),
    2: lambda l, a: "\n".join(r for r in a.split("\n") if not r.startswith(JOURNAL_ANCHOR)),
    3: lambda l, a: "\n".join((LP_LINE.replace(f"{PG['passed']} đạt, {PG['failed']} lỗi", f"{PG['passed'] + 1} đạt, {PG['failed']} lỗi", 1) if r == LP_LINE else r) for r in l.split("\n")),
    4: lambda l, a: "\n".join((HD_LINE.replace(HD_PLAN_NEW, f"Việc kế: lượt {facts['next_run']} là lượt đóng hạng mục", 1) if r == HD_LINE else r) for r in l.split("\n")),
    5: lambda l, a: "\n".join((PGROW_LINE.replace(PGHEAD, PGHEAD.replace(f"cây sạch `{CODE}`", f"cây sạch `ec7f755`"), 1) if r == PGROW_LINE else r) for r in l.split("\n")),
    6: lambda l, a: "\n".join((F10_LINE.replace(T10_TAIL + " ", "Chưa làm: lượt đóng hạng mục. ", 1) if r == F10_LINE else r) for r in l.split("\n")),
    7: lambda l, a: "\n".join((row(l.split("\n"), "**Checkpoint cho lượt kế ").replace(f"Việc ưu tiên: lượt {facts['next_run']} là lượt ghi đóng hạng mục AD-59", f"Việc ưu tiên: lượt {facts['run']} là lượt đóng hạng mục AD-59", 1) if r == row(l.split("\n"), "**Checkpoint cho lượt kế ") else r) for r in l.split("\n")),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: "| 128 |" in COUNTER_LINE,
               "2": lambda: sum(1 for r in arc.split("\n") if r.startswith(JOURNAL_ANCHOR)) == 1,
               "3": lambda: f"{PG['passed']} đạt, {PG['failed']} lỗi" in LP_LINE,
               "4": lambda: HD_PLAN_NEW in HD_LINE,
               "5": lambda: PGHEAD in PGROW_LINE,
               "6": lambda: T10_TAIL in F10_LINE,
               "7": lambda: f"Việc ưu tiên: lượt {facts['next_run']} là lượt ghi đóng hạng mục AD-59" in row(LED_LINES, "**Checkpoint cho lượt kế ")}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    if SEED == 2:
        arc = MUTATIONS[SEED](led, arc)
    else:
        led = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", cc) for cc in chain]
check(f"ONE commit after {PREV} holding the ledger and the archive only ({len(chain)})", len(chain) == 1
      and subjects[0].startswith("AD-59 run 128 records:") and sorted(git("show", "--name-only", "--format=", chain[0]).split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"])
REC = git("rev-parse", "--short", "HEAD").strip()
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check("the ledger of the records commit rewrites, the archive only gains lines, the lessons file untouched",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and all(n.split("\t")[0] != "0" for n in num if n.endswith("AMC-AUTO-DEV-LEDGER.md"))
      and not any(n.endswith("AMC-AUTO-DEV-LESSONS.md") for n in num))
check(f"branch main, tree clean, no lock, backup == HEAD ({REC})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check(f"no default suite, no migrate, no append log of this label exists ({len([n for n in ('default-1.log', 'sqlite-1.log', 'fp-append.out', 'lab-migrate.log') if (W / 'logs' / f'AD-59n-{n}').exists()])} found)",
      not any((W / "logs" / f"AD-59n-{n}").exists() for n in ("default-1.log", "sqlite-1.log", "fp-append.out", "lab-migrate.log")))

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters} (no lockless run happened between the runs: the tally fold stays)", counters == [128, 126, 2, 45 + facts["tally_delta"], 5, 29])
review_note = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
check("the note of the review counter keeps review 15 of run 123 (no reset this run)", review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026")
lich = row(led_lines, "| Lịch |")
check("«Lịch»: the review clause keeps review 15 with review 16 at run 131, the totals in words read 128 and 126, the two latest runs are 127 and 128 with the gap, the ordinal is «bảy»",
      "review 8 gần nhất ở đầu lượt 17:46 ngày 17/12/2026 (lần thứ 15), lần thứ 16 mở ở đầu lượt 131 " in lich
      and "Một trăm hai mươi tám lượt định kỳ có khóa" in lich and "một trăm hai mươi sáu lượt có tiến triển" in lich
      and f"trạng thái `{facts['app']['status']}` ở đầu lượt 127 và lượt 128 (lượt 128 mở lúc " in lich
      and f"nhả khóa lúc {facts['prev_release']}" in lich and "lượt thứ bảy liên tiếp báo hoạt động trở lại" in lich
      and f"(lần kiểm gần nhất {facts['day']} lúc {facts['app']['checked']})" in lich
      and "và hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt 21:27 ngày 14/12/2026)" in lich)
check("the ordinal of the streak: no «lượt thứ sáu liên tiếp» remains and exactly three «lượt thứ bảy liên tiếp» stand (Lượt trước, Lịch, checkpoint)",
      "lượt thứ sáu liên tiếp" not in led
      and led.count("lượt thứ bảy liên tiếp") == 3
      and row(led_lines, "| Lượt trước |").count("lượt thứ bảy liên tiếp") == 1 and lich.count("lượt thứ bảy liên tiếp") == 1
      and row(led_lines, "**Checkpoint cho lượt kế ").count("lượt thứ bảy liên tiếp") == 1)
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times and the two measurements on the clean tree, no default-suite run",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59` (IN_PROGRESS), không gọi mô hình") and f"cây sạch `{CODE}`" in prev_row
      and f"bộ PostgreSQL đầy đủ trên lab ({PG['collected']} phép thử thu thập) {PG['passed']} đạt, {PG['failed']} lỗi" in prev_row
      and f"{PG['skipped']} bỏ qua, {PG['subtests']} subtest đạt ({PG['seconds']} s theo pytest, {PG['wall']} s theo đồng hồ, từ tệp .times)" in prev_row
      and f"hành trình Chromium trên nhánh lab ({facts['journeys']['browser_files']} tệp, {facts['journeys']['collected']} phép thử): {J['passed']} đạt, {J['skipped']} bỏ qua, {J['failed']} lỗi" in prev_row
      and "bộ mặc định không chạy lại (cây mã bằng cây của sàn" in prev_row)
check("«Lượt trước» carries the no-new-fault intro of this run's read, the carried block, the run-126 history and the still-open reports re-verified by command",
      "Bản đọc trọn sổ của lượt này không tìm ra chỗ đếm sai mới" in prev_row and "Chỉ báo, chưa sửa" in prev_row
      and "đều đứng trong «Việc kế» hai lần" in prev_row and "cho ra 13 dòng (11 dòng trước hai dòng của lượt 125)" in prev_row
      and "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử)" in prev_row
      and f"khoảng giữa lượt 121 và lượt 122 là {facts['carried_reports']['gap_lich'] if 'gap_lich' in facts.get('carried_reports', {}) else 1755} phút ở «Lịch» nhưng 1756 phút" in prev_row
      and "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc" in prev_row
      and f"Ứng dụng báo lịch `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt 128 (lượt thứ bảy liên tiếp báo hoạt động trở lại). |" in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: the plan now names run 129 as the WRITING run, the carried wording item stands once",
      f"Việc kế: lượt {facts['next_run']} là lượt ghi đóng hạng mục (hai nhánh đã đo ở lượt {facts['run']} trên cây `{CODE}`" in hd
      and "Việc kế: lượt 128 là lượt đóng hạng mục" not in hd and hd.count("mục tiêu SQLite") == 1)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan head names the writing run 129 with the two measurements, the carried decision count 12 stands, review 16 and ra 32 open at 131",
      f"Việc kế: lượt {facts['next_run']} là lượt ghi đóng hạng mục AD-59 (hai nhánh đã đo ở lượt {facts['run']} trên cây `{CODE}`" in vk
      and "), 12 quyết định ở lưu trữ phần B;" in vk and f"lượt 131 (mỗi lượt thất bại" in vk)
ke = row(led_lines, "| Kế tiếp |")
check("«Kế tiếp»: the run-128 segment appended to the last segment (run 127) with the two arms and no code change",
      f"; Lượt 128 ({facts['at']}): lượt đo hai nhánh của lần đóng `AD-59` (bộ PostgreSQL đầy đủ trên lab {PG['passed']} đạt, {PG['failed']} lỗi, {PG['skipped']} bỏ qua; " in ke
      and f"hành trình trên nhánh lab {J['passed']} đạt, {J['skipped']} bỏ qua, {J['failed']} lỗi" in ke and "không đổi mã, không đổi tài liệu" in ke)
fp_row = row(led_lines, "| Fingerprint runtime |")
check("«Fingerprint runtime» stands as run 127 left it (no append this run)", fp_row == row(prev_led.split("\n"), "| Fingerprint runtime |")
      and f"fingerprint mới nhất `{FP['fp']}`" in fp_row and f"{FP['count']} fingerprint trong tệp khóa" in fp_row)
floor = row(led_lines, "| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", floor)
check(f"«Sàn test»: the floor head unchanged on {facts['floor_tree']} with the floor numbers kept", HEADM is not None and HEADM.group(3) == facts["floor_tree"]
      and HEADM.group(0) == re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", row(prev_led.split("\n"), "| Sàn test |")).group(0)
      and f"{FL[0]} phép thử thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, 0 xfail, {FL[3]} subtest đạt" in floor)
check(f"«Sàn test»: the PG clause moved to this run ({LOCK_AT} ngày {facts['day']}) with the run-113 sentence behind it, the AD-38 sentence gained the re-measurement",
      f"(chạy lại ở lượt {LOCK_AT} ngày {facts['day']}; trước đó ở lượt 13:58 ngày 15/12/2026)" in floor
      and f"Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt {LOCK_AT} đến {PG['ended']} ngày {facts['day']} trên cây sạch `{CODE}` ({PG['passed']} đạt, {PG['failed']} lỗi, {PG['skipped']} bỏ qua; dòng «Bộ đầy đủ có PostgreSQL»)" in floor
      and "Trước đó, ở lượt 13:58 đến 15:02 ngày 15/12/2026 trên cây `ec7f755` (1229 đạt, 3 lỗi, 6 bỏ qua)" in floor
      and f"Đo lại ở lượt {facts['run']} trên nhánh lab: 45 tệp `tests/browser_*.py`, trong đó 37 tệp thu thập được {J['collected']} phép thử" in floor)
pgrow = row(led_lines, "| Bộ đầy đủ có PostgreSQL |")


def _delta_ok(pgrow, PG):
    """The «So với lần trước» clause of the new PG head: signs and values parsed from the row, compared with the facts."""
    m = re.search(r"So với lần trước \((.*?)\): đạt ([+−]?\d+), lỗi ([+−]?\d+), bỏ qua ([+−]?\d+)\.", pgrow)
    if not m:
        return False
    pp = re.search(r"(\d+) đạt, (\d+) lỗi, (\d+) bỏ qua", m.group(1))
    if not pp:
        return False
    got = [int(g.replace("−", "-")) for g in (m.group(2), m.group(3), m.group(4))]
    want = [PG["passed"] - int(pp.group(1)), PG["failed"] - int(pp.group(2)), PG["skipped"] - int(pp.group(3))]
    return got == want


check(f"the new head of «Bộ đầy đủ có PostgreSQL» names this run on the tree {CODE} with the lab-versions log and the demoted run-113 head right behind it, no doubled lead",
      pgrow.startswith("| Bộ đầy đủ có PostgreSQL | " + PGHEAD) and f"theo `$W/logs/AD-59n-lab-versions.log`" in pgrow
      and f"{PG['passed']} đạt, {PG['failed']} lỗi, {PG['skipped']} bỏ qua, 0 xfail, {PG['subtests']} subtest đạt ({PG['seconds']} s theo pytest, {PG['wall']} s theo đồng hồ, từ tệp .times; mã thoát {PG['exit']})" in pgrow
      and "Trước đó, chạy ở lượt 13:58 đến 15:02 ngày 15/12/2026 trên cây sạch `ec7f755`" in pgrow and "Trước đó, chạy ở lượt Trước đó" not in pgrow
      and pgrow.count("Mặc định có nhánh PostgreSQL đầy đủ") == 1
      and _delta_ok(pgrow, PG))
check("«Kiểm thử» names this run as the latest with the run-113 measurement behind it; «Lab» says the full suite ran again on the rebuilt lab",
      f"lần gần nhất ở lượt {LOCK_AT} đến {PG['ended']} ngày {facts['day']} trên cây sạch `{CODE}` ({PG['passed']} đạt" in row(led_lines, "| Kiểm thử |")
      and "lần trước: lượt 13:58 đến 15:02 ngày 15/12/2026, cây `ec7f755` (1229 đạt, 3 lỗi thuộc AD-44, 6 bỏ qua)" in row(led_lines, "| Kiểm thử |")
      and f"bộ PostgreSQL đầy đủ chạy lại ở lượt {LOCK_AT} đến {PG['ended']} ngày {facts['day']} trên lab dựng lại" in row(led_lines, "| Lab |"))
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS, the measurement of this run appended, only the writing run left",
      row59.endswith(f"; còn đóng L3 | IN_PROGRESS |") and "lượt 128 là lượt đóng hạng mục" not in row59
      and f"; lượt {facts['at']} ngày {facts['day']}: bộ PostgreSQL đầy đủ trên lab {PG['passed']} đạt, {PG['failed']}" in row59
      and f"hành trình trên nhánh lab {J['passed']} đạt, {J['skipped']} bỏ qua, {J['failed']} lỗi" in row59 and "; còn đóng L3" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]


def field_lines(text):
    return {re.match(r"^\| (\d+)\. ", ln).group(1): ln for ln in text.split("\n") if re.match(r"^\| \d+\. ", ln)}


F_NOW, F_PREV = field_lines(sheet), field_lines(prev_led[prev_led.index("### AD-59 · "):prev_led.index("### AD-59 · ") + 20000])
F_PREV = {k: v for k, v in F_PREV.items()}
sheet_start = next(i for i, l in enumerate(prev_led.split("\n")) if l.startswith("### AD-59 · "))
sheet_end = next(i for i in range(sheet_start + 1, len(prev_led.split("\n"))) if prev_led.split("\n")[i].startswith(("### ", "## ")))
F_PREV = field_lines("\n".join(prev_led.split("\n")[sheet_start:sheet_end]))
grown = {n: len(F_NOW[n]) - len(F_PREV[n]) for n in F_NOW}
check(f"only fields 10, 11, 14, 15 grew — the rest stand as run 127 left them ({ {n: grown[n] for n in ('10', '11', '14', '15')} }), field 10 within the cap of 700 and field 11 within the cap of 500",
      sorted(n for n in grown if grown[n] != 0) == ["10", "11", "14", "15"] and grown["10"] <= 700 and grown["11"] <= 500
      and all(grown[n] > 0 for n in ("10", "11", "14", "15")))
check("sheet: field 10 carries the progress note of this run ending «Chưa làm: đóng L3 (lượt 129).», field 14 the tools, field 15 the handoff to the writing run 129",
      f"Tiến độ lượt {facts['run']} ({facts['at']} ngày {facts['day']})" not in sheet and f"Lượt {facts['run']} ({facts['at']} ngày {facts['day']}): bộ PostgreSQL đầy đủ trên lab: {PG['passed']} đạt" in sheet
      and f"Chưa làm: đóng L3 (lượt {facts['next_run']})." in sheet and "còn lượt ghi đóng." not in sheet and "Chưa làm: lượt đóng hạng mục." not in sheet
      and f"Thêm lượt {facts['run']}: `$W/logs/AD-59n-pg-full-1.log`" in sheet and "closing-facts-128.json" in sheet
      and f"Bàn giao từ lượt {facts['run']}: hai số đo đã ghi" in sheet and f"Lượt {facts['next_run']} lấy khóa bằng mã `AD-59`" in sheet
      and "«từ chối phải có ghi chú» vẫn là câu hỏi mở của chủ dự án" in sheet and "`$W/tmp/r114.py`, `r91.py`, `r104.py`" in sheet)
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['day']}, priority of run 129 (the WRITING run), the run-128 sentence before the run-127 sentence, the pointers of «Bắt đầu bằng» swapped, r128.py in the template list once",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['day']}).** Việc ưu tiên: lượt {facts['next_run']} là lượt ghi đóng hạng mục AD-59")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and f"Lượt {facts['run']} đo hai nhánh của lần đóng `AD-59` trên cây `{CODE}`" in cp and "Lượt 127 vẽ ghi chú của quyết định hoàn tiền trên trang ở `b850d68`" in cp
      and cp.index(f"Lượt {facts['run']} đo hai nhánh") < cp.index("Lượt 127 vẽ ghi chú")
      and f"Lịch: ứng dụng báo `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt 127 và lượt 128 (lượt thứ bảy liên tiếp), trước đó `paused` ở đầu lượt 121" in cp
      and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp
      and f"(trường 10 và trường 15: việc của lượt {facts['next_run']})" in cp and "(trường 10 và trường 15: việc của lượt 128)" not in cp
      and cp.count("r128.py") == 1 and f"Lần review 8 kế (lần thứ 16) ở đầu lượt 131" in cp
      and "cây mã không đổi thì lượt 129 không chạy lại hai bộ" in cp
      and "bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi chủ dự án quyết (các câu hỏi giữ nguyên ở dòng «Chờ chủ dự án»)." in cp)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
prev_rows = prev_arc.split("\n")
pj = next(i for i, r in enumerate(prev_rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 128 on top ({cells(rows[ji + 2])} cells), then the row of run 127, then run 126",
      rows[ji + 2].startswith(JOURNAL_ANCHOR) and cells(rows[ji + 2]) == 6 and f"cây sạch `{CODE}` ({PG['collected']} phép thử thu thập)" in rows[ji + 2]
      and f"{PG['passed']} đạt, {PG['failed']} lỗi" in rows[ji + 2] and f"({PG['seconds']} s theo pytest, {PG['wall']} s theo đồng hồ, từ tệp .times; mã thoát {PG['exit']})" in rows[ji + 2]
      and f"({J['seconds']} s)" in rows[ji + 2] and "không có commit của hạng mục" in rows[ji + 2]
      and f"Lượt {facts['next_run']}: đóng `AD-59` ở mức L3 trong lab bằng hai số đo của lượt này" in rows[ji + 2]
      and rows[ji + 3] == prev_rows[pj + 2] and cells(rows[ji + 3]) == 6 and rows[ji + 4] == prev_rows[pj + 3])
mi = next(i for i, r in enumerate(rows) if r.startswith("| Bộ test | Kết quả |"))
check(f"part D: ONE measurement row for this run on top ({cells(rows[mi + 2])} cells), the run-113 row right behind it",
      cells(rows[mi + 2]) == 2 and rows[mi + 2].startswith("| Bộ PostgreSQL đầy đủ (`$W/logs/AD-59n-pg-full-1.log`)") and f"cây `{CODE}`, lượt {LOCK_AT} đến {J['ended']} ngày {facts['day']}" in rows[mi + 2]
      and f"PostgreSQL: {PG['collected']} thu thập, {PG['passed']} đạt, {PG['failed']} lỗi" in rows[mi + 2]
      and rows[mi + 3] == prev_rows[next(i for i, r in enumerate(prev_rows) if r.startswith("| Bộ test | Kết quả |")) + 2])
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DB = 0
for r in rows[di + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DB += 1
check(f"part B: no decision row added by this run, the name count of the AD-59 rows is {DB} (the number the carried item states)", DB == facts["decisions"]["before"] == 13)
prev_arc_lf = prev_arc.replace("\r\n", "\n")
check("no fingerprint-table row added by this run (the archive gained the journal row and the measurement row only)",
      sum(1 for r in rows if r.startswith("|")) == sum(1 for r in prev_arc_lf.split("\n") if r.startswith("|")) + 2
      and row(prev_arc_lf.split("\n"), "| Lần | Commit | Interpreter | Fingerprint | Lý do |") == row(rows, "| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
prev_les_lf = prev_les.replace("\r\n", "\n")
check("the lessons file untouched by this run (no lesson)", les.replace("\r\n", "\n") == prev_les_lf and les.strip() != "")

# --- the logs against the ledger and the facts --------------------------------------------------------------------------------------------
pglog = log("AD-59n-pg-full-1.log")
jlog = log("AD-59n-journeys-lab-1.log")
FAILED_LOG = [t.replace("\\", "/") for t in re.findall(r"^FAILED (\S+)", pglog, re.M)]
check("the FAILED ids of the PG log equal the failed ids of the facts file (known + new)", sorted(FAILED_LOG) == sorted(PG["failed_ids"])
      and sorted(PG["failed_ids"]) == sorted(PG["known_failed"] + PG["new_failed"]))
SKIPRS_LOG = {}
for m in (re.match(r"^SKIPPED (\S+) - (.*)$", ln) for ln in pglog.split("\n")):
    if m:
        sid = m.group(1).replace("\\", "/")
        rsn = m.group(2)
        SKIPRS_LOG[sid] = rsn[9:] if rsn.startswith("Skipped: ") else rsn
check("the SKIPPED lines of the PG log (--no-fold-skipped) name exactly the mapped skipped ids",
      sorted(SKIPRS_LOG) == sorted(PG["skipped_ids"]))
skip_clause = re.search(r"Bỏ qua: \d+ phép thử, gọi tên bằng cách ánh xạ ký tự tiến độ sang danh sách thu thập và đọc lý do ở khối `-rfs --no-fold-skipped`: (.*?)\. So với lần trước", pgrow)
check("the skip clause of the new PG head names every skipped test with its reason from the log",
      skip_clause is not None and all(f"`{t}` ({r})" in skip_clause.group(1) for t, r in sorted(SKIPRS_LOG.items(), key=lambda p: PG["skipped_ids"].index(p[0]))))
check("the PG log first and last lines carry the shape of arm 1 and the tree of this run",
      pglog.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | full PostgreSQL suite (AMC_TEST_PG=1, lab env sourced), --tb=short -rfs --no-fold-skipped, started ")
      and pglog.rstrip().endswith(f"pytest exit={PG['exit']}"))
check("the journeys log names 37 files, 60 progress places and ends with journeys end",
      re.search(r"^files:(\d+)$", jlog, re.M).group(1) == str(J["files"]) and jlog.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | browser journeys, lab branch (env sourced, AMC_TEST_PG=1), started ")
      and jlog.rstrip().split("\n")[-1].startswith("journeys end ") and f"pytest exit={J['exit']}" in jlog)
check("the lab versions log reads billing versions 1 to 5", log("AD-59n-lab-versions.log").split("\n")[0] == "billing versions: [(1,), (2,), (3,), (4,), (5,)]")
check("model calls before and after: 0", "before: 0" in log("AD-59n-model-before.txt") and "after: 0" in log("AD-59n-model-after.txt"))
check("automation log: one IDENTICAL line, enabled 1, status active; the masked lock copy names item AD-59",
      log("AD-59n-automation.log").count("IDENTICAL") == 1 and "DIFFERENT" not in log("AD-59n-automation.log")
      and "enabled: 1 | status: active" in log("AD-59n-automation.log") and "item=AD-59" in log("AD-59n-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59n-lock.txt"))
lockdoc = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file carries {FP['count']} fingerprints, newest {FP['fp']}…, the head check APPROVED, no append log",
      len(keys) == FP["count"] == 223 and keys[-1].startswith(FP["fp"]) and keys[-1] == FP["full"]
      and "RESULT: APPROVED" in log("AD-59n-fpcheck-head.out") and FP["full"] in log("AD-59n-fpcheck-head.out")
      and not (W / "logs" / "AD-59n-fp-append.out").exists())
check("the release of run 127 is in the workspace logs (the gap is measured from it)", f"nhả khóa lúc {facts['prev_release']}" in log("AD-59m-release.log"))
check("facts file agrees with the ledger: counters, head, floor, no append, items tally, arms",
      facts["counters_after"] == counters and facts["head"] == facts["prev"] == CODE and facts["default_suite_run"] is False
      and facts["floor"] == FL == [1319, 798, 521, 43] and facts["fingerprint"]["no_append"] is True
      and [facts["items"]["total"], facts["items"]["done"], facts["items"]["tally"]["OPEN"], facts["items"]["tally"]["IN_PROGRESS"], facts["items"]["tally"]["BLOCKED-OWNER"]] == [62, 25, 33, 1, 3]
      and facts["pg"]["collected"] == 1319 and facts["journeys"]["collected"] == 60)
check("the reader report of this run sits in the workspace tools and states the full coverage and the character reconciliation",
      (W / "tmp" / "agent-128-read.txt").exists() and "LINES READ: 521 of 521" in (W / "tmp" / "agent-128-read.txt").read_text(encoding="utf-8")
      and "= 311153" in (W / "tmp" / "agent-128-read.txt").read_text(encoding="utf-8"))
if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    print(f"seed {SEED}: {len(RED)} of {len(OUT)} checks RED: " + " | ".join(RED[:1]))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - len(RED)} ok, {len(RED)} red")
(W / "evidence" / "AD-59" / "spotcheck-128.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
