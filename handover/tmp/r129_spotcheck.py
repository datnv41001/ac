"""Run 129: spot check of the committed records against the facts file, Git and the logs (every needle is built from
closing-facts-129.json, closing-facts-128.json, Git and the logs; nothing typed by hand). With --seed=N ONE whole-line
fault is planted in memory first (1: the section-7 row back to IN_PROGRESS, 2: the counter of runs with progress,
3: the closing sentence of the item row, 4: the journal row of run 129, 5: the carried decision item of «Lượt trước»,
6: the tail of field 10 in the archived sheet, 7: the priority sentence of the checkpoint, 8: the section-11 repair,
9: the measurement row, 10: the classification sentence in the section-11 row) and at least one check must go RED.
Usage: r129_spotcheck.py <repo> <W> [--seed=N]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 and sys.argv[3].startswith("--seed=") else 0
E = W / "evidence" / "AD-59"
F = json.loads((E / "closing-facts-129.json").read_text(encoding="utf-8"))
F128 = json.loads((E / "closing-facts-128.json").read_text(encoding="utf-8"))
assert F["run"] == 129 and F128["run"] == 128 and F["measure"]["run"] == 128, (F["run"], F128["run"])
PG, JL, D, C, I, F10 = F["measure"]["pg"], F["measure"]["journeys"], F["docs"], F["counters_after"], F["items"], F["field10"]
CODE, MEASURE, PREV, FLOOR_TREE = F["code"], F["measure"]["tree"], F["prev"], F["floor_tree"]
assert F["floor"] == [1319, 798, 521, 43] and F["measure"]["run"] == 128, F["floor"]
NAMES = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


HEAD = git("rev-parse", "--short", "HEAD").strip()
PARENT = git("rev-parse", "--short", "HEAD~1").strip()
DOCS = {n: git("show", f"HEAD:{n}").replace("\r\n", "\n") for n in NAMES}
led, arc, les = DOCS[NAMES[0]], DOCS[NAMES[1]], DOCS[NAMES[2]]
AT, DAY = F["at"], F["day"]
_LM = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d)", F["lock"])
assert _LM, F["lock"]
LOCKDAY, LOCK = _LM.group(1), _LM.group(2)
PA, PN = F["probe_seq"]["immediate_failed"], F["probe_seq"]["captures"]
ROW_CLASS = (f"lỗi thời điểm đo của phép kiểm — chạy lại đúng các bước của hành trình có ghi số ở phần chuẩn bị của lượt 129: phép đo tương phản "
             f"ngay sau khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong, lỗi {PA} trên {PN} lần")
LP_CLASS = f"lỗi thời điểm đo của phép kiểm — {PA} trên {PN} lần ngay sau khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong, {PN} trên {PN} đạt sau 1,5 s"
if SEED:
    MUTATIONS = {
        1: lambda l, a: ("\n".join(r.replace(" | DONE |", " | IN_PROGRESS |") if r.startswith("| AD-59 |") else r for r in l.split("\n")), a),
        2: lambda l, a: ("\n".join(r.replace("| Trong đó có tiến triển | 127 |", "| Trong đó có tiến triển | 126 |") for r in l.split("\n")), a),
        3: lambda l, a: ("\n".join(r.replace(f"đóng ở mức L3 trong lab trên hai số đo của lượt 128", "đóng ở mức L3 trong lab trên hai số đo của lượt 113") for r in l.split("\n")), a),
        4: lambda l, a: (l, "\n".join(r.replace(f"| {F['lock_day']}, {LOCK} đến {AT} | AD-59 |", f"| {F['lock_day']}, {LOCK} đến {AT} | AD-58 |") if r.startswith(f"| {F['lock_day']}, {LOCK} đến {AT} | AD-59 | Đóng") else r for r in a.split("\n"))),
        5: lambda l, a: ("\n".join(r.replace(f"cho ra 14 dòng (13 dòng trước một dòng của lượt 129)", "cho ra 12 dòng (11 dòng trước một dòng của lượt 129)") for r in l.split("\n")), a),
        6: lambda l, a: (l, "\n".join(r.replace(f"Đóng ở mức L3 trong lab ở lượt 129 ({AT} ngày {DAY})", "Đóng ở mức L2 trong môi trường phát triển") if r.startswith("| 10. Acceptance criteria |") else r for r in a.split("\n"))),
        7: lambda l, a: ("\n".join(r.replace(f"Việc ưu tiên: lượt 130 mở `AD-61`", "Việc ưu tiên: lượt 131 mở `AD-61`") for r in l.split("\n")), a),
        8: lambda l, a: ("\n".join(r.replace("Bốn hành trình từng đỏ ở nhánh lab vì kiểm độ tương phản", "Ba hành trình đỏ ở nhánh lab vì kiểm độ tương phản")
                                     if r.startswith("| Bốn hành trình từng đỏ") else r for r in l.split("\n")), a),
        9: lambda l, a: (l, "\n".join(r.replace(f"dùng để đóng `AD-59` ở lượt 129 ({AT} ngày {DAY})", "dùng để đóng `AD-60` ở lượt 114") if r.startswith("| Bộ PostgreSQL đầy đủ") else r for r in a.split("\n"))),
        10: lambda l, a: ("\n".join(re.sub(r"lỗi thời điểm đo của phép kiểm — [^;]*", "nguyên nhân chưa xác định", r) if "phân loại ở lượt" in r else r for r in l.split("\n")), a),
    }
    assert SEED in MUTATIONS, SEED
    led2, arc2 = MUTATIONS[SEED](led, arc)
    planted = {"1": "| AD-59 |" in led2 and any("IN_PROGRESS |" in r and r.startswith("| AD-59 |") for r in led2.split("\n")),
               "2": "| Trong đó có tiến triển | 126 |" in led2, "3": "hai số đo của lượt 113" in led2,
               "4": f"| {F['lock_day']}, {LOCK} đến {AT} | AD-58 |" in arc2, "5": "cho ra 12 dòng" in led2,
               "6": "Đóng ở mức L2 trong môi trường phát triển" in arc2, "7": "Việc ưu tiên: lượt 131 mở `AD-61`" in led2,
               "8": "Ba hành trình đỏ ở nhánh lab vì kiểm độ tương phản" in led2, "9": "dùng để đóng `AD-60` ở lượt 114" in arc2,
               "10": "nguyên nhân chưa xác định" in led2}[str(SEED)]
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


rows = [line for line in led.split("\n") if line.startswith("|")]
# A. the ledger
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), C):
    check(f"counter {label}", cells(row(rows, f"| {label} |"))[1] == str(value), cells(row(rows, f"| {label} |"))[1])
lich = row(rows, "| Lịch |")
for needle in (f"(lần kiểm gần nhất {DAY} lúc {F['app']['checked']})", f"ở đầu lượt 128 và lượt 129 (lượt 129 mở lúc {LOCK}, {F['gap']} phút sau khi lượt 128 nhả khóa lúc {F['prev_release']})",
               "lượt thứ tám liên tiếp", "Một trăm hai mươi chín lượt định kỳ có khóa tính đến lượt này; trong đó một trăm hai mươi bảy lượt có tiến triển"):
    check(f"«Lịch» holds {needle[:52]}", needle in lich)
items = [r for r in rows if re.match(ITEM_ROW, r)]
states = [r.rstrip().split("|")[-2].strip() for r in items]
check("items: 62 rows, 26 DONE, none IN_PROGRESS, 3 BLOCKED-OWNER", len(items) == I["total"] and states.count("DONE") == I["done"] and "IN_PROGRESS" not in states and states.count("BLOCKED-OWNER") == 3
      and [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")] == ["AD-35", "AD-49", "AD-50"], (len(items), states.count("DONE"), states.count("BLOCKED-OWNER")))
item = row(rows, "| AD-59 |")
check("item row is DONE with the closing", item.rstrip().endswith("phiếu và thách thức phản biện ở lưu trữ phần E | DONE |") and f"lượt 129 ({AT} ngày {DAY}): đóng ở mức L3 trong lab trên hai số đo của lượt 128" in item
      and f"ba tài liệu của hạng mục ở `{CODE}`" in item, item[-160:])
check("item count row", row(rows, "| Hạng mục của vòng tự động |") == f"| Hạng mục của vòng tự động | {I['total']} hạng mục (AD-00 đến AD-61): DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 0, BLOCKED {I['tally']['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |", row(rows, "| Hạng mục của vòng tự động |"))
m3 = [line for line in led.split("\n") if line.startswith("**M3 chốt lúc 01:00 ngày")]
check("M3 paragraph names AD-59 closed and AD-61 current", len(m3) == 1 and f"AD-59 (phần ngoài tín hiệu nghiệm thu của SAA-05 trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là AD-61" in m3[0], len(m3))
check("«Giai đoạn» names AD-59 closed and AD-61 current", f"đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là AD-61; phần còn lại của M2 chờ chủ dự án" in row(rows, "| Giai đoạn |"))
conr = next((r for r in rows if r.startswith("| Bốn hành trình từng đỏ")), "")
check("section-11 contrast row carries the repair and the classification", len(conr) > 0 and conr.count("`") >= 8
      and ROW_CLASS in conr and "nguyên nhân chưa xác định" not in conr
      and "ba hành trình còn lại cùng dấu hiệu nhưng chưa đo lại; chưa sửa" in conr, conr[:80])
check("the SAA-05 risk row no longer calls AD-59 open", "(còn mở)" not in [r for r in rows if "hạng mục AD-59" in r and "phần ngoài tín hiệu nghiệm thu của module" in r][0], "")
billing = row(rows, "| Hành trình `tests/browser_billing.py` bước 4:")
check("the billing-journeys row says all five green in run 128", "lượt 128 trên nhánh lab (một tiến trình tuần tự, sau bộ PostgreSQL): phép thử của tệp này đạt" in billing, billing[-120:])
check("the duration row of the full suite stands as run 128 wrote it", f"3022 s ở lần gần nhất, lượt 128 ngày {F128['day']}" in row(rows, "| Bộ test đầy đủ trên PostgreSQL mất khoảng"), "")
check("«Kiểm thử» moved the AD-59 sheet pointer to the archive", "phiếu AD-59 ở mục 8" not in row(rows, "| Kiểm thử |") and "AD-57, AD-58, AD-59 và AD-60, nay ở lưu trữ phần E" in row(rows, "| Kiểm thử |"), "")
prev = row(rows, "| Lượt trước |")
check("«Lượt trước» describes this run", prev.startswith(f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `AD-59` (đóng ở mức L3 trong lab), không gọi mô hình. Lượt ghi của lần đóng")
      and f"cho ra 14 dòng (13 dòng trước một dòng của lượt 129)" in prev and "Chỉ báo, chưa sửa" in prev and LP_CLASS in prev
      and "trường 6 của phiếu AD-59 có câu trang cho phần một và phần ba (2 chỗ) nhưng chưa có cho phần hai" not in prev, prev[:200])
hd = row(rows, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: no item in progress, run 130 next", hd.startswith("| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `AD-59`") and f"ba tài liệu ở `{CODE}`" in hd
      and "Việc kế: lượt 130 mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã" in hd and "mục tiêu SQLite" not in hd, "")
vk = row(rows, "| Việc kế |")
check("«Việc kế» names run 130 and AD-59 closed", vk.count("Việc kế: lượt 130 mở `AD-61`") == 1 and f"`AD-59` đóng ở mức L3 trong lab ở lượt 129 ({AT} ngày {DAY}; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E)" in vk
      and "lượt 129 là lượt ghi đóng" not in vk)
knext = row(rows, "| Kế tiếp |")
check("«Kế tiếp» ends with this run", knext.rstrip().endswith("không chạy lại test |") and f"; Lượt 129 ({AT}): đóng `AD-59` ở mức L3 trong lab trên hai số đo của lượt 128 (ba tài liệu ở `{CODE}`; phiếu sang lưu trữ phần E kèm kết quả và thách thức phản biện)" in knext, knext[-200:])
cp = [line for line in led.split("\n") if line.startswith("**Checkpoint cho lượt kế")]
check("checkpoint head names run 130", len(cp) == 1 and cp[0].startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 130 mở `AD-61`") and "đang IN_PROGRESS" not in cp[0] and "lượt 129 là lượt ghi đóng" not in cp[0] and "`AD-59` đang làm" not in cp[0], len(cp))
check("checkpoint cites the tool of this run before the run-128 sentence", "Lượt 129 đóng `AD-59` ở mức L3 trong lab trên hai số đo của lượt 128" in cp[0]
      and cp[0].index("Lượt 129 đóng `AD-59` ở mức L3 trong lab trên hai số đo của lượt 128") < cp[0].index("Lượt 128 đo hai nhánh của lần đóng")
      and "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 130," in cp[0] and "`$W/tmp/r129.py`" in cp[0]
      and "Lần review 8 kế (lần thứ 16) ở đầu lượt 131" in cp[0])
lines = led.split("\n")
s8 = next(i for i, line in enumerate(lines) if line.startswith("## 8. "))
s9 = next(i for i, line in enumerate(lines) if line.startswith("## 9. "))
check("section 8 holds no sheet of AD-59 any more (the sheet of AD-35 stays)", not any(line.startswith("### AD-59 · ") for line in lines)
      and any(line.startswith("### AD-35 · ") for line in lines[s8:s9]), [line[:30] for line in lines[s8:s9] if line.startswith("### ")])
# B. the archive
alines = arc.split("\n")
hs = [i for i, line in enumerate(alines) if line.startswith("### AD-59 · ")]
check("sheet of AD-59 is in the archive once with the closing sentence", len(hs) == 1 and alines[hs[0] + 1] == "" and alines[hs[0] + 2].startswith(f"Đóng ở lượt định kỳ 129, {AT} ngày {DAY}. Mức đạt: L3 trong lab")
      and f"Phiếu mở ở commit `{F['opened']}`" in alines[hs[0] + 2], len(hs))
sheet = [line for line in alines[hs[0]:hs[0] + 32] if re.match(r"^\| \d+\. ", line)] if hs else []
check("the archived sheet keeps its 15 fields with the closing texts", len(sheet) == 15
      and any(line.startswith("| 5. ") and f"Lúc đóng (lượt 129, {AT} ngày {DAY}): ba tài liệu của hạng mục hoàn tất ở `{CODE}`" in line for line in sheet)
      and any(line.startswith("| 6. ") and line.count("Trang `#/billing`") == 3 for line in sheet)
      and any(line.startswith("| 10. ") and f"Đóng ở mức L3 trong lab ở lượt 129 ({AT} ngày {DAY})" in line and line.rstrip().endswith("). |") for line in sheet)
      and any(line.startswith("| 11. ") and f"Lượt 129: không chạy lại phép thử" in line for line in sheet)
      and any(line.startswith("| 14. ") and "Thêm lượt 129:" in line for line in sheet) and any(line.startswith("| 15. ") and "Bàn giao từ lượt 129:" in line for line in sheet), len(sheet))
f_idx = next(i for i, line in enumerate(alines) if line.startswith("## F. Kiểm chứng lịch tự động"))
check("«Kết quả» and «Thách thức dành cho người phản biện» end the sheet right before part F", alines[f_idx - 1] == "" and alines[f_idx - 2].startswith("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên")
      and alines[f_idx - 3] == "" and alines[f_idx - 4].startswith("**Kết quả.** Đóng ở mức L3 trong lab sau mười lăm lượt có kết quả của hạng mục") and f"lượt 129 đóng ở `{CODE}`" in alines[f_idx - 4]
      and LP_CLASS in alines[f_idx - 2], "")
jh = next(i for i, line in enumerate(alines) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
top = alines[jh + 2]
check("journal row of this run: first row, six cells, both ends", top.count(" | ") == 5 and top.startswith(f"| {LOCKDAY}, {LOCK} đến {AT} | AD-59 | Đóng `AD-59` ở mức L3 trong lab: lượt ghi của lần đóng, lượt đo là lượt 128.")
      and top.rstrip().endswith("| Lượt 130: mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã |"), f"{top.count(' | ')} separators")
check("journal row of run 128 directly below with six cells", alines[jh + 3].startswith("| 2026-12-18, 04:56 đến 06:01 | AD-59 |") and len(alines[jh + 3].strip()[1:-1].split("|")) == 6, "")
check("journal row carries both measurements and the classification", f"{PG['collected']} thu thập, {PG['passed']} đạt, {PG['failed']} lỗi" in top and f"{JL['passed']} đạt, {JL['skipped']} bỏ qua, {JL['failed']} lỗi" in top
      and f"đo lại ở lượt 129: lỗi thời điểm đo của phép kiểm — phép đo tương phản ngay sau khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong, lỗi {PA} trên {PN} lần" in top)


def bad_rows(header, body):
    i = next(n for n, line in enumerate(body) if line.startswith(header))
    out = []
    for line in body[i + 2:]:
        if not line.startswith("|"):
            break
        if len(line.strip()[1:-1].split("|")) != len(header.strip()[1:-1].split("|")):
            out.append(line)
    return out


check("journal, decision and measurement tables: the pre-existing malformed rows stay as committed, no new one",
      len(bad_rows("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |", alines)) == 1 and bad_rows("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |", alines)[0].startswith("| 2026-12-15,")
      and len(bad_rows("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", alines)) == 1
      and not bad_rows("| Bộ test | Kết quả |", alines), "")
dr = [line for line in alines if line.startswith(f"| {DAY} | Đóng `AD-59` ở mức L3 trong lab trên hai số đo của lượt 128")]
check("decision row of this run", len(dr) == 1 and len(dr[0].strip()[1:-1].split("|")) == 6 and f"lượt 128 giữ {F['hold_128']} phút" in dr[0]
      and f"đo lại ở lượt 129: lỗi thời điểm đo của phép kiểm" in dr[0] and "nguyên nhân chưa xác định" not in dr[0], len(dr))
mr = [line for line in alines if line.startswith("| Bộ PostgreSQL đầy đủ (`$W/logs/AD-59n-pg-full-1.log`) và hành trình trên nhánh lab") and f"dùng để đóng `AD-59` ở lượt 129 ({AT} ngày {DAY})" in line]
check("measurement row of this run", len(mr) == 1 and f"Tài liệu: {D['edits']} sửa đổi, {D['names_ok']}/{D['names_total']} tên, {D['statements_ok']} khẳng định" in mr[0], len(mr))
# C. the lesson (this run writes none)
check("the lessons file is untouched by this run (no lesson)", "Lượt 129." not in les and les == git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n"))
# D. facts equal the logs, the field-10 file and the committed documents
dc = (W / "logs" / "AD-59o-doccheck-committed.out").read_text(encoding="utf-8")
check("the document check kept in the logs equals the facts", f"RESULT: names {D['names_ok']} of {D['names_total']} names found; statement checks {D['statements_ok']} ok, 0 failed" in dc and not re.search(r"^FAIL ", dc, re.M))
f10txt = (W / "logs" / "AD-59o-field10.txt").read_text(encoding="utf-8")
check("the field-10 file ends with 14 of 14 and the facts agree", f10txt.rstrip().endswith("RESULT: 14 of 14 criteria met; 0 not met") and F10["met"] == 14 and F10["not_met"] == [])
pglog = (W / "logs" / "AD-59n-pg-full-1.log").read_bytes().decode("utf-8", errors="replace")
jllog = (W / "logs" / "AD-59n-journeys-lab-1.log").read_bytes().decode("utf-8", errors="replace")
check("the PG arm log summary equals the facts", f"{PG['failed']} failed, {PG['passed']} passed, {PG['skipped']} skipped" in pglog and f"{PG['subtests']} subtests passed" in pglog)
check("the journeys arm log summary equals the facts", f"{JL['failed']} failed, {JL['passed']} passed, {JL['skipped']} skipped" in jllog)
if not SEED:
    docs = {n: git("show", f"HEAD:{n}").replace("\r\n", "\n") for n in F.get("docs_files", ["docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"])}
    hb, impl, pr9 = docs["docs/BILLING-OPERATIONS.md"], docs["docs/IMPLEMENTATION_STATUS.md"], docs["docs/PR9-TRACEABILITY.md"]
    check("the three documents at HEAD say closed and carry none of the stale phrases", all(s not in hb + impl + pr9 for s in ("`AD-59` đang làm", "(đang làm, chưa đóng", "Chưa làm:", "trước khi đóng ở mức L3", "chưa chạy lại"))
          and "đóng ở mức L3 trong lab" in hb and "đóng ở mức L3 trong lab" in impl and "đóng ở mức L3 trong lab" in pr9, [s in hb + impl + pr9 for s in ("đang làm, chưa đóng",)])
    check("the in_progress and «mở» cells of the PR9 SAA-05 row stay", "| SAA-05" in pr9 and re.search(r"\| SAA-05[^|]*\| [^|]*\| [^|]*\| [^|]*\| [^|]*\| mở \|", pr9) is not None, "")
# E. Git
if not SEED:
    files = sorted(git("show", "--name-only", "--format=", "HEAD").split())
    pfiles = sorted(git("show", "--name-only", "--format=", "HEAD~1").split())
    check("records commit touches the two record documents that changed (no lesson this run: the unchanged lessons file stages nothing)",
          files == sorted(NAMES[:2]) and git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 run 129 records"), files)
    check("parent is the item commit: the three documents, subject of the closing", PARENT == CODE and pfiles == ["docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"]
          and git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 closed at L3 in lab"), (PARENT, pfiles))
    since_m = [f for f in git("diff", "--name-only", MEASURE, "HEAD").split() if f]
    since_f = [f for f in git("diff", "--name-only", FLOOR_TREE, "HEAD").split() if f]
    check("the code of HEAD equals the measured tree and the floor tree (only docs/ differ)", bool(since_m) and all(f.startswith("docs/") for f in since_m) and bool(since_f) and all(f.startswith("docs/") for f in since_f), since_m)
    check("the backup equals HEAD; nothing uncommitted", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip() and git("status", "--porcelain").strip() == "")
    check("the records commit sits directly on the rehearsal item commit, which sits directly on 253e07b", git("rev-parse", "--short", "HEAD~2").strip() == PREV, "")
bad = [r for r in results if not r[1]]
out = [f"run 129 spot check on Git HEAD {HEAD}: {len(results) - len(bad)} ok, {len(bad)} red"]
out += [f"RED   {name} | {str(detail)[:300]}" for name, _, detail in bad]
out += [f"ok    {name}" for name, ok, _ in results if ok]
text = "\n".join(out) + "\n"
sys.stdout.write(text if not SEED else "\n".join(out[:1 + len(bad)]) + "\n")
if not SEED:
    (E / "spotcheck-129.txt").write_text(text, encoding="utf-8", newline="\n")
sys.exit(0 if (bool(bad) if SEED else not bad) else 1)
