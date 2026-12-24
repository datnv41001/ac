"""Run 131: the spot check of the committed records of the run, by commands that share no code with r131.py (the reading is
done from Git, the logs, the facts file, the masked lock copy and the release log). Every check prints ok or RED. With
--seed=N the documents are given deliberate faults in memory first, ONE per run, planted on WHOLE lines (a mutated line
replaces the original line) and every seed asserts it is plantable on this ledger before the fault is applied; at least
one check must go RED, the last line of the output is the RED line at column 0, and the tool exits 0 in the seed mode
(a control that never fires proves nothing; a seed that cannot be planted is a faulty seed).
Seeds: 1 a counter, 2 the review heading lost, 3 the ra-32 paragraph lost, 4 the checkpoint's next-review run flipped,
5 a floor number (item shape), 6 the three matrix rows lost (item shape), 7 the mutation RESULT line altered (item
shape), 8 the note of the «từ lần rà 32» counter changed, 9 «Sàn test» edited (no-item shape must keep it byte for byte),
10 the journal row loses a cell, 11 the «Phạm vi» sentence about the strategy lost, 12 the item commit hash in «Kế tiếp»
altered (item shape).
Usage: r131_spotcheck.py <repo> <W> [--seed=N]"""
import atexit
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 and sys.argv[3].startswith("--seed=") else 0
OUT, RED = [], 0
ITEM = "AD-61"
RUN, PREV, LB = 131, "88b5a33", "AD-61b"
NEXT_RR, NEXT_R32 = 139, 163


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def check(name, ok):
    global RED
    OUT.append(f"{'RED ' if not ok else 'ok  '}{name}")
    RED += not ok


