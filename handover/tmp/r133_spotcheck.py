"""Run 133: the spot check of the committed records of the run, by commands that share no code with r133.py (the reading is
done from Git, the logs, the facts file, the masked lock copy and the release log). Every check prints ok or RED. With
--seed=N the documents are given deliberate faults in memory first, ONE per run, planted on WHOLE lines (a mutated line
replaces the original line) and every seed asserts it is plantable on this ledger before the fault is applied; at least
one check must go RED, the last line of the output is the RED line at column 0, and the tool exits 0 in the seed mode
(a control that never fires proves nothing; a seed that cannot be planted is a faulty seed). Run 133 has no review at the
head: the review and ra-32 clauses are checked as UNCHANGED, and several seeds try to move them.
Seeds: 1 the counter of locked runs lowered, 2 the «since review» counter lowered, 3 the review clause of «Lịch» moved to
another run, 4 the plan of «Việc kế» names the part before (both shapes), 5 a floor number (item shape), 6 the two matrix rows lost (item
shape), 7 the mutation RESULT line altered (item shape), 8 the note of the «từ review 8» counter changed, 9 «Sàn test»
edited (no-item shape must keep it byte for byte), 10 the journal row loses a cell, 11 the automation-check sentence of the
checkpoint moved back, 12 the item commit hash in «Kế tiếp» altered (item shape), 13 the repaired sentence of the Docker risk row put back (both shapes).
Usage: r133_spotcheck.py <repo> <W> [--seed=N]"""
import atexit
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 and sys.argv[3].startswith("--seed=") else 0
OUT, RED = [], 0
RUN, PREV, LB = 133, "cef150e", "AD-61d"
NEXT_RR, NEXT_R32, NEXT = 139, 163, 133
REVIEW_NOTE = "Sau review quản trị lần thứ 16; review gần nhất ở đầu lượt 16:46 ngày 18/12/2026"
RA32_NOTE = "Chỉ sau một lần rà 32; review 8 không đổi số này"
REQUIREMENT = "8 (T-06, phần hai)"
MODEL133 = "`$W/tmp/r133.py` cho lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt ("
AUTOCHECK = "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 133, không tự tạo lịch mới."
WORDS = {2: "hai"}  # the sheet states the number of matrix rows in words; this run adds exactly two rows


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


