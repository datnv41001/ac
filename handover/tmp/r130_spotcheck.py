"""Run 130: spot check of the committed records against the facts file, Git and the repository (every needle comes from
closing-facts-130.json, the parent commit and the repo files; nothing typed by hand). With --seed=N ONE whole-line fault
is planted in memory first (never on the repository itself): 1 the section-7 row back to OPEN, 2 the counter of runs with
progress, 3 the cap of field 10 broken, 4 the journal row's item cell, 5 the carried decision item of «Lượt trước»,
6 the owner cell of the decision row, 7 the review/scan sentence of the checkpoint, 8 the opening line of the sheet,
9 the OPEN count of the item summary, 10 the consecutive-active ordinal of «Lượt trước» — and at least one check must go
RED. Usage: r130_spotcheck.py <repo> <W> [--seed=N]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 and sys.argv[3].startswith("--seed=") else 0
E = W / "evidence" / "AD-61"
F = json.loads((E / "closing-facts-130.json").read_text(encoding="utf-8"))
assert F["run"] == 130 and F["item"] == "AD-61", (F["run"], F["item"])
C, I, SHEETF = F["counters_after"], F["items"], F["sheet"]
assert C == [130, 128, 2, 45, 7, 31] and I["total"] == 62 and I["done"] == 26 and I["tally"]["IN_PROGRESS"] == 1, (C, I)
AT, DAY, LOCKDAY = F["at"], F["day"], F["lock_day"]
LOCK = F["lock"].split("T")[1][:5]
ITEM_ROW = re.compile(r"^\| (?:AD|XD)-\d+[a-z]? \| ")
NAMES = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"]
CITES = {
    "docs/PRODUCT_SPEC_V1.md:85": "SAA-05", "docs/PRODUCT_SPEC_V1.md:89": "SAA-09",
    "docs/PRODUCT_SPEC_V1.md:97": "AGY-03", "docs/PRODUCT_SPEC_V1.md:121": "MKT-14",
    "docs/AMC-THREAT-MODEL-STAGE3.md:139": "T-03", "docs/AMC-THREAT-MODEL-STAGE3.md:142": "T-06",
    "docs/AMC-THREAT-MODEL-STAGE3.md:124": "D-03", "docs/AMC-THREAT-MODEL-STAGE3.md:126": "D-05",
    "AGENTS.md:24": "Before implementation, the task owner records these fields",
    "AGENTS.md:42": "For an inapplicable field, record the reason",
    "AGENTS.md:60": "negative tests for cross-tenant and cross-brand IDOR",
    "AGENTS.md:69": "Definition of Done for each change", "AGENTS.md:71": "Before modifying code",
}


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


HEAD = git("rev-parse", "--short", "HEAD").strip()
PARENT = git("rev-parse", "--short", "HEAD~1").strip()
DOCS = {n: git("show", f"HEAD:{n}").replace("\r\n", "\n") for n in NAMES}
led, arc = DOCS[NAMES[0]], DOCS[NAMES[1]]
prev_led = git("show", f"HEAD~1:{NAMES[0]}").replace("\r\n", "\n")
TITLE = re.search(r"\| AD-61 \| \d+ · ([^|]+)\|", prev_led).group(1).strip()

if SEED:
    MUTATIONS = {
        1: lambda l, a: ("\n".join(r.replace(" | IN_PROGRESS |", " | OPEN |") if r.startswith("| AD-61 |") else r for r in l.split("\n")), a),
        2: lambda l, a: ("\n".join(r.replace(f"| Trong đó có tiến triển | {C[1]} |", f"| Trong đó có tiến triển | {C[1] - 1} |") for r in l.split("\n")), a),
        3: lambda l, a: ("\n".join((r[:-2] + "x" * PAD + " |") if (r.startswith("| 10. Acceptance criteria |") and AD61_SHEET[0] <= l.split("\n").index(r) <= AD61_SHEET[1]) else r for r in l.split("\n")), a),
        4: lambda l, a: (l, "\n".join(r.replace(f"| {LOCKDAY}, {LOCK} đến {AT} | AD-61 |", f"| {LOCKDAY}, {LOCK} đến {AT} | AD-60 |", 1) if r.startswith(f"| {LOCKDAY}, {LOCK} đến {AT} | AD-61 |") else r for r in a.split("\n"))),
        5: lambda l, a: ("\n".join(r.replace("cho ra 14 dòng (13 dòng trước một dòng của lượt 129)", "cho ra 12 dòng (11 dòng trước một dòng của lượt 129)") for r in l.split("\n")), a),
        6: lambda l, a: (l, "\n".join(r.replace("lượt mở này không đổi tệp mã nào | Vòng tự động |", "lượt mở này không đổi tệp mã nào | Chủ dự án |", 1) if r.startswith(f"| {DAY} | Mở `AD-61`") else r for r in a.split("\n"))),
        7: lambda l, a: ("\n".join(r.replace(f"Lần review 8 kế (lần thứ {F['next_review_no']}) ở đầu lượt {F['next_run']}", f"Lần review 8 kế (lần thứ {F['next_review_no']}) ở đầu lượt {F['next_run'] + 1}") for r in l.split("\n")), a),
        8: lambda l, a: ("\n".join(r for r in l.split("\n") if not r.startswith(f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `AD-61`.")), a),
        9: lambda l, a: ("\n".join(r.replace(f"DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 1", f"DONE {I['done']}, OPEN {I['tally']['OPEN'] + 1}, IN_PROGRESS 1") for r in l.split("\n")), a),
        10: lambda l, a: ("\n".join(r.replace("(lượt thứ chín liên tiếp báo hoạt động trở lại). |", "(lượt thứ tám liên tiếp báo hoạt động trở lại). |") for r in l.split("\n")), a),
    }
    assert SEED in MUTATIONS, SEED
    lines = led.split("\n")
    s8 = next(i for i, x in enumerate(lines) if x.startswith("### AD-61 · "))
    s9 = next(i for i, x in enumerate(lines[s8 + 1:], s8 + 1) if x.startswith("## "))
    AD61_SHEET = (s8, s9)
    f10 = next(x for x in lines[s8:s9] if x.startswith("| 10. Acceptance criteria |"))
    PAD = 700 - len(" | ".join(f10.rstrip()[2:-1].split(" | ")[1:])) + 20  # pad so the BODY exceeds the cap whatever its length (main session finding F18)
    assert PAD > 0
    led2, arc2 = MUTATIONS[SEED](led, arc)
    planted = {"1": "| AD-61 |" in led2 and any(r.startswith("| AD-61 |") and r.endswith(" | OPEN |") for r in led2.split("\n")),
               "2": f"| Trong đó có tiến triển | {C[1] - 1} |" in led2,
               "3": any(r.startswith("| 10. Acceptance criteria |") and len(" | ".join(r.rstrip()[2:-1].split(" | ")[1:])) > 700 for r in led2.split("\n")[s8:s9]),
               "4": f"| {LOCKDAY}, {LOCK} đến {AT} | AD-60 |" in arc2,
               "5": "cho ra 12 dòng" in led2,
               "6": "lượt mở này không đổi tệp mã nào | Chủ dự án |" in arc2,
               "7": f"Lần review 8 kế (lần thứ {F['next_review_no']}) ở đầu lượt {F['next_run'] + 1}" in led2,
               "8": f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã" not in led2,
               "9": f"DONE {I['done']}, OPEN {I['tally']['OPEN'] + 1}, IN_PROGRESS 1" in led2,
               "10": "(lượt thứ tám liên tiếp báo hoạt động trở lại). |" in led2}[str(SEED)]
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    led, arc = led2, arc2
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def row(doc_rows, prefix):
    hits = [r for r in doc_rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def cells(rowline):
    return [x.strip() for x in rowline.strip().strip("|").split("|")]


lines = led.split("\n")
rows = [line for line in lines if line.startswith("|")]
# A. Git
check("records commit on 7dbd3be with its subject", PARENT == "7dbd3be" and HEAD != PARENT
      and git("log", "-1", "--format=%s", "HEAD").startswith("AD-61 run 130 records"), PARENT)
changed = sorted(git("show", "--name-only", "--format=", "HEAD").split())
check("records commit touches exactly the two record documents", changed == sorted(NAMES), changed)
check("nothing uncommitted", git("status", "--porcelain").strip() == "", "")
# B. the ledger
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), C):
    check(f"counter {label}", cells(row(rows, f"| {label} |"))[1] == str(value), cells(row(rows, f"| {label} |"))[1])
check("«Lịch» names runs 129 and 130 active, the ninth consecutive", f"trạng thái `{F['app']['status']}` ở đầu lượt 129 và lượt 130 (lượt 130 mở lúc {LOCK}, {F['gap']} phút sau khi lượt 129 nhả khóa lúc {F['prev_release']}), lượt thứ chín liên tiếp" in row(rows, "| Lịch |"), "")
check("«Lịch» totals in words: 130 locked, 128 with progress", "Một trăm ba mươi lượt định kỳ có khóa tính đến lượt này; trong đó một trăm hai mươi tám lượt có tiến triển" in row(rows, "| Lịch |"), "")
check("«Lịch» keeps the review and scan clauses at run 131", "lần thứ 16 mở ở đầu lượt 131 " in row(rows, "| Lịch |") and "lần kế ở đầu lượt 131 " in row(rows, "| Lịch |"), "")
item = row(rows, "| AD-61 |")
check("the AD-61 row is IN_PROGRESS with the opening clause", item.rstrip().endswith("| IN_PROGRESS |")
      and f"mở bằng phiếu 15 trường ở mục 8 ở lượt 130 ({AT} ngày {DAY}), trước khi viết mã" in item, item[-120:])
items = [r for r in rows if ITEM_ROW.match(r)]
states = [r.rstrip().split("|")[-2].strip() for r in items]
summary = row(rows, "| Hạng mục của vòng tự động |")
check("section-7 tally equals the section-12 row", len(items) == 62 and states.count("DONE") == 26
      and summary == f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-61): DONE {states.count('DONE')}, OPEN {states.count('OPEN')}, IN_PROGRESS {states.count('IN_PROGRESS')}, BLOCKED {states.count('BLOCKED-OWNER')} (AD-35, AD-49, AD-50; chờ chủ dự án) |"
      and states.count("OPEN") == 32 and states.count("IN_PROGRESS") == 1, (len(items), states.count("OPEN"), states.count("IN_PROGRESS")))
s8 = next(i for i, x in enumerate(lines) if x.startswith("### AD-61 · "))
s35 = next(i for i, x in enumerate(lines) if x.startswith("### AD-35 · "))
s9 = next(i for i, x in enumerate(lines[s8 + 1:], s8 + 1) if x.startswith("## "))
sheetlines = lines[s8:s9]
fields = [l for l in sheetlines if re.match(r"^\| \d+\. ", l)]
check("the sheet of AD-61 stands in section 8, after the sheet of AD-35", s35 < s8 and len(fields) == 15
      and sheetlines[2].startswith(f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `AD-61`.")
      and lines[s8] == f"### AD-61 · {TITLE}", (s35, s8, len(fields)))


def body(number):
    return " | ".join(next(l for l in fields if l.startswith(f"| {number}. ")).rstrip()[2:-1].split(" | ")[1:])


check("the caps of fields 10 and 11 hold and equal the facts", len(body(10)) <= 700 and len(body(11)) <= 500
      and (len(body(10)), len(body(11))) == (SHEETF["field10"], SHEETF["field11"]), (len(body(10)), len(body(11))))
vk = row(rows, "| Việc kế |")
check("«Việc kế» carries the new plan sentence and the kept clauses", vk.count(f"Việc kế: lượt 131 mở bằng review quản trị lần thứ 16 và lần rà 32 lần thứ tư") == 1
      and "`AD-60` đóng ở mức L3 trong lab ở lượt 114" in vk and vk.count("12 quyết định ở lưu trữ phần B") == 1, "")
carried = F["carried"]
check("the carried closing counts of «Việc kế» hold after the swap", [vk.count(t) for t in ("ở lượt 09:45 ngày 13/12/2026", "ở lượt 11:07 ngày 13/12/2026", "ở lượt 14:04 ngày 13/12/2026")] == carried["ad070809"] == [2, 2, 2]
      and [vk.count(t) for t in ("ở lượt 10:37 ngày 14/12/2026", "ở lượt 04:25 ngày 14/12/2026", "22:21 ngày 15/12/2026")] == carried["ad575860"] == [2, 2, 2]
      and vk.count("lượt 15:21 ngày 13/12/2026") == carried["stage"] == 2, "")
check("the carried decision item still reads 14 rows naming AD-59", "cho ra 14 dòng (13 dòng trước một dòng của lượt 129)" in row(rows, "| Lượt trước |"), "")
check("the PostgreSQL sentence keeps one live place outside «Lượt trước»", sum(r.count("bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn") for r in rows if not r.startswith("| Lượt trước |")) == 1, "")
bidx = next(i for i, r in enumerate(rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))
bcols = len(re.sub(r"`[^`]*`", "", rows[bidx]).strip().strip("|").split("|"))
bbad = 0
for r in rows[bidx + 2:]:
    if not r.startswith("|"):
        break
    bbad += len(re.sub(r"`[^`]*`", "", r).strip().strip("|").split("|")) == bcols - 1
check("the blocker table keeps its carried 10 rows of 4 cells", bbad == 10, bbad)
check("«Lượt trước» describes run 130 and carries the blocks", row(rows, "| Lượt trước |").startswith(f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `AD-61` (mở, IN_PROGRESS), không gọi mô hình.")
      and "Chỉ báo, chưa sửa" in row(rows, "| Lượt trước |") and "Sửa trong lượt 129 nhờ bản đọc trọn sổ" in row(rows, "| Lượt trước |")
      and "Bản đọc vẫn báo, chưa sửa" in row(rows, "| Lượt trước |")
      and row(rows, "| Lượt trước |").rstrip().endswith("(lượt thứ chín liên tiếp báo hoạt động trở lại). |"), "")
check("«Hạng mục đang làm» names AD-61 in progress and run 131 next", row(rows, "| Hạng mục đang làm |").startswith(f"| Hạng mục đang làm | `AD-61` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY}")
      and "Việc kế: lượt 131 mở bằng review quản trị lần thứ 16" in row(rows, "| Hạng mục đang làm |")
      and "`AD-35` chờ chủ dự án" in row(rows, "| Hạng mục đang làm |") and "«từ chối phải có ghi chú»" in row(rows, "| Hạng mục đang làm |"), "")
cho = row(rows, "| Chờ chủ dự án |")
check("«Chờ chủ dự án» carries the caller-set times question (handed_over_at, closed_at, p_now)", "handed_over_at` của brief ở MKT-14 và `closed_at` của kỳ ở SAA-05 do người gọi đặt" in cho and "`dunning_run` của " in cho and "`p_now`" in cho
      and "hai giờ" not in cho, cho[-160:])
check("the sheet counts no «hai giờ do người gọi đặt» and names p_now in fields 7 and 15", not any("hai giờ do người gọi đặt" in l for l in lines[s8:s9])
      and any(l.startswith("| 7. ") and "`p_now` của `dunning_run`" in l for l in sheetlines)
      and any(l.startswith("| 15. ") and "(`handed_over_at`, `closed_at`, `p_now`)" in l for l in sheetlines), "")
knext = row(rows, "| Kế tiếp |")
check("«Kế tiếp» ends with the segment of run 130", knext.rstrip().endswith("dòng hạng mục sang IN_PROGRESS, không đổi mã, không chạy test |")
      and f"; Lượt 130 ({AT}): mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã" in knext, knext[-160:])
cp = [line for line in lines if line.startswith("**Checkpoint cho lượt kế")]
cp0 = cp[0] if cp else ""
check("checkpoint: written by this run, run 131 opens with review 16 and the fourth scan", len(cp) == 1
      and cp0.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 131 mở bằng review quản trị lần thứ 16")
      and "`AD-61` đang làm (IN_PROGRESS)" in cp0 and "Lượt 130 mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã" in cp0
      and cp0.index("Lượt 130 mở `AD-61`") < cp0.index("Lượt 129 đóng `AD-59`"), len(cp))
check("checkpoint: the tools and documents of run 131, the automation check moved to 131", "`$W/tmp/r99.py`" in cp0 and "`$W/tmp/r107.py`" in cp0
      and "tests/test_support_desk.py" in cp0 and "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 131," in cp0
      and "Lần review 8 kế (lần thứ 16) ở đầu lượt 131" in cp0 and "lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in cp0
      and "Sau `AD-61`: các hạng mục OPEN còn lại theo thứ tự bảng mục 7" in cp0, "")
check("the stale ordinals are gone ledger-wide", sum(r.count("lượt thứ tám liên tiếp") for r in lines) == 0
      and sum(r.count("lượt thứ chín liên tiếp") for r in lines) == 3, sum(r.count("lượt thứ chín liên tiếp") for r in lines))
# C. the archive
alines = arc.split("\n")
jh = next(i for i, line in enumerate(alines) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
top = alines[jh + 2]
check("journal row of run 130: first row, six cells, both ends", top.count(" | ") == 5
      and top.startswith(f"| {LOCKDAY}, {LOCK} đến {AT} | AD-61 | Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã")
      and top.rstrip().endswith("| Lượt 131: review quản trị lần thứ 16 và lần rà 32 lần thứ tư, rồi phần một của `AD-61` theo phiếu |"),
      f"{top.count(' | ')} separators")
check("journal row of run 129 directly below", alines[jh + 3].startswith("| 2026-12-18, 08:28 đến 08:28 | AD-59 |"), "")
dh = next(i for i, line in enumerate(alines) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
drow = alines[dh + 2]
check("decision row of run 130: first row, six cells, five parts and the G-9 waiting rule", len(drow.strip()[1:-1].split("|")) == 6
      and drow.startswith(f"| {DAY} | Mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã và chia hạng mục thành năm phần")
      and "quét dòng 3 cho mọi route — phần cuối, độ rộng theo G-9, ghi là chờ chủ dự án" in drow
      and drow.rstrip().endswith("| Vòng tự động |"), len(drow.strip()[1:-1].split("|")))
sh = next(i for i, line in enumerate(alines) if line.startswith("| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |"))
srows = [l for l in alines[sh + 2:] if re.match(r"^\| \d\d", l)][:3]
check("three source rows of run 130 at the top of part C, six cells each", len(srows) == 3 and all(l.startswith(f"| {DAY} | ") and l.count(" | ") == 5 for l in srows)
      and sum("docs/AMC-THREAT-MODEL-STAGE3.md" in l for l in srows) == 1 and sum("AMC-SECURITY-NEGATIVE-TEST-MATRIX.md" in l for l in srows) == 1
      and sum("001_sow.sql" in l for l in srows) == 1, len(srows))
numarc = git("diff", "--numstat", "HEAD~1", "HEAD", "--", NAMES[1]).split("\t")
check("the archive only gained lines", numarc[1] == "0", git("diff", "--numstat", "HEAD~1", "HEAD", "--", NAMES[1]).strip())
check("the lessons file is untouched by this run", git("show", f"HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n") == git("show", f"HEAD:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n"))
# D. the citations of field 4 still resolve; no token shape in the two documents
for key, needle in CITES.items():
    fname, lineno = key.rsplit(":", 1)
    text = git("show", f"HEAD:{fname}").replace("\r\n", "\n").split("\n")
    check(f"citation {key} still holds", needle in text[int(lineno) - 1], text[int(lineno) - 1][:80])
mx13 = git("show", "HEAD:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").replace("\r\n", "\n").split("\n")
check("matrix rows 13 and 19 and the upkeep rule still hold", "User-controlled IDs in request body" in mx13[12]
      and "Accidental error/trace/log response" in mx13[18] and "cập nhật ma trận ở đây" in mx13[253], "")
for doc in (led, arc):
    check("no token shape in a record document", not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", doc)
          and not re.search(r"postgres(ql)?://\S+:\S+@|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}", doc), "")
check("the evidence files of this run exist", (E / "closing-facts-130.json").exists() and (E / "guard-130.log").exists(), "")
# E. protected ledger sections untouched
before_sec, after_sec = {}, {}
for doc, target in ((git("show", f"HEAD~1:{NAMES[0]}").replace("\r\n", "\n").split("\n"), before_sec), (lines, after_sec)):
    name = "preamble"
    for line in doc:
        if line.startswith("## "):
            name = line
        target.setdefault(name, []).append(line)
protected = [n for n in before_sec if re.match(r"## (1|3|4|5|6|10)\. ", n)]
check("the protected ledger sections are identical to the parent", len(protected) == 6 and all(before_sec[n] == after_sec[n] for n in protected), protected)
bad = [r for r in results if not r[1]]
out = [f"run 130 spot check on Git HEAD {HEAD}: {len(results) - len(bad)} ok, {len(bad)} red"]
out += [f"RED   {name} | {str(detail)[:300]}" for name, _, detail in bad]
out += [f"ok    {name}" for name, ok, _ in results if ok]
text = "\n".join(out) + "\n"
sys.stdout.write(text if not SEED else "\n".join(out[:1 + len(bad)]) + "\n")
if not SEED:
    (E / "spotcheck-130.txt").write_text(text, encoding="utf-8", newline="\n")
sys.exit(0 if (bool(bad) if SEED else not bad) else 1)