def row(lines, prefix):
    found = [line for line in lines if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def cells(line):
    return len(line.strip()[1:-1].split("|"))


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")
mat = git("show", "HEAD:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
log = lambda name: (W / "logs" / name).read_text(encoding="utf-8", errors="replace")  # noqa: E731
facts = json.loads((W / "evidence" / "AD-61" / "closing-facts-131.json").read_text(encoding="utf-8"))
HI = facts["has_item"]
AT, DAY, CODE = facts["at"], facts["day"], facts["head"]
TD = facts["tally_delta"]
LED_LINES, ARC_LINES = led.split("\n"), arc.split("\n")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
RA32_NOTE_LINE = row(LED_LINES, "| Lượt có tiến triển từ lần rà 32 gần nhất |")
FLOOR_LINE = row(LED_LINES, "| Sàn test |")
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {facts['lock_at'][:5]} đến {AT} | AD-61 |"
MS_LINE = row(LED_LINES, "| Milestone |")
CP_LINE = row(LED_LINES, "**Checkpoint cho lượt kế")
KE_LINE = row(LED_LINES, "| Kế tiếp |")
VK_LINE = row(LED_LINES, "| Việc kế |")
REVIEW_ANCHOR = "**Review quản trị sau tám lượt có tiến triển (lần thứ 16) · viết lúc"
RA32_ANCHOR = "**Rà 32 (lần thứ tư; ghi"
SCOPE_ANCHOR = "Chiến lược đã ghi ở lần rà 32 lần thứ tư (cùng lượt này, ở mục 9)."
MUTATIONS = {
    1: lambda l, a: ("\n".join(COUNTER_LINE.replace("| 131 |", "| 132 |", 1) if r == COUNTER_LINE else r for r in l.split("\n")), a),
    2: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(REVIEW_ANCHOR))),  # the review heading stands in the ARCHIVE
    3: lambda l, a: ("\n".join(r for r in l.split("\n") if not r.startswith(RA32_ANCHOR)), a),
    4: lambda l, a: ("\n".join(VK_LINE.replace(f"lần thứ 17 mở ở đầu lượt {NEXT_RR}", f"lần thứ 17 mở ở đầu lượt {NEXT_RR + 1}", 1) if r == VK_LINE else r for r in l.split("\n")), a),
    5: lambda l, a: ("\n".join(FLOOR_LINE.replace(f"{facts['item']['floor']['collected']} phép thử thu thập", f"{facts['item']['floor']['collected'] + 1} phép thử thu thập", 1) if r == FLOOR_LINE else r for r in l.split("\n")), a) if HI else (l, a),
    6: lambda l, a: (l, "\n".join(r for r in mat.split("\n") if not r.startswith(f"| {RUN} | `"))),
    7: lambda l, a: (l, a) if not HI else (l, a),  # seed 7 mutates the LOG below, not the documents
    8: lambda l, a: ("\n".join(RA32_NOTE_LINE.replace("Chỉ sau một lần rà 32; review 8 không đổi số này", "Sau review quản trị lần thứ 16", 1) if r == RA32_NOTE_LINE else r for r in l.split("\n")), a),
    9: lambda l, a: ("\n".join(FLOOR_LINE + " " if r == FLOOR_LINE else r for r in l.split("\n")), a),
    10: lambda l, a: (l, "\n".join(r[:r.rindex(" | ")] + " |" if r.startswith(JOURNAL_ANCHOR) else r for r in arc.split("\n"))),
    11: lambda l, a: (l, "\n".join(r.replace(SCOPE_ANCHOR + " ", "", 1) if r.startswith("Phạm vi:") and SCOPE_ANCHOR in r else r for r in a.split("\n"))),  # the «Phạm vi» line stands in the ARCHIVE
    12: lambda l, a: ("\n".join(KE_LINE.replace(CODE, CODE[:-1] + ("0" if CODE[-1] != "0" else "1"), 1) if r == KE_LINE else r for r in l.split("\n")), a),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: COUNTER_LINE == "| Lượt đã lấy khóa, tính dồn | 131 | Không |",
               "2": lambda: sum(1 for r in ARC_LINES if r.startswith(REVIEW_ANCHOR)) == 1,
               "3": lambda: sum(1 for r in led.split("\n") if r.startswith(RA32_ANCHOR)) == 1,
               "4": lambda: f"lần thứ 17 mở ở đầu lượt {NEXT_RR}" in VK_LINE,
               "5": lambda: HI and f"{facts['item']['floor']['collected']} phép thử thu thập" in FLOOR_LINE,
               "6": lambda: HI and sum(1 for r in mat.split("\n") if r.startswith(f"| {RUN} | `")) == 3,
               "7": lambda: HI and f"RESULT: {facts['item']['mutations']['killed']} of {facts['item']['mutations']['total']} mutations killed" in log(facts["item"]["mutations"]["log"]),
               "8": lambda: RA32_NOTE_LINE.endswith("Chỉ sau một lần rà 32; review 8 không đổi số này |"),
               "9": lambda: not HI and FLOOR_LINE == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Sàn test |"),
               "10": lambda: cells(row(ARC_LINES, JOURNAL_ANCHOR)) == 6,
               "11": lambda: SCOPE_ANCHOR in next(r for r in ARC_LINES if r.startswith("Phạm vi:") and SCOPE_ANCHOR in r),
               "12": lambda: HI and CODE in KE_LINE}[str(SEED)]()  # judged on the ORIGINAL texts and logs, before the fault is planted
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    if SEED == 7:
        # the fault goes into the mutation LOG of the workspace: the original bytes are put back when the tool ends, whatever it prints
        MUTLOGF = W / "logs" / facts["item"]["mutations"]["log"]
        ORIGINAL = MUTLOGF.read_bytes()
        atexit.register(lambda: MUTLOGF.write_bytes(ORIGINAL))
        MUTLOGF.write_text(log(facts["item"]["mutations"]["log"]).replace(
            f"RESULT: {facts['item']['mutations']['killed']} of {facts['item']['mutations']['total']} mutations killed",
            f"RESULT: {facts['item']['mutations']['killed'] - 1} of {facts['item']['mutations']['total']} mutations killed", 1), encoding="utf-8")
    else:
        led, arc = MUTATIONS[SEED](led, arc)  # once
    led_lines, arc_lines = led.split("\n"), arc.split("\n")
    # the seeded texts replace the SOURCES: every check below reads the seeded document, and the row constants are read again
    # from the seeded lines (an empty string when the seed removed the row), never from the original text
    led, arc = "\n".join(led_lines), "\n".join(arc_lines)
    LED_LINES, ARC_LINES = led_lines, arc_lines
    _first = lambda lines, prefix: next((r for r in lines if r.startswith(prefix)), "")  # noqa: E731
    COUNTER_LINE, RA32_NOTE_LINE, FLOOR_LINE, MS_LINE, CP_LINE, KE_LINE, VK_LINE = (
        _first(led_lines, p) for p in ("| Lượt đã lấy khóa, tính dồn |", "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Sàn test |", "| Milestone |",
                                       "**Checkpoint cho lượt kế", "| Kế tiếp |", "| Việc kế |"))
else:
    led_lines, arc_lines = LED_LINES, ARC_LINES