def swap_line(lines, old, new):
    """Replace one occurrence of «old» inside the lines that hold it (the fault is planted on whole lines)."""
    return ["\n".join(r.replace(old, new, 1) if old in r else r for r in lines)]


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")
mat = git("show", "HEAD:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
log = lambda name: (W / "logs" / name).read_text(encoding="utf-8", errors="replace")  # noqa: E731
facts = json.loads((W / "evidence" / "AD-61" / "closing-facts-133.json").read_text(encoding="utf-8"))
HI = facts["has_item"]
AT, DAY, CODE = facts["at"], facts["day"], facts["head"]
WDAY = facts["write_day"]
TD = facts["tally_delta"]
LED_LINES, ARC_LINES = led.split("\n"), arc.split("\n")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
SINCE_LINE = row(LED_LINES, "| Lượt có tiến triển từ review 8 gần nhất |")
FLOOR_LINE = row(LED_LINES, "| Sàn test |")
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {facts['lock_at'][:5]} đến {AT} | AD-61 |"
CP_LINE = row(LED_LINES, "**Checkpoint cho lượt kế")
KE_LINE = row(LED_LINES, "| Kế tiếp |")
VK_LINE = row(LED_LINES, "| Việc kế |")
LICH_LINE = row(LED_LINES, "| Lịch |")


def lower_counter(line, label):
    return re.sub(rf"^(\| {re.escape(label)} \| )(\d+)( \|)", lambda m: f"{m.group(1)}{int(m.group(2)) - 1}{m.group(3)}", line, count=1)


def raised_floor():
    n = facts["item"]["floor"]["collected"]
    return FLOOR_LINE.replace(f"{n} phép thử thu thập", f"{n + 1} phép thử thu thập", 1)


# seed 4 names the plan of «Việc kế» one part back, in BOTH shapes (part three -> part two with the item commit, part two -> part one without it)
PLAN4 = f"Việc kế: lượt {NEXT} viết phần " + ("ba" if HI else "hai") + " của `AD-61`"
BACK4 = f"Việc kế: lượt {NEXT} viết phần " + ("hai" if HI else "một") + " của `AD-61`"
MUTATIONS = {
    1: lambda l, a, m: ("\n".join(lower_counter(COUNTER_LINE, "Lượt đã lấy khóa, tính dồn") if r == COUNTER_LINE else r for r in l.split("\n")), a, m),
    2: lambda l, a, m: ("\n".join(lower_counter(SINCE_LINE, "Lượt có tiến triển từ review 8 gần nhất") if r == SINCE_LINE else r for r in l.split("\n")), a, m),
    3: lambda l, a, m: ("\n".join(LICH_LINE.replace("lần thứ 17 mở ở đầu lượt 139", "lần thứ 17 mở ở đầu lượt 140", 1) if r == LICH_LINE else r for r in l.split("\n")), a, m),
    4: lambda l, a, m: ("\n".join(VK_LINE.replace(PLAN4, BACK4, 1) if r == VK_LINE else r for r in l.split("\n")), a, m),
    5: lambda l, a, m: ("\n".join(raised_floor() if r == FLOOR_LINE else r for r in l.split("\n")), a, m),
    6: lambda l, a, m: (l, a, "\n".join(r for r in mat.split("\n") if not r.startswith(f"| {RUN} | `"))),
    7: lambda l, a, m: (l, a, m),  # seed 7 mutates the mutation LOG below, not the documents
    8: lambda l, a, m: ("\n".join(SINCE_LINE.replace(REVIEW_NOTE, "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026", 1) if r == SINCE_LINE else r for r in l.split("\n")), a, m),
    9: lambda l, a, m: ("\n".join(FLOOR_LINE + " " if r == FLOOR_LINE else r for r in l.split("\n")), a, m),
    10: lambda l, a, m: (l, "\n".join(r[:r.rindex(" | ")] + " |" if r.startswith(JOURNAL_ANCHOR) else r for r in arc.split("\n")), m),
    11: lambda l, a, m: ("\n".join(CP_LINE.replace(AUTOCHECK, "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 133, không tự tạo lịch mới.", 1) if r == CP_LINE else r for r in l.split("\n")), a, m),
    12: lambda l, a, m: ("\n".join(KE_LINE.replace(f"phần hai của AD-61 có phép thử ở `{CODE}`", f"phần hai của AD-61 có phép thử ở `{CODE[:-1] + ('0' if CODE[-1] != '0' else '1')}`", 1) if r == KE_LINE else r for r in l.split("\n")), a, m),
    13: lambda l, a, m: ("\n".join(r.replace(facts["repairs"]["risk_docker"], "bộ PostgreSQL đầy đủ chưa chạy lại trên lab mới", 1) if r.startswith("| Docker Desktop bị «Reset to factory defaults»") else r for r in l.split("\n")), a, m),  # both shapes: a repair of the read undone
}
if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: COUNTER_LINE == "| Lượt đã lấy khóa, tính dồn | 133 | Không |",
               "2": lambda: SINCE_LINE == "| Lượt có tiến triển từ review 8 gần nhất | 1 | " + REVIEW_NOTE + " |",
               "3": lambda: "lần thứ 17 mở ở đầu lượt 139 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in LICH_LINE,
               "4": lambda: PLAN4 in VK_LINE,
               "5": lambda: HI and f"{facts['item']['floor']['collected']} phép thử thu thập" in FLOOR_LINE,
               "6": lambda: HI and sum(1 for r in mat.split("\n") if r.startswith(f"| {RUN} | `")) == 2,
               "7": lambda: HI and f"RESULT: {facts['item']['mutations']['killed']} of {facts['item']['mutations']['total']} mutations killed" in log(facts["item"]["mutations"]["log"]),
               "8": lambda: SINCE_LINE.endswith(REVIEW_NOTE + " |"),
               "9": lambda: not HI and FLOOR_LINE == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Sàn test |"),
               "10": lambda: cells(row(ARC_LINES, JOURNAL_ANCHOR)) == 6,
               "11": lambda: AUTOCHECK in CP_LINE,
               "12": lambda: HI and f"phần hai của AD-61 có phép thử ở `{CODE}`" in KE_LINE,
               "13": lambda: facts["repairs"]["risk_docker"] in row(LED_LINES, "| Docker Desktop bị «Reset to factory defaults»")}[str(SEED)]()  # judged on the ORIGINAL texts and logs, before the fault is planted
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    if SEED == 7:
        # the fault goes into the mutation LOG of the workspace: the original bytes are put back when the tool ends, whatever it prints
        led_lines, arc_lines = LED_LINES, ARC_LINES  # the documents stay the original ones (seed 7 must reach ITS check, not a NameError)
        MUTLOGF = W / "logs" / facts["item"]["mutations"]["log"]
        ORIGINAL = MUTLOGF.read_bytes()
        atexit.register(lambda: MUTLOGF.write_bytes(ORIGINAL))
        MUTLOGF.write_text(log(facts["item"]["mutations"]["log"]).replace(
            f"RESULT: {facts['item']['mutations']['killed']} of {facts['item']['mutations']['total']} mutations killed",
            f"RESULT: {facts['item']['mutations']['killed'] - 1} of {facts['item']['mutations']['total']} mutations killed", 1), encoding="utf-8")
    else:
        led, arc, mat = MUTATIONS[SEED](led, arc, mat)  # once
        led_lines, arc_lines = led.split("\n"), arc.split("\n")
        # the seeded texts replace the SOURCES: every check below reads the seeded document, and the row constants are read again
        # from the seeded lines (an empty string when the seed removed the row), never from the original text
        led, arc = "\n".join(led_lines), "\n".join(arc_lines)
        LED_LINES, ARC_LINES = led_lines, arc_lines
        _first = lambda lines, prefix: next((r for r in lines if r.startswith(prefix)), "")  # noqa: E731
        COUNTER_LINE, SINCE_LINE, FLOOR_LINE, CP_LINE, KE_LINE, VK_LINE, LICH_LINE = (
            _first(led_lines, p) for p in ("| Lượt đã lấy khóa, tính dồn |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Sàn test |",
                                           "**Checkpoint cho lượt kế", "| Kế tiếp |", "| Việc kế |", "| Lịch |"))
else:
    led_lines, arc_lines = LED_LINES, ARC_LINES


def checks():
    # --- Git --------------------------------------------------------------------------------------------------------------------------------
    chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
    subjects = [git("log", "-1", "--format=%s", x) for x in chain]
    if HI:
        check(f"two commits after {PREV} in the order item, records ({len(chain)})", len(chain) == 2 and subjects[0].startswith("AD-61 part two tests:")
              and subjects[1].startswith("AD-61 run 133 records:"))
        ITEMC, REC = chain[0][:7], chain[1][:7]
        check(f"item commit is {ITEMC} and carries exactly the one test file",
              ITEMC == CODE and sorted(git("show", "--name-only", "--format=", ITEMC).split()) == sorted(facts["files_item"]))
        check("the tree of the item commit equals the tree of the freeze marker's clone commit",
              git("rev-parse", f"{ITEMC}^{{tree}}").strip() == log(f"{LB}-tree-equal.txt").strip())
    else:
        check(f"one records commit on {PREV} and nothing else ({len(chain)})", len(chain) == 1 and subjects[0].startswith("AD-61 run 133 records:") and chain[0][:7] != PREV
              and git("rev-parse", f"{chain[0]}^").strip()[:7] == PREV)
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
    lockdoc = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
    check("the runtime lock record keeps fingerprint 8102935b98cf no. 223 (no append)", len(lockdoc) == 223 and lockdoc[-1].startswith("8102935b98cf"))

    # --- the ledger: section 0 and «Lịch» -----------------------------------------------------------------------------------------------------
    counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
        "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
        "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
    check(f"counters {counters} (no review at the head: both since-counters count this run)", counters == [133, 130, 2, 45 + TD, 1, 1])
    note8 = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
    check("the note of the review counter is unchanged (it names review 16 at the head of run 132)", note8 == REVIEW_NOTE)
    note32 = row(led_lines, "| Lượt có tiến triển từ lần rà 32 gần nhất |").split("|")[3].strip()
    check("the note of the ra-32 counter stays byte for byte", note32 == RA32_NOTE)
    lich = row(led_lines, "| Lịch |")
    check("«Lịch»: the review clause is unchanged (16 at the head of run 132, 17 opens at 139)",
          "review 8 gần nhất ở đầu lượt 16:46 ngày 18/12/2026 (lần thứ 16), lần thứ 17 mở ở đầu lượt 139 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in lich)
    check("«Lịch»: the ra-32 clause is unchanged (the fourth at the head of run 132, the fifth opens at 163)",
          "lần rà 32 gần nhất ở đầu lượt 16:46 ngày 18/12/2026 (lần thứ tư), lần kế ở đầu lượt 163 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in lich)
    check("«Lịch»: the totals in words read 133 and 130, the two latest runs are 132 and 133 with the release time, the streak is one more",
          "Một trăm ba mươi hai lượt định kỳ có khóa" in lich and "một trăm ba mươi lượt có tiến triển" in lich
          and f"trạng thái `{facts['app']['status']}` ở đầu lượt 132 và lượt 133 (lượt 133 mở lúc {facts['lock_at']}" in lich and f"nhả khóa lúc {facts['prev_release']}" in lich
          and f"lượt thứ {facts['ordinal_after_words']} liên tiếp báo hoạt động trở lại" in lich)
    check(f"«Lịch»: the automation check day/time updated, the lockless tally {45 + TD} ({TD} lockless runs folded)",
          f"(lần kiểm gần nhất {facts['checked_day'] if 'checked_day' in facts else WDAY} lúc {facts['app']['checked']})" in lich and (TD == 0 or "bốn mươi lăm lượt không có khóa" not in lich))
    check("«Lịch»: the parenthetical of the 1755-minute gap names the loop stop explicitly",
          "đi qua lần dừng của vòng lặp (bản thân lần dừng: từ 14:27 ngày 16/12/2026 đến 13:41 ngày 17/12/2026; ghi ở «Lượt trước»)" in lich)

    # --- the ledger: «Milestone», «Việc kế», «Kế tiếp», «Hạng mục đang làm» -----------------------------------------------------------------
    prev_led_lines = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
    ms = row(led_lines, "| Milestone |")
    check("«Milestone» stays byte for byte (no review, no ra 32 in this run)", ms == row(prev_led_lines, "| Milestone |"))
    vk = row(led_lines, "| Việc kế |")
    check("«Việc kế»: the review clause is unchanged (16 at run 132, 17 at 139, the fifth ra 32 at 163)",
          "Review quản trị lần thứ 16 viết ở đầu lượt 132 (" in vk and "lần thứ 17 mở ở đầu lượt 139 (" in vk and "lần kế (lần thứ năm) ở đầu lượt 163 (" in vk)
    check("«Việc kế»: the r133.py model entry stands once before the r132.py entry, the r99.py entry stays",
          vk.count(MODEL133) == 1 and vk.count("`$W/tmp/r132.py` cho lượt có review 8 và lần rà 32 ở đầu lượt kèm phần một của AD-61") == 1
          and vk.count("`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32") == 1 and vk.index(MODEL133) < vk.index("`$W/tmp/r132.py` cho lượt có review 8"))
    if HI:
        check(f"«Việc kế»: the plan says run {NEXT} writes part three and names both item commits",
              f"Việc kế: lượt {NEXT} viết phần ba của `AD-61` (thân phản hồi lỗi của route bốn module; T-06, mức thấp)" in vk and f"phần hai có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}" in vk
              and "phần một có phép thử ở `45abeb3` từ lượt 16:46 ngày 18/12/2026" in vk)
    else:
        check("«Việc kế»: the plan says run 133 writes part two (the no-item shape)",
              f"Việc kế: lượt {NEXT} viết phần hai của `AD-61` (sự kiện audit của một tenant không lộ sang tenant khác; T-06, mức thấp)" in vk and f"phần hai chưa sẵn sàng ở lượt {RUN}, không commit hạng mục" in vk)
    ke = KE_LINE
    check("«Kế tiếp»: the ra-32 list is unchanged (the fourth at the head of run 132) and the run-132 segment stands",
          "lần thứ tư ở lượt 16:46 ngày 18/12/2026: lộ trình giữ thứ tự" in ke and "Lượt 132 (16:46): review quản trị lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt (hai bộ đếm đặt lại)" in ke)
    if HI:
        D = facts["item"]
        check("«Kế tiếp»: the segment of run 133 names the item commit, the two arms, the mutations and the new floor",
              f"; Lượt {RUN} ({AT}): phần hai của AD-61 có phép thử ở `{CODE}` (" in ke and f"SQLite {D['sqlite'][0]} đạt {D['sqlite'][1]} bỏ qua, lab {D['lab'][0]} đạt; "
              f"{D['kills']} trên {D['total_mut']} đột biến bị bắt, {D['controls_green']} đối chứng xanh; sàn mới {D['floor']['collected']})" in ke)
    else:
        check("«Kế tiếp»: the segment of run 133 says no item commit (the no-item shape)",
              f"; Lượt {RUN} ({AT}): phép thử của phần hai chưa sẵn sàng, không commit hạng mục (phần hai dời sang lượt {NEXT})" in ke)
    hd = row(led_lines, "| Hạng mục đang làm |")
    if HI:
        check("«Hạng mục đang làm»: both parts with their commits, the plan moved to part three",
              f"phần hai có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}" in hd and "Phần một có phép thử ở `45abeb3` từ lượt 16:46 ngày 18/12/2026" in hd  # a sentence start in this row
              and f"Việc kế: lượt {NEXT} viết phần ba của `AD-61` (thân phản hồi lỗi của route bốn module) theo phiếu." in hd)
    else:
        check("«Hạng mục đang làm»: part two moves to run 133 (the no-item shape)",
              f"phần hai chưa sẵn sàng ở lượt {RUN}, dời sang lượt {NEXT}" in hd and f"Việc kế: lượt {NEXT} viết phần hai của `AD-61` (sự kiện audit giữa hai tenant) theo phiếu." in hd)

    # --- the checkpoint -------------------------------------------------------------------------------------------------------------------------
    cp = CP_LINE
    check(f"the checkpoint: written at {AT} ngày {WDAY}; the run-132 notes keep 139 and 163; the stale PostgreSQL sentence is gone",
          cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).**") and "ở đầu lượt 139 và 163" in cp and "chưa chạy lại trên lab dựng lại" not in cp)
    check("the checkpoint: the priority names the next part; the «Lịch» clause names runs 132 and 133 with the streak; the automation check moved to 133",
          cp[cp.index("Việc ưu tiên:"):].startswith(f"Việc ưu tiên: lượt {NEXT} viết phần " + ("ba" if HI else "hai") + " của `AD-61`")
          and f"`active` ở đầu lượt 132 và lượt {RUN} (lượt thứ {facts['ordinal_after_words']} liên tiếp)" in cp and AUTOCHECK in cp)
    check("the checkpoint: the run-128 rerun of the full PostgreSQL suite stands once",
          "bộ PostgreSQL đầy đủ chạy lại ở lượt 128 (04:56 đến 05:47 ngày 18/12/2026 trên cây `b17a914`" in cp and "ghi ở dòng «Bộ đầy đủ có PostgreSQL»)." in cp)
    check("the checkpoint: the notes of this run stand once; «Bắt đầu bằng» names r133.py and the part; r78.py once",
          cp.count(f"Lượt {RUN} " + (f"thêm phép thử của phần hai `AD-61` ở `{CODE}`" if HI else "không thêm được phép thử nào của phần hai `AD-61`")) == 1  # the second operand is an f-string too: `{CODE}` is filled
          and "Bắt đầu bằng: phiếu `AD-61` ở mục 8 (trường 8, 10 và 11 của phần " + ("ba" if HI else "hai") + "), `$W/tmp/r133.py` (lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt" in cp
          and cp.count(MODEL133) == 1 and cp.count("r78.py") == 1)
    if HI:
        check("the checkpoint: the sentence of the two parts names both; the test files to read first gain the hygiene file",
              f"phép thử của phần hai có từ lượt {AT} ngày {WDAY}; quyết định thiết kế ở lưu trữ phần B." in cp and "năm tệp phép thử `tests/test_error_response_hygiene.py`, `tests/test_support_desk.py`" in cp)

    prev_row = row(led_lines, "| Lượt trước |")
    check("«Lượt trước» names this run with its times and says that no review stood at its head",
          prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {facts['lock_at'][:5]} đến {AT}: `AD-61` (IN_PROGRESS), không gọi mô hình. Không có review ở đầu lượt này:")
          and f"lần thứ 17 và lần rà 32 lần thứ năm mở ở đầu lượt {NEXT_RR} và {NEXT_R32}" in prev_row)
    if HI:
        D = facts["item"]
        check("«Lượt trước» reports the item: commit, two arms, mutations, matrix rows, the new floor, where the tests stand",
              f"Phần hai của `AD-61` có phép thử ở `{CODE}`" in prev_row and f"SQLite {D['sqlite'][0]} đạt {D['sqlite'][1]} bỏ qua, PostgreSQL lab {D['lab'][0]} đạt" in prev_row
              and f"{D['kills']} trên {D['total_mut']} đột biến bị bắt" in prev_row and f"các phép thử mới của phần hai thêm {D['floor']['delta']} phép thử" in prev_row
              and "phép thử đọc ma trận của AD-19 chỉ nhận bốn tệp module" in prev_row)
    else:
        check("«Lượt trước» says part two was not ready (the no-item shape)",
              "Phép thử của phần hai của `AD-61` chưa sẵn sàng khi lấy khóa: không commit hạng mục" in prev_row and f"phần hai dời sang lượt {NEXT}" in prev_row)
    check("«Lượt trước» carries the «Chỉ báo, chưa sửa» block of run 132, the story tail of the read and the reader with its usage",
          "Chỉ báo, chưa sửa (số đếm lại bằng lệnh ở lượt này):" in prev_row and "Sửa trong lượt này nhờ bản đọc trọn sổ" in prev_row and "Mới báo ở lượt này, chưa sửa" in prev_row
          and f"Sổ đọc trọn bởi một tác tử chỉ đọc trước khi lấy khóa ({facts['reader']['lines']} dòng; {facts['reader']['tokens']} token" in prev_row
          and "không có yêu cầu dừng hay tạm dừng nào của chủ dự án trong sổ; các yêu cầu «không làm» thường trực của chủ dự án" in prev_row
          and f"({facts['read']['hold_total']} trừ {facts['read']['hold_progressive']}) lệch {facts['read']['hold_gap']} phút" in prev_row
          and f"số phút ghi cho lượt {facts['read']['hold_idle_run']} — chưa giải thích, chưa đối chiếu với log" in prev_row)
    check("«Lượt trước»: the one new report of run 132 moved into the standing list «Bản đọc vẫn báo, chưa sửa» (it stood in the part rewritten every run)",
          prev_row.count("hai quy ước đếm khác nhau của cửa sổ review") == 1
          and "Bản đọc vẫn báo, chưa sửa: hai quy ước đếm khác nhau của cửa sổ review" in prev_row and "Mới báo ở lượt này, chưa sửa: hai quy ước" not in prev_row)
    check("«Lượt trước» ends with the application schedule sentence",
          prev_row.rstrip().endswith(f"Ứng dụng báo lịch `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt |"))

    # --- the repairs of the read (three stale sentences) -------------------------------------------------------------------------
    RP = facts["repairs"]
    risk59, riskpg = row(led_lines, "| SAA-05 ở sandbox (AD-08, lượt 10:32):"), row(led_lines, "| Docker Desktop bị «Reset to factory defaults»")
    check("the three repairs of the read: «Việc kế» and the two risk rows end with their new sentences; each old sentence stands quoted once",
          vk.rstrip().endswith(RP["vk_tail"] + " |") and vk.count("xếp sau nhóm đó trừ khi chủ dự án đổi") == 1 and "đề xuất G-10 chờ chủ dự án; `AD-61` đang làm" in RP["vk_tail"]
          and risk59.rstrip().endswith(RP["risk_saa05"] + " |") and risk59.count("«còn mở»") == 1 and "còn mở (sửa ở lượt 99)" not in risk59
          and riskpg.rstrip().endswith(RP["risk_docker"] + " |") and riskpg.count("«chưa chạy lại trên lab mới»") == 1
          and f"đóng ở mức L3 trong lab ở lượt {facts['read']['ad59_closed_run']}" in RP["risk_saa05"] and f"chạy lại trên lab dựng lại ở lượt {facts['read']['pg_rerun_run']}" in RP["risk_docker"])

    def sec11(lines):
        h = next(i for i, r in enumerate(lines) if r.startswith("## 11. "))
        return lines[h:next(i for i in range(h + 1, len(lines)) if lines[i].startswith("## "))]

    a11, b11 = sec11(led_lines), sec11(prev_led_lines)
    differ = [x for x, y in zip(a11, b11) if x != y]
    allowed = ("| SAA-05 ở sandbox", "| Docker Desktop bị") + (("| T-06 ·",) if HI else ())  # the T-06 blocker row gains the progress of the item in the item shape
    check(f"section 11 (risks and blockers; not a protected section): same length, the two repaired rows{', the T-06 blocker row' if HI else ''} and nothing else differ ({len(differ)})",
          len(a11) == len(b11) and len(differ) == 2 + (1 if HI else 0) and all(x.startswith(allowed) for x in differ))
    tot = f"giữ khóa {facts['read']['hold_total']} phút"
    check("the two-minute difference of the lock minutes is recorded only: every row that names the total is unchanged",
          [r for r in led_lines if tot in r] == [r for r in prev_led_lines if tot in r] and len([r for r in led_lines if tot in r]) >= 1)

    # --- the ledger: floors, fingerprint, lab, items -------------------------------------------------------------------------------------------
    check("«Fingerprint runtime» stays byte for byte (no record in this run)", row(led_lines, "| Fingerprint runtime |") == row(prev_led_lines, "| Fingerprint runtime |"))
    check("«Lab» stays byte for byte (no up, no migrate, no version read)", row(led_lines, "| Lab |") == row(prev_led_lines, "| Lab |"))
    if HI:
        D = facts["item"]["floor"]
        check(f"«Sàn test»: the new floor head at {CODE} ({D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}), the demoted run-132 head behind «Trước đó, lượt»",
              f"trên cây sạch `{CODE}` (phép thử của phần hai AD-61 trong `{facts['files_item'][0]}`" in FLOOR_LINE
              and f"{D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in FLOOR_LINE
              and f"sàn mới {D['collected']}, {D['passed']}, {D['skipped']}, {D['subtests']}" in FLOOR_LINE
              and f"thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua" in FLOOR_LINE
              and "Trước đó, lượt 16:44 ngày 18/12/2026 trên cây sạch `45abeb3`" in FLOOR_LINE)
        kt = row(led_lines, "| Kiểm thử |")
        check("«Kiểm thử»: the new floor head at the item commit, parentheses balanced",
              f"Mặc định {D['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua" in kt and f"cây `{CODE}`" in kt and kt.count("(") == kt.count(")"))
        ad = row(led_lines, "| AD-61 | ")
        check("section 7: AD-61 stays IN_PROGRESS with both parts and the remaining ones",
              ad.endswith("còn phần ba, phần bốn và phần năm (chờ G-9) | IN_PROGRESS |") and f"phần hai có phép thử ở `{CODE}` (lượt {AT} ngày {WDAY}" in ad
              and "phần một có phép thử ở `45abeb3` (lượt 16:46 ngày 18/12/2026" in ad)
        t06 = row(led_lines, "| T-06 ·")
        check("the T-06 row of the blocker table carries the part-two progress and the matrix label",
              f"sự kiện audit của một tenant không lộ sang tenant khác có phép thử từ lượt {AT} ngày {DAY}" in t06 and REQUIREMENT in t06)
        t03 = row(led_lines, "| T-03 ·")
        check("the T-03 row is untouched in this run", t03 == row(prev_led_lines, "| T-03 ·"))
    else:
        check("«Sàn test» stays byte for byte without the item commit (seed 9 edits it)", FLOOR_LINE == row(prev_led_lines, "| Sàn test |"))
        check("«Kiểm thử» stays byte for byte without the item commit", row(led_lines, "| Kiểm thử |") == row(prev_led_lines, "| Kiểm thử |"))
        check("section 7: AD-61 stays IN_PROGRESS and says part two moved to run 133",
              row(led_lines, "| AD-61 | ").endswith("| IN_PROGRESS |") and f"phần hai chưa có phép thử ở lượt {RUN} (tệp phép thử chưa sẵn sàng khi lấy khóa), dời sang lượt {NEXT}" in row(led_lines, "| AD-61 | "))
        check("the T-06 and T-03 rows are untouched without the item commit",
              row(led_lines, "| T-06 ·") == row(prev_led_lines, "| T-06 ·") and row(led_lines, "| T-03 ·") == row(prev_led_lines, "| T-03 ·"))
    itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
    tally = {}
    for r in itemrows:
        tally[r.rstrip().split("|")[-2].strip()] = tally.get(r.rstrip().split("|")[-2].strip(), 0) + 1
    check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 26, 32, 1, 3))
    check("«Hạng mục của vòng tự động» is unchanged and agrees with the tally",
          row(led_lines, "| Hạng mục của vòng tự động |") == row(prev_led_lines, "| Hạng mục của vòng tự động |") and "DONE 26, OPEN 32, IN_PROGRESS 1, BLOCKED 3" in row(led_lines, "| Hạng mục của vòng tự động |"))

    # --- the sheet of AD-61 ---------------------------------------------------------------------------------------------------------------------
    sheet = led[led.index("### AD-61 · "):]
    sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
    prev_led = "\n".join(prev_led_lines)
    prev_sheet_block = prev_led[prev_led.index("### AD-61 · "):]
    prev_sheet_block = prev_sheet_block[:prev_sheet_block.index("\n### ") if "\n### " in prev_sheet_block else len(prev_sheet_block)]
    grown = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in sheet.split("\n") if re.match(r"^\| \d+\. ", r)}
    grown_before = {re.match(r"^\| (\d+)\. ", r).group(1): len(r) for r in prev_sheet_block.split("\n") if re.match(r"^\| \d+\. ", r)}
    check("the sheet: only fields 5, 10, 11, 14 and 15 grew against the ledger of run 132",
          [n for n in grown if grown[n] != grown_before[n]] == ["5", "10", "11", "14", "15"])
    f5 = next(r for r in sheet.split("\n") if r.startswith("| 5. "))
    f10 = next(r for r in sheet.split("\n") if r.startswith("| 10. "))
    f11 = next(r for r in sheet.split("\n") if r.startswith("| 11. "))
    f14 = next(r for r in sheet.split("\n") if r.startswith("| 14. "))
    f15 = next(r for r in sheet.split("\n") if r.startswith("| 15. "))
    check(f"the sheet: field 10 grew {grown['10'] - grown_before['10']} chars within the cap of 700 (facts {facts['total_growth']['10']})",
          facts["total_growth"]["10"] <= 700 and grown["10"] - grown_before["10"] == facts["total_growth"]["10"])
    check(f"the sheet: field 11 grew {grown['11'] - grown_before['11']} chars within the cap of 500 (facts {facts['total_growth']['11']})",
          facts["total_growth"]["11"] <= 500 and grown["11"] - grown_before["11"] == facts["total_growth"]["11"])
    check("the sheet: field 15 states the handoff (item: part three at 133 / no-item: part two moves to 133)",
          (f"Lượt {NEXT} viết phần ba (thân phản hồi lỗi của route bốn module" if HI else f"DỜI SANG LƯỢT {NEXT}") in f15 and f"Lượt {NEXT} viết phần " in f15)
    check("the sheet: field 5 names the head (the item commit / the records commit of run 132)",
          (f"`main` tại `{git('rev-parse', CODE).strip()}`" if HI else f"`main` giữ `{git('rev-parse', PREV).strip()}`") in f5)
    check("the sheet: field 14 names the evidence and the tools of this run",
          "closing-facts-133.json, labels-133.txt, hashes-133.txt, spotcheck-133.txt" in f14 and "`$W/tmp/r133.py`" in f14)
    if HI:
        check("the sheet: field 10 names the two matrix rows with their label; field 11 says where the tests stand",
              f"{WORDS[facts['item']['matrix_rows']]} dòng ma trận «{REQUIREMENT}» kèm lượt và commit" in f10 and "phép thử đọc ma trận chỉ nhận bốn tệp module" in f11  # the sheet writes the number in words
              and f"sàn mới {facts['item']['floor']['collected']} ({facts['item']['floor']['passed']} đạt, {facts['item']['floor']['skipped']} bỏ qua)" in f11)

    # --- the archive: review block, journal, measurements ----------------------------------------------------------------------------------------
    newest = next(r for r in arc_lines if r.startswith("**Review quản trị"))
    check("the newest review block of the archive is still no. 16 (no review in this run)", newest.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 16) · viết lúc 16:46 ngày 18/12/2026 ở đầu lượt 132 ("))
    jrow = row(arc_lines, JOURNAL_ANCHOR)
    check(f"the journal: the row of run 133 on top ({cells(jrow)} cells), then run 132, no erratum row of run 133",
          cells(jrow) == 6 and arc_lines[arc_lines.index(jrow) + 1].startswith("| 2026-12-18, 16:27 đến 16:46 | AD-61 |")
          and sum(1 for r in arc_lines if "dòng đính chính ghi kèm sổ của lượt 133" in r) == 0)
    check("the journal row says that no review stood at the head and names the next review and ra 32",
          "Không có review ở đầu lượt này" in jrow and f"lần thứ 17 và lần rà 32 lần thứ năm mở ở đầu lượt {NEXT_RR} và {NEXT_R32}" in jrow)
    ra32 = [r[:22] for r in led_lines if r.startswith("**Rà 32")]
    check("section 9: the four ra-32 blocks are unchanged (no ra 32 in this run)",
          len(ra32) == 4 and [r[:22] for r in prev_led_lines if r.startswith("**Rà 32")] == ra32)
    if HI:
        D = facts["item"]
        mrow = [r for r in arc_lines if r.startswith("| Phép thử và đột biến của phần hai của `AD-61` (")]
        check("the measurement row of part D (mutations and floor) stands once on top with the RESULT line and the floor",
              len(mrow) == 1 and f"RESULT: {D['mutations']['killed']} of {D['mutations']['total']} mutations killed; controls that stayed green: {D['mutations']['controls_green']} of {D['mutations']['controls_total']}" in mrow[0]
              and f"sàn mới, các phép thử mới của phần hai thêm {D['floor']['delta']} phép thử |" in mrow[0] and f"được commit ở `{CODE}`; lượt {AT} ngày {WDAY} |" in mrow[0])
        matrix_rows = [r for r in mat.split("\n") if r.startswith(f"| {RUN} | `")]
        mraw = (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes()
        check(f"the matrix: two rows for run {RUN} citing the item commit with the label «{REQUIREMENT}», at the end of the AD-19 section, CRLF kept",
              len(matrix_rows) == 2 and all(CODE in r and REQUIREMENT in r for r in matrix_rows)
              and mat.split("\n").index(matrix_rows[-1]) < mat.split("\n").index("## Kiểm lại") and mraw.count(b"\r\n") == mraw.count(b"\n"))
        check("the matrix rows lead to the two new tests of the file of the first module (the reader of the matrix accepts the four module files only)",
              sorted(re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", "\n".join(matrix_rows))) == sorted((facts["files_item"][0], t.split("::")[1]) for t in facts["tests_item"]))
    else:
        check("the matrix is untouched without the item commit (no row of run 133)", not [r for r in mat.split("\n") if r.startswith(f"| {RUN} | `")])
        check("no measurement row of the item phases in part D", not [r for r in arc_lines if r.startswith("| Phép thử và đột biến của phần hai của `AD-61` (")])
    check("the lessons file gained no lesson in this run",
          len([r for r in les.split("\n") if re.match(r"^\d+\. ", r)]) == len([r for r in git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md").split("\n") if re.match(r"^\d+\. ", r)]))

    # --- the logs against the ledger -------------------------------------------------------------------------------------------------------------
    if HI:
        D = facts["item"]
        d = log(f"{LB}-default-1.log")
        check(f"default log: tree {CODE} uncommitted=0, exit 0, the verdict {D['floor']['passed']} passed, {D['floor']['skipped']} skipped, {D['floor']['subtests']} subtests",
              d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
              and f"{D['floor']['passed']} passed, {D['floor']['skipped']} skipped, {D['floor']['subtests']} subtests passed" in d)
        s = log(f"{LB}-sqlite-1.log")
        check(f"sqlite targeted log: tree {PREV}+items uncommitted=1, {D['sqlite'][0]} passed {D['sqlite'][1]} skipped, exit 0",
              s.split("\n")[0].startswith(f"tree {PREV}+items uncommitted=1 | AD-61 part two tests, targeted tests on SQLite, AMC_TEST_PG unset, started ")
              and f"{D['sqlite'][0]} passed, {D['sqlite'][1]} skipped" in s and "pytest exit=0" in s)
        l = log(f"{LB}-lab-1.log")
        check(f"lab log: tree {CODE} uncommitted=0, {D['lab'][0]} passed, exit 0",
              l.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | AD-61 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started ")
              and f"{D['lab'][0]} passed" in l and "pytest exit=0" in l)
        mt = log(D["mutations"]["log"])
        check(f"mutation log: the RESULT line {D['mutations']['killed']} of {D['mutations']['total']} with {D['mutations']['controls_green']} of {D['mutations']['controls_total']} controls, the tree unchanged, exit 0",
              f"RESULT: {D['mutations']['killed']} of {D['mutations']['total']} mutations killed; controls that stayed green: {D['mutations']['controls_green']} of {D['mutations']['controls_total']}" in mt
              and "tree before the mutations: [] | after: []" in mt and "\nexit=0" in mt and "scratch copies left under amc_test_r133%: 0" in mt
              and mt.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | mutations of part two of AD-61 (q133_mutate.py, scratch copies only), started "))
        check("ruff clean, the tree-equal file carries the repo tree, the committed-tree check APPROVED at 8102935b98cf",
              "All checks passed!" in log(f"{LB}-ruff.log") and log(f"{LB}-tree-equal.txt").strip() == git("rev-parse", f"{CODE}^{{tree}}").strip()
              and "RESULT: APPROVED" in log(f"{LB}-fp-committed.out") and "8102935b98cf" in log(f"{LB}-fp-committed.out"))
    else:
        check("no default, lab, mutation or sqlite log of this label exists (the no-item shape)",
              not list((W / "logs").glob(f"{LB}-default-*.log")) and not list((W / "logs").glob(f"{LB}-lab-*.log"))
              and not list((W / "logs").glob(f"{LB}-mut-lab-*.log")) and not list((W / "logs").glob(f"{LB}-sqlite-*.log")))
    check("the masked lock copy names AD-61 and the release log of run 132 carries «nhả khóa lúc»",
          "item=AD-61" in log(f"{LB}-lock.txt") and f"started={facts['lock_day']}T" in log(f"{LB}-lock.txt") and "nhả khóa lúc" in log("AD-61c-release.log"))
    check("model calls before and after: 0", "model calls before: 0" in log(f"{LB}-model-before.txt") and "model calls after: 0" in log(f"{LB}-model-after.txt"))
    check("the facts file agrees with the ledger: counters, head, shape, the schedule and the matrix label",
          facts["counters_after"] == counters and facts["head"] == (CODE if HI else PREV) and facts["shape"] == ("item" if HI else "no-item")
          and facts["schedule"]["next_review_run"] == NEXT_RR and facts["schedule"]["next_r32"] == NEXT_R32 and facts["requirement"] == REQUIREMENT)
    check("the labels of run 132 are still in evidence", (W / "evidence" / "AD-61" / "labels-132.txt").exists())
    check("the usage JSON gives the reader; «None» never reached the ledger", "None" not in prev_row and f"{facts['reader']['tokens']} token" in prev_row)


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
(W / "evidence" / "AD-61" / "spotcheck-133.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