def checks():
    # --- Git --------------------------------------------------------------------------------------------------------------------------------
    chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
    subjects = [git("log", "-1", "--format=%s", x) for x in chain]
    if HI:
        check(f"two commits after {PREV} in the order item, records ({len(chain)})", len(chain) == 2 and subjects[0].startswith("AD-61 part one tests:")
              and subjects[1].startswith("AD-61 run 131 records:"))
        ITEMC, REC = chain[0][:7], chain[1][:7]
        check(f"item commit is {ITEMC} and carries exactly the three test files",
              ITEMC == CODE and sorted(git("show", "--name-only", "--format=", ITEMC).split()) == sorted(facts["files_item"]))
        check("the tree of the item commit equals the tree of the freeze marker's clone commit",
              subprocess.run(["git", "-C", str(repo), "rev-parse", f"{ITEMC}^{{tree}}"], capture_output=True, text=True, encoding="utf-8").stdout.strip()
              in [x.strip() for x in [log(f"{LB}-tree-equal.txt")]])
    else:
        check(f"one records commit on {PREV} and nothing else ({len(chain)})", len(chain) == 1 and subjects[0].startswith("AD-61 run 131 records:") and chain[0][:7] == PREV)
        REC = chain[0][:7]
    REC_FULL = git("rev-parse", "--short", "HEAD").strip()
    files = lambda x: sorted(git("show", "--name-only", "--format=", x).split())  # noqa: E731
    check(f"records commit touches only record documents (+matrix in the item shape) {files(REC)}",
          set(files(REC)) <= {"docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"}
          and "docs/AMC-AUTO-DEV-LEDGER.md" in files(REC) and "docs/AMC-AUTO-DEV-ARCHIVE.md" in files(REC)
          and (("docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md" in files(REC)) == HI))
    num = git("show", "--numstat", "--format=", REC).strip().split("\n")
    check(f"archive and matrix of the records commit only gain lines ({[n.split(chr(9))[0:2] for n in num]})",
          all(n.split("\t")[1] == "0" for n in num if n.split("\t")[2] in ("docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")))
    check(f"branch main, tree clean, no lab lock, backup == HEAD ({REC_FULL})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
          and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
          and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
    check("no migrate log and no fingerprint append log of this label exists (tests only: no append, no migrate)",
          not (W / "logs" / f"{LB}-lab-migrate.log").exists() and not list((W / "logs").glob(f"{LB}-fp-append*")))
    lockdoc = list(json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
    check("the runtime lock record keeps fingerprint 8102935b98cf no. 223 (no append)", len(lockdoc) == 223 and lockdoc[-1].startswith("8102935b98cf"))

    # --- the ledger: section 0 and «Lịch» -----------------------------------------------------------------------------------------------------
    counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
        "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
        "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
    check(f"counters {counters} (both since-counters reset by the review and the ra 32 of the head of this run)", counters == [131, 129, 2, 45 + TD, 0, 0])
    note8 = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
    check(f"the note of the review counter names review 16 at {AT} ngày {DAY}", note8 == f"Sau review quản trị lần thứ 16; review gần nhất ở đầu lượt {AT} ngày {DAY}")
    note32 = row(led_lines, "| Lượt có tiến triển từ lần rà 32 gần nhất |").split("|")[3].strip()
    check("the note of the ra-32 counter stays byte for byte", note32 == "Chỉ sau một lần rà 32; review 8 không đổi số này")
    lich = row(led_lines, "| Lịch |")
    check(f"«Lịch»: the review clause names 16 at {AT} ngày {DAY} and opens 17 at {NEXT_RR}",
          f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ 16), lần thứ 17 mở ở đầu lượt {NEXT_RR} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in lich)
    check(f"«Lịch»: the ra-32 clause names the fourth at {AT} ngày {DAY} and opens the fifth at {NEXT_R32}",
          f"lần rà 32 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ tư), lần kế ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in lich)
    check("«Lịch»: the totals in words read 131 and 129, the two latest runs are 130 and 131 with the release time, the streak reads «mười»",
          "Một trăm ba mươi mốt lượt định kỳ có khóa" in lich and "một trăm hai mươi chín lượt có tiến triển" in lich
          and f"trạng thái `{facts['app']['status']}` ở đầu lượt 130 và lượt 131 (lượt 131 mở lúc " in lich and f"nhả khóa lúc {facts['prev_release']}" in lich
          and f"lượt thứ {facts['ordinal_after'] and 'mười'} liên tiếp báo hoạt động trở lại" in lich)
    check(f"«Lịch»: the automation check day/time updated, the lockless tally word count {45 + TD}",
          f"(lần kiểm gần nhất {facts['day']} lúc {facts['app']['checked']})" in lich and (TD == 0 or f"{45 + TD} lượt không có khóa" in lich))
    check("«Lịch»: the parenthetical of the 1755-minute gap names the loop stop explicitly (counted repair)",
          "đi qua lần dừng của vòng lặp (bản thân lần dừng: từ 14:27 ngày 16/12/2026 đến 13:41 ngày 17/12/2026; ghi ở «Lượt trước»)" in lich)
    check("«Lịch»: the review clause keeps the delay rule and the schedule arithmetic of the library holds (17 = 131 + 8 - 0)",
          "lần thứ 17 mở ở đầu lượt 139 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in lich)

    # --- the ledger: the rows of section 0 and the review work --------------------------------------------------------------------------------
    ms = MS_LINE
    check("«Milestone»: the review list gains 16 and drops 12 (four entries)",
          "lần thứ 16 viết ở lượt " in ms and "lần thứ 13 ở lượt 06:26 ngày 15/12/2026 (lưu trữ phần A)." in ms
          and "lần thứ 12" not in ms[ms.index("Review quản trị sau tám lượt"):ms.index("(lưu trữ phần A)")])
    vk = row(led_lines, "| Việc kế |")
    check(f"«Việc kế»: the review clause says 16 written at run 131, 17 opens at {NEXT_RR}, the ra-32 fourth at 131 and the fifth at {NEXT_R32}",
          f"Review quản trị lần thứ 16 viết ở đầu lượt 131 (sau tám lượt có khóa kể từ review lần thứ 15, không lượt nào thất bại và không lượt không có khóa ở giữa), lần thứ 17 mở ở đầu lượt {NEXT_RR}" in vk
          and f"lần rà 32 lần thứ tư ở đầu lượt 131, lần kế (lần thứ năm) ở đầu lượt {NEXT_R32}" in vk)
    check("«Việc kế»: the ra-32 history carries the fourth at run 131 and the model list carries the r131.py entry once",
          "lần thứ ba ở đầu lượt 99: lộ trình giữ thứ tự. lần thứ tư ở đầu lượt 131: lộ trình giữ thứ tự" in vk.replace("; lần thứ tư", ". lần thứ tư") or "lần thứ tư ở đầu lượt 131: lộ trình giữ thứ tự" in vk)
    check("«Việc kế»: the r131.py model entry stands once and the r99.py entry stays",
          vk.count("`$W/tmp/r131.py` cho lượt có review 8 và lần rà 32 ở đầu lượt kèm phần một của AD-61") == 1 and vk.count("`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32") == 1)
    if HI:
        check(f"«Việc kế»: the plan says run 132 writes part two and names the item commit {CODE}",
              f"Việc kế: lượt 132 viết phần hai của `AD-61` (sự kiện audit của một tenant không lộ sang tenant khác; T-06, mức thấp)" in vk and f"phần một có phép thử ở `{CODE}`" in vk)
    else:
        check("«Việc kế»: the plan says run 132 writes part one (the no-item shape)",
              "Việc kế: lượt 132 viết phần một của `AD-61` (SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt; T-03, mức trung bình)" in vk and "phần một chưa sẵn sàng ở lượt này, không commit hạng mục" in vk)
    ke = KE_LINE
    check("«Kế tiếp»: the ra-32 list carries the fourth at this run's stamp and the tail segment names run 131",
          f"lần thứ tư ở lượt {AT} ngày {DAY}: lộ trình giữ thứ tự" in ke and f"; Lượt 131 ({AT}): review quản trị lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt (hai bộ đếm đặt lại)" in ke)
    check(f"«Hạng mục đang làm»: the plan moved to run 132 and names the shape",
          ("phần một có phép thử ở `" + CODE + "` từ lượt" in row(led_lines, "| Hạng mục đang làm |")) if HI
          else "phần một chưa sẵn sàng ở lượt này, dời sang lượt 132" in row(led_lines, "| Hạng mục đang làm |"))
    cp = CP_LINE
    check(f"the checkpoint: written at {AT} ngày {facts['write_day']}; the review/ra-32 sentences moved to 139 and 163 (the texts' notes in place, the old run-131 sentences gone)",
          cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {facts['write_day']}).**")
          and "ở đầu lượt 139 và 163" in cp and "Lần review 8 kế (lần thứ 16) ở đầu lượt 131" not in cp)
    check("the checkpoint: the priority names run 132 and the shape, the «Lịch» clause names runs 130 and 131 with the streak, the automation check moved to 132",
          "lượt 132" in cp[:2500] and f"active` ở đầu lượt 130 và lượt 131 (lượt thứ {facts['ordinal_after_words'] if 'ordinal_after_words' in facts else 'mười'} liên tiếp)" in cp
          and "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 132, không tự tạo lịch mới." in cp)
    check("the checkpoint: the stale PostgreSQL sentence is gone and the run-128 rerun stands once (counted repair)",
          "chưa chạy lại trên lab dựng lại" not in cp and "bộ PostgreSQL đầy đủ chạy lại ở lượt 128 (04:56 đến 05:47 ngày 18/12/2026 trên cây `b17a914`" in cp
          and "ghi ở dòng «Bộ đầy đủ có PostgreSQL»)." in cp)
    check("the checkpoint: the run-131 sentence (the texts' notes) stands once, «Bắt đầu bằng» names r131.py and the part, r78.py once",
          cp.count("Lượt 131 viết review quản trị lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt") == 1
          and "`$W/tmp/r131.py` (lượt có review 8 kèm lần rà 32 ở đầu lượt" in cp and cp.count("r78.py") == 1)
    prev_row = row(led_lines, "| Lượt trước |")
    check(f"«Lượt trước» names this run with its times and the shape",
          prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {facts['lock_at'][:5]} đến {AT}: `AD-61` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ 16 và lần rà 32 lần thứ tư viết ở đầu lượt"))
    check("«Lượt trước» carries the «Chỉ báo, chưa sửa» and «Bản đọc vẫn báo, chưa sửa» blocks of run 130",
          "Chỉ báo, chưa sửa (số đếm lại bằng lệnh ở lượt này):" in prev_row and "Bản đọc vẫn báo, chưa sửa:" in prev_row)
    check("«Lượt trước» reports the reader with its usage and no owner stop request",
          f"Sổ đọc trọn bởi một tác tử chỉ đọc ({facts['reader']['lines']} dòng; {facts['reader']['tokens']} token, {facts['reader']['tools']} lần dùng công cụ)" in prev_row
          and "không có yêu cầu dừng nào của chủ dự án trong sổ" in prev_row)
    check("«Lượt trước» says both time labels of the run-128 measurement were checked and both hold",
          "CẢ HAI đúng" in prev_row or "cả hai đúng" in prev_row)
    check("«Lượt trước» ends with the application schedule sentence",
          prev_row.rstrip().endswith(f"Ứng dụng báo lịch `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt |"))

    # --- the ledger: floors, fingerprint, lab, items -------------------------------------------------------------------------------------------
    fp_row = row(led_lines, "| Fingerprint runtime |")
    check("«Fingerprint runtime» stays byte for byte (no record in this run)",
          fp_row == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Fingerprint runtime |"))
    lab_row = row(led_lines, "| Lab |")
    check("«Lab» stays byte for byte (no up, no migrate, no version read)",
          lab_row == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Lab |"))
    if HI:
        D = facts["item"]["floor"]
        check(f"«Sàn test»: the new floor head at {CODE} ({D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}), the demoted run-130 head behind «Trước đó, lượt»",
              f"trên cây sạch `{CODE}` (phép thử của phần một AD-61" in FLOOR_LINE
              and f"{D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in FLOOR_LINE
              and f"sàn mới {D['collected']}, {D['passed']}, {D['skipped']}, {D['subtests']}" in FLOOR_LINE
              and f"thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua" in FLOOR_LINE
              and "Trước đó, lượt 02:49 ngày 18/12/2026 trên cây sạch `b850d68`" in FLOOR_LINE)
        kt = row(led_lines, "| Kiểm thử |")
        check(f"«Kiểm thử»: the new floor head at the item commit, parentheses balanced",
              f"Mặc định {D['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua" in kt and f"cây `{CODE}`" in kt and kt.count("(") == kt.count(")"))
        check("section 7: AD-61 stays IN_PROGRESS with the part-one progress and the remaining parts",
              row(led_lines, f"| AD-61 | ").endswith("| IN_PROGRESS |") and f"phần một có phép thử ở `{CODE}`" in row(led_lines, "| AD-61 | ")
              and "còn phần hai, phần ba, phần bốn và phần năm (chờ G-9)" in row(led_lines, "| AD-61 | "))
        t03 = row(led_lines, "| T-03 ·")
        check("the T-03 row of the blocker table carries the part-one progress",
              f"phần một có phép thử từ lượt {AT} ngày {DAY}" in t03 and "quét dòng 3 vẫn chưa có, chờ G-9" in t03)
    else:
        prev_floor = row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Sàn test |")
        prev_kt = row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Kiểm thử |")
        check("«Sàn test» stays byte for byte without the item commit (seed 9 edits it)", FLOOR_LINE == prev_floor)
        check("«Kiểm thử» stays byte for byte without the item commit", row(led_lines, "| Kiểm thử |") == prev_kt)
        check("section 7: AD-61 stays IN_PROGRESS and says part one moved to run 132",
              row(led_lines, "| AD-61 | ").endswith("| IN_PROGRESS |") and f"phần một chưa làm ở lượt này (các tệp phép thử chưa sẵn sàng khi lấy khóa), dời sang lượt 132" in row(led_lines, "| AD-61 | "))
        check("the T-03 row is untouched without the item commit",
              t03 := row(led_lines, "| T-03 ·") == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| T-03 ·"))
    itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
    tally = {}
    for r in itemrows:
        tally[r.rstrip().split("|")[-2].strip()] = tally.get(r.rstrip().split("|")[-2].strip(), 0) + 1
    check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 26, 32, 1, 3))
    check("«Hạng mục của vòng tự động» agrees with the tally", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 26, OPEN 32, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in led)

    # --- the sheet of AD-61 ---------------------------------------------------------------------------------------------------------------------
    sheet = led[led.index("### AD-61 · "):]
    sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
    prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
    prev_sheet_block = prev_led[prev_led.index("### AD-61 · "):]
    prev_sheet_block = prev_sheet_block[:prev_sheet_block.index("\n### ") if "\n### " in prev_sheet_block else len(prev_sheet_block)]
    grown = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in sheet.split("\n") if re.match(r"^\| \d+\. ", r)}
    grown_before = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in prev_sheet_block.split("\n") if re.match(r"^\| \d+\. ", r)}
    check("the sheet: only fields 5, 10, 11, 14 and 15 grew against the ledger of run 130",
          [n for n in grown if grown[n] != grown_before[n]] == ["5", "10", "11", "14", "15"])
    f10 = next(r for r in sheet.split("\n") if r.startswith("| 10. "))
    f11 = next(r for r in sheet.split("\n") if r.startswith("| 11. "))
    check(f"the sheet: field 10 grew {grown['10'] - grown_before['10']} chars within the cap of 700 whole-run growth (facts {facts['total_growth']['10']})",
          facts["total_growth"]["10"] <= 700 and grown["10"] - grown_before["10"] == facts["total_growth"]["10"])
    check(f"the sheet: field 11 grew {grown['11'] - grown_before['11']} chars within the cap of 500 whole-run growth (facts {facts['total_growth']['11']})",
          facts["total_growth"]["11"] <= 500 and grown["11"] - grown_before["11"] == facts["total_growth"]["11"])
    check("the sheet: field 15 says the handoff (item: part two at 132 / no-item: part one moves to 132)",
          ("Lượt 132 viết phần hai" if HI else f"DỜI SANG LƯỢT 132") in next(r for r in sheet.split("\n") if r.startswith("| 15. ")))
    check("the sheet: field 5 names the item commit (the head before the records commit)", (f"`main` tại `{git('rev-parse', CODE).strip()}`" if HI else f"`main` giữ `{git('rev-parse', PREV).strip()}`") in next(r for r in sheet.split("\n") if r.startswith("| 5. ")))

    # --- the archive: review block, journal, measurements ----------------------------------------------------------------------------------------
    check("the review block no. 16 stands ABOVE the block of review 15 (newest first), 12 lines, the ten points numbered",
          arc_lines[next(i for i, r in enumerate(arc_lines) if r.startswith(REVIEW_ANCHOR)) + 13].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 15)")
          and len([r for r in arc_lines[next(i for i, r in enumerate(arc_lines) if r.startswith(REVIEW_ANCHOR)):next(i for i, r in enumerate(arc_lines) if r.startswith(REVIEW_ANCHOR)) + 12] if r.strip()]) == 12
          and all(arc_lines[next(i for i, r in enumerate(arc_lines) if r.startswith(REVIEW_ANCHOR)) + 2 + n].startswith(f"{n + 1}. **") for n in range(10)))
    check("the review block: the «Phạm vi» says the strategy is in the fourth ra 32 of section 9 of this run",
          SCOPE_ANCHOR in next(r for r in arc_lines if r.startswith("Phạm vi:")))
    check(f"the journal: the row of run 131 on top ({cells(row(arc_lines, JOURNAL_ANCHOR))} cells), then run 130, no erratum row of run 131",
          cells(row(arc_lines, JOURNAL_ANCHOR)) == 6 and arc_lines[arc_lines.index(row(arc_lines, JOURNAL_ANCHOR)) + 1].startswith("| 2026-12-18, 11:20 đến 11:20 | AD-61 |")
          and sum(1 for r in arc_lines if "dòng đính chính ghi kèm sổ của lượt 131" in r) == 0)
    sec9 = [r[:30] for r in led_lines if r.startswith("**Rà 32")]
    check("section 9: the fourth ra-32 paragraph stands DIRECTLY after the third one (one blank line between)",
          len(sec9) == 4 and sec9[0].startswith("**Rà 32 (ghi ở lượt ") and sec9[1].startswith("**Rà 32 (lần thứ hai") and sec9[2].startswith("**Rà 32 (lần thứ ba")
          and sec9[3].startswith("**Rà 32 (lần thứ tư") and led_lines[led_lines.index(row(led_lines, "**Rà 32 (lần thứ ba")) + 1] == ""
          and led_lines[led_lines.index(row(led_lines, "**Rà 32 (lần thứ ba")) + 2].startswith("**Rà 32 (lần thứ tư"))  # chronological order: the fourth block right after the third
    if HI:
        D = facts["item"]
        check(f"the measurement row of part D (mutations and floor) stands once on top with the RESULT line and the floor",
              sum(1 for r in arc_lines if r.startswith(f"| Phép thử và đột biến của phần một của `AD-61` (")) == 1
              and f"RESULT: {D['mutations']['killed']} of {D['mutations']['total']} mutations killed; controls that stayed green: {D['mutations']['controls_green']} of {D['mutations']['controls_total']}" in
              [r for r in arc_lines if r.startswith(f"| Phép thử và đột biến của phần một của `AD-61` (")][0]
              and f"sàn mới, các phép thử mới của phần một thêm {D['floor']['delta']} phép thử |" in [r for r in arc_lines if r.startswith(f"| Phép thử và đột biến của phần một của `AD-61` (")][0])
        check("«Kế tiếp»: the segment of run 131 names the item commit, the two arms and the new floor",
              f"Lượt {RUN} ({AT}):" in KE_LINE and f"`{CODE}`" in KE_LINE and f"ba dòng ma trận; SQLite {D['sqlite'][0]} đạt {D['sqlite'][1]} bỏ qua, lab {D['lab'][0]} đạt; sàn mới {D['floor']['collected']}" in KE_LINE)
        matrix_rows = [r for r in mat.split("\n") if r.startswith(f"| {RUN} | `")]
        check(f"the matrix: three rows for run {RUN} citing the item commit, CRLF kept in the working tree",
              len(matrix_rows) == 3 and all(CODE in r for r in matrix_rows)
              and (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes().count(b"\r\n") == (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes().count(b"\n"))
        check("the matrix rows name the section «Dòng thêm bởi AD-19» label «3 (T-03, phần một)» and sit at its end",
              all("3 (T-03, phần một)" in r for r in matrix_rows)
              and mat.split("\n").index(matrix_rows[-1]) < mat.split("\n").index("## Kiểm lại"))
    else:
        check("the matrix is untouched without the item commit (no row of run 131)", not [r for r in mat.split("\n") if r.startswith(f"| {RUN} | `")])
        check("no measurement row of the item phases in part D", not [r for r in arc_lines if r.startswith(f"| Phép thử và đột biến của phần một của `AD-61` (")])
    check("the lessons file gained no lesson in this run (the last lesson is still the one of run 125)",
          [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1].endswith(".")
          and len([r for r in les.split("\n") if re.match(r"^\d+\. ", r)]) == len([r for r in git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md").split("\n") if re.match(r"^\d+\. ", r)]))

    # --- the logs against the ledger -------------------------------------------------------------------------------------------------------------
    if HI:
        D = facts["item"]
        d = log(f"{LB}-default-1.log")
        check(f"default log: tree {CODE} uncommitted=0, exit 0, the verdict {D['floor']['passed']} passed, {D['floor']['skipped']} skipped, {D['floor']['subtests']} subtests",
              d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
              and f"{D['floor']['passed']} passed, {D['floor']['skipped']} skipped, {D['floor']['subtests']} subtests passed" in d)
        check(f"sqlite targeted log: tree 88b5a33+items uncommitted=3, {D['sqlite'][0]} passed {D['sqlite'][1]} skipped, exit 0",
              log(f"{LB}-sqlite-1.log").split("\n")[0].startswith(f"tree 88b5a33+items uncommitted=3 | AD-61 part one tests, targeted tests on SQLite, AMC_TEST_PG unset, started ")
              and f"{D['sqlite'][0]} passed, {D['sqlite'][1]} skipped" in log(f"{LB}-sqlite-1.log") and "pytest exit=0" in log(f"{LB}-sqlite-1.log"))
        check(f"lab log: tree {CODE} uncommitted=0, {D['lab'][0]} passed, exit 0",
              log(f"{LB}-lab-1.log").split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | AD-61 part one tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started ")
              and f"{D['lab'][0]} passed" in log(f"{LB}-lab-1.log") and "pytest exit=0" in log(f"{LB}-lab-1.log"))
        check(f"mutation log: the RESULT line {D['mutations']['killed']} of {D['mutations']['total']} with {D['mutations']['controls_green']} of 3 controls, the tree unchanged, exit 0",
              f"RESULT: {D['mutations']['killed']} of {D['mutations']['total']} mutations killed; controls that stayed green: {D['mutations']['controls_green']} of 3" in log(D["mutations"]["log"])
              and "tree before the mutations: [] | after: []" in log(D["mutations"]["log"]) and "\nexit=0" in log(D["mutations"]["log"])
              and log(D["mutations"]["log"]).split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | mutations of part one of AD-61 on the lab (q131_mutate.py, scratch copies only), started "))
        check("ruff clean, the tree-equal file carries the repo tree, the committed-tree check APPROVED at 8102935b98cf",
              "All checks passed!" in log(f"{LB}-ruff.log") and log(f"{LB}-tree-equal.txt").strip() == git("rev-parse", f"{CODE}^{{tree}}").strip()
              and "RESULT: APPROVED" in log(f"{LB}-fp-committed.out") and "8102935b98cf" in log(f"{LB}-fp-committed.out"))
    else:
        check("no default, lab, mutation or sqlite log of this label exists (the no-item shape)",
              not list((W / "logs").glob(f"{LB}-default-*.log")) and not list((W / "logs").glob(f"{LB}-lab-*.log"))
              and not list((W / "logs").glob(f"{LB}-mut-lab-*.log")) and not list((W / "logs").glob(f"{LB}-sqlite-*.log")))
    check("the masked lock copy names AD-61 and the release log of run 130 carries «nhả khóa lúc»",
          "item=AD-61" in log(f"{LB}-lock.txt") and f"started={facts['lock_day']}T" in log(f"{LB}-lock.txt") and "nhả khóa lúc" in log("AD-61a-release.log"))
    check("model calls before and after: 0", "model calls before: 0" in log(f"{LB}-model-before.txt") and "model calls after: 0" in log(f"{LB}-model-after.txt"))
    check("the review facts, the ra32 facts and the verify log sit in evidence with exit=0",
          (W / "evidence" / "AD-61" / "review16-facts.json").exists() and (W / "evidence" / "AD-61" / "ra32-4-facts.json").exists()
          and "exit=0" in (W / "evidence" / "AD-61" / "review16-verify.log").read_text(encoding="utf-8"))
    check("the facts file agrees with the ledger: counters, head, shape, guard numbers", facts["counters_after"] == counters and facts["head"] == (CODE if HI else PREV)
          and facts["shape"] == ("item" if HI else "no-item"))
    check("the labels of run 130 are still in evidence (the closing reads them)", (W / "evidence" / "AD-61" / "labels-130.txt").exists())
    check("the usage JSON gives the reader without per_request (never None in the records)",
          "None" not in prev_row and f"{facts['reader']['tokens']} token" in prev_row)

if SEED:
    try:
        checks()
    except Exception as exc:  # a fault that removes a row makes the expected structure absent: that IS a red control
        OUT.append(f"RED  the seed-{SEED} fault broke a check: {type(exc).__name__}: {str(exc)[:140]}")
        RED += 1
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    print(f"RED seed {SEED}: {RED} of {len(OUT)} checks went red" if RED else f"seed {SEED}: NO CHECK WENT RED")
    sys.exit(0 if RED else 1)
checks()
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-61" / "spotcheck-131.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
