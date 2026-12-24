"""Run 114: spot check of the committed records against the facts file, Git and the logs (every needle is built from
closing-facts-114.json, closing-facts-113.json, Git and the logs; nothing typed by hand).
Usage: r114_spotcheck.py <repo> <W> [--seeded <dir>]
--seeded: the three record documents are read from <dir> instead of Git; the directory holds copies with seeded errors, and the
check must go red exactly on them."""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = Path(sys.argv[sys.argv.index("--seeded") + 1]) if "--seeded" in sys.argv else None
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-114.json").read_text(encoding="utf-8"))
F113 = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
assert F["run"] == 114 and F113["run"] == 113 and F["measure"]["run"] == 113, (F["run"], F113["run"])
P, J, L, D, C, I = F["measure"]["pg"], F["measure"]["journeys"], F["measure"]["lab_journeys"], F["docs"], F["counters_after"], F["items"]
CODE, MEASURE = F["code"], F["measure"]["tree"]
NAMES = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


HEAD = git("rev-parse", "--short", "HEAD").strip()
PARENT = git("rev-parse", "--short", "HEAD~1").strip()
if SEED:
    DOCS = {n: (SEED / Path(n).name).read_text(encoding="utf-8").replace("\r\n", "\n") for n in NAMES}
else:
    DOCS = {n: git("show", f"HEAD:{n}").replace("\r\n", "\n") for n in NAMES}
led, arc, les = (DOCS[n] for n in NAMES)
rows = [line for line in led.split("\n") if line.startswith("|")]
cells = lambda row: [c.strip() for c in row.strip().strip("|").split("|")]  # noqa: E731
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def row(prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def log(name):
    return (W / "logs" / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")


AT, DAY, LOCK = F["at"], F["day"], F["lock"][-8:][:5]
LOCKDAY = F["lock"][8:18]
ORD = {"114": "hai mươi sáu"}
# A. the ledger
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), C):
    check(f"counter {label}", cells(row(f"| {label} |"))[1] == str(value), cells(row(f"| {label} |"))[1])
lich = row("| Lịch |")
for needle in (f"(lần kiểm gần nhất {DAY} lúc {F['app']['app']['checked']})", f"ở đầu lượt 113 và lượt 114 (lượt 114 mở lúc {LOCK}, {F['gap']} phút sau khi lượt 113 nhả khóa lúc {F['prev_release']})",
              "lượt thứ hai mươi sáu liên tiếp", "Một trăm mười bốn lượt định kỳ có khóa tính đến lượt này; trong đó một trăm mười hai lượt có tiến triển"):
    check(f"«Lịch» holds {needle[:48]}", needle in lich)
items = [r for r in rows if re.match(ITEM_ROW, r)]
states = [r.rstrip().split("|")[-2].strip() for r in items]
check("items: 62 rows, 25 DONE, none IN_PROGRESS, 3 BLOCKED-OWNER", len(items) == I["total"] and states.count("DONE") == I["done"] and "IN_PROGRESS" not in states and states.count("BLOCKED-OWNER") == 3
      and [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")] == ["AD-35", "AD-49", "AD-50"], (len(items), states.count("DONE"), states.count("BLOCKED-OWNER")))
item = row("| AD-60 |")
check("item row is DONE with the closing", item.rstrip().endswith(f"phiếu và thách thức phản biện ở lưu trữ phần E | DONE |") and f"lượt 114 ({AT} ngày {DAY}): đóng ở mức L3 trong lab trên hai số đo của lượt 113" in item and f"ba tài liệu của hạng mục ở `{CODE}`" in item, item[-160:])
check("item count row", row("| Hạng mục của vòng tự động |") == f"| Hạng mục của vòng tự động | {I['total']} hạng mục (AD-00 đến AD-61): DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 0, BLOCKED {I['tally']['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |", row("| Hạng mục của vòng tự động |"))
m3 = [line for line in led.split("\n") if line.startswith("**M3 chốt lúc 01:00 ngày")]
check("M3 paragraph names AD-60 closed and AD-59 current", len(m3) == 1 and f"AD-60 (phần ngoài tín hiệu nghiệm thu của MKT-14 trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là AD-59 (phần ngoài tín hiệu nghiệm thu của SAA-05), rồi AD-61." in m3[0], len(m3))
check("«Giai đoạn» names AD-60 closed and AD-59 current", f"đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là AD-59, rồi AD-61; phần còn lại của M2 chờ chủ dự án" in row("| Giai đoạn |"))
r1 = row("| Bộ test đầy đủ trên PostgreSQL mất khoảng")
check("risk row of the full-suite duration", f"mất khoảng {P['wall_minutes']} phút theo đồng hồ ({P['pg_wall']} s ở lần gần nhất, lượt 113 ngày {F113['day']}; {F['old_duration']['old_seconds']} s ở lần trước đó)" in r1
      and f"chạy lại ở lượt 113 ngày {F113['day']} cho lần đóng `AD-60` (cây `{MEASURE}`: {P['pg_passed']} đạt, {P['pg_failed']} lỗi đã biết của AD-44, 0 lỗi mới)" in r1, r1[:120])
r3 = row("| Quy tắc hai giờ của khóa")
check("risk row of the two-hour rule: the phrase and the hold of run 113", "tác tử chỉ đọc đang đọc sổ ở nền" in r3 and "chỉ đọc đọc sổ" not in r3 and f"Lượt 113 giữ khóa {F['hold_113']} phút cho hai nhánh đo của một lần đóng" in r3)
check("risk row of MKT-14 no longer calls AD-60 in progress", f"nay là `AD-60` (đã đóng ở mức L3 trong lab ở lượt 114, {AT} ngày {DAY}: mã phần một," in row("| MKT-14 ở sandbox (AD-09,"))
prev = row("| Lượt trước |")
check("«Lượt trước» describes this run and the stall", prev.startswith(f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `AD-60` (đóng ở mức L3 trong lab), không gọi mô hình. Lượt ghi của lần đóng")
      and f"phiên đứng từ {F['stall']['last_write_before'][:5]} tới {F['stall']['first_command_after'][:5]} ({F['stall']['minutes']} phút" in prev and "Ghi dòng đính chính dưới dòng nhật ký của lượt 113" in prev, prev[:200])
check("«Hạng mục đang làm»: no item in progress, run 115 next", row("| Hạng mục đang làm |").startswith("| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `AD-60`") and f"ba tài liệu ở `{CODE}`" in row("| Hạng mục đang làm |")
      and "Việc kế: lượt 115 mở bằng review quản trị lần thứ 14" in row("| Hạng mục đang làm |"))
vk = row("| Việc kế |")
check("«Việc kế» names run 115 and AD-60 closed", vk.count(f"Việc kế: lượt 115 mở bằng review quản trị lần thứ 14") == 1 and f"`AD-60` đóng ở mức L3 trong lab ở lượt 114 ({AT} ngày {DAY});" in vk and "`AD-60` đang làm;" not in vk)
knext = row("| Kế tiếp |")
check("«Kế tiếp» ends with this run", knext.rstrip().endswith("không chạy lại test |") and f"; Lượt 114 ({AT}): đóng `AD-60` ở mức L3 trong lab trên hai số đo của lượt 113 (ba tài liệu ở `{CODE}`; phiếu sang lưu trữ phần E)" in knext, knext[-200:])
cp = [line for line in led.split("\n") if line.startswith("**Checkpoint cho lượt kế")]
check("checkpoint head names run 115", len(cp) == 1 and cp[0].startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 115 mở bằng review quản trị lần thứ 14") and "đang IN_PROGRESS" not in cp[0] and "lượt đóng `AD-60`" not in cp[0], len(cp))
check("checkpoint cites the tool of this run, the schedule check of run 115 and the malformed journal row", "`$W/tmp/r114.py` cho lượt ghi của lần đóng trên số đo đã có" in cp[0] and "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 115," in cp[0]
      and "Lần review 8 kế (lần thứ 14) ở đầu lượt 115" in cp[0] and "dòng nhật ký của lượt 113 ở lưu trữ phần F có 5 ô cho 6 cột" in cp[0])
lines = led.split("\n")
s8 = next(i for i, line in enumerate(lines) if line.startswith("## 8. "))
s9 = next(i for i, line in enumerate(lines) if line.startswith("## 9. "))
check("section 8 holds no sheet of AD-60 any more (the sheets of blocked items stay)", not any(line.startswith("### AD-60 · ") for line in lines)
      and not any("Đối chiếu lúc đóng lượt 114" in line for line in lines[s8:s9]), [line[:40] for line in lines[s8:s9] if line.startswith("### ")])
# B. the archive
alines = arc.split("\n")
hs = [i for i, line in enumerate(alines) if line.startswith("### AD-60 · ")]
closing_ok = len(hs) == 1 and alines[hs[0] + 1] == "" and alines[hs[0] + 2].startswith(f"Đóng ở lượt định kỳ 114, {AT} ngày {DAY}. Mức đạt: L3 trong lab") and f"Phiếu mở ở commit `{F['opened']}`" in alines[hs[0] + 2]
check("sheet of AD-60 is in the archive once with the closing sentence", closing_ok, len(hs))
sheet = [line for line in alines[hs[0]:hs[0] + 30] if re.match(r"^\| \d+\. ", line)] if hs else []
check("the archived sheet keeps its 15 fields with the closing texts", sum(1 for r in sheet if re.match(r"^\| (?:[1-9]|1[0-5])\. ", r)) == 15
      and any(line.startswith("| 5. ") and f"Lúc đóng (lượt 114, {AT} ngày {DAY}): ba tài liệu của hạng mục hoàn tất ở `{CODE}`" in line for line in sheet)
      and any(line.startswith("| 10. ") and f"Đối chiếu lúc đóng lượt 114 ({AT} ngày {DAY}) bằng lệnh trên cây `{CODE}`" in line and line.rstrip().endswith("Đóng ở mức L3 trong lab. |") for line in sheet)
      and any(line.startswith("| 11. ") and "Lượt 114: không chạy lại phép thử" in line for line in sheet)
      and any(line.startswith("| 14. ") and "Thêm lượt 114:" in line for line in sheet) and any(line.startswith("| 15. ") and "Bàn giao từ lượt 114:" in line for line in sheet), len(sheet))
f_idx = next(i for i, line in enumerate(alines) if line.startswith("## F. Kiểm chứng lịch tự động"))
check("«Kết quả» and «Thách thức dành cho người phản biện» end the sheet right before part F", alines[f_idx - 1] == "" and alines[f_idx - 2].startswith("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên")
      and alines[f_idx - 3] == "" and alines[f_idx - 4].startswith(f"**Kết quả.** Đóng ở mức L3 trong lab sau mười tám lượt có kết quả của hạng mục") and f"lượt 114 đóng ở `{CODE}`" in alines[f_idx - 4])
jh = next(i for i, line in enumerate(alines) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
top = alines[jh + 2:jh + 5]
check("journal row of this run: first row, six cells, both ends", top[0].count(" | ") == 5 and top[0].startswith(f"| {LOCKDAY}, {LOCK} đến {AT} | AD-60 | Đóng `AD-60` ở mức L3 trong lab: lượt ghi của lần đóng, lượt đo là lượt 113.")
      and top[0].rstrip().endswith("| Lượt 115: review quản trị lần thứ 14, rồi mở `AD-59` bằng phiếu 15 trường ở mục 8 trước khi viết mã |"), f"{[t.count(' | ') for t in top]} separators")
check("erratum row: second row, six cells, directly above the row of run 113", top[1].count(" | ") == 5 and top[1].startswith(f"| {LOCKDAY}, {LOCK} đến {AT} | AD-60 (đính chính dòng ngay dưới đây, nhật ký của lượt 113) | Dòng ấy chỉ có 5 ô cho 6 cột")
      and f"commit ghi sổ của lượt 113: `{F['head']['backup']}`" in top[1] and top[2].count(" | ") == 4 and top[2].startswith(f"| 2026-12-15, {F113['lock'][-8:][:5]} đến {F113['at']} | AD-60 |"), [t.count(" | ") for t in top])


def bad_rows(header):
    i = next(n for n, line in enumerate(alines) if line.startswith(header))
    out = []
    for line in alines[i + 2:]:
        if not line.startswith("|"):
            break
        if line.count(" | ") != header.count(" | "):
            out.append(line)
    return out


check("journal, decision and measurement tables: the only malformed row is the one of run 113 (kept as committed)", len(bad_rows("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")) == 1 and bad_rows("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")[0] == top[2]
      and not bad_rows("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |") and not bad_rows("| Bộ test | Kết quả |"))
check("journal row carries both measurements and the stall", f"{P['collected']} thu thập, {P['pg_passed']} đạt, {P['pg_failed']} lỗi" in top[0] and f"{L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi" in top[0] and f"phiên đứng từ {F['stall']['last_write_before'][:5]} tới {F['stall']['first_command_after'][:5]}" in top[0])
dr = [line for line in alines if line.startswith(f"| {DAY} | Đóng `AD-60` ở mức L3 trong lab trên hai số đo của lượt 113")]
check("decision row of this run", len(dr) == 1 and dr[0].count(" | ") == 5 and f"lượt 113 giữ {F['hold_113']} phút" in dr[0], len(dr))
mr = [line for line in alines if line.startswith("| Bộ PostgreSQL đầy đủ (`$W/logs/AD-60t-pg-full-1.log`) và hành trình trên nhánh lab") and "dùng để đóng `AD-60` ở lượt 114" in line]
check("measurement row of this run", len(mr) == 1 and f"dùng để đóng `AD-60` ở lượt 114 ({AT} ngày {DAY})" in mr[0] and mr[0].count(" | ") == 1 and f"Tài liệu: {D['edits']} sửa đổi, {D['names_ok']}/{D['names_total']} tên, {D['statements_ok']} khẳng định" in mr[0], len(mr))
# C. the lesson
last = [line for line in les.split("\n") if re.match(r"^162\. ", line)]
check("lesson 162 added once", len(last) == 1 and last[0].startswith("162. Một lần đóng có hai bộ test dài thì tách thành lượt đo rồi lượt ghi") and last[0].rstrip().endswith("Lượt 114."), len(last))
# D. the facts equal the logs, the document check and the committed documents
pglog = log("AD-60t-pg-full-1.log")
summary = [m.group(0) for m in (re.match(r"^.* in [\d.]+s(?: \([\d:]+\))?$", line) for line in pglog.split("\n")) if m and " passed" in m.group(0)]
counts = {k: int(n) for n, k in re.findall(r"(\d+) (failed|passed|skipped)", summary[-1])} if summary else {}
check("PostgreSQL log summary equals the facts", len(summary) == 1 and counts.get("passed") == P["pg_passed"] and counts.get("failed") == P["pg_failed"] and counts.get("skipped") == P["pg_skipped"]
      and f" in {P['pg_seconds'].replace(',', '.')}s" in summary[-1] and f"{P['pg_subtests']} subtests passed" in summary[-1], summary[-1:])
jl = log("AD-60t-journeys-lab-1.log")
check("lab journeys log summary equals the facts", f"{L['jl_passed']} passed" in jl and f"{L['jl_failed']} failed" in jl and f"{L['jl_skipped']} skipped" in jl and f" in {L['jl_seconds'].replace(',', '.')}s" in jl)
dc = (E / "doccheck-114.txt").read_text(encoding="utf-8")
check("the document check kept in evidence equals the facts", f"RESULT: names {D['names_ok']} of {D['names_total']} names found; statement checks {D['statements_ok']} ok, 0 failed" in dc and not re.search(r"^FAIL ", dc, re.M))
if not SEED:
    docs = {n: git("show", f"HEAD:{n}").replace("\r\n", "\n") for n in F["files"]}
    mlines = [line for line in docs["docs/IMPLEMENTATION_STATUS.md"].split("\n") if "MKT-14" in line]
    p9 = [line for line in docs["docs/PR9-TRACEABILITY.md"].split("\n") if line.startswith("| MKT-14 |")]
    check("the three documents at HEAD say closed and carry no old wording", f"`AD-60` đóng ở mức L3 trong lab (ngày {F113['day']})" in docs["docs/INFLUENCE-OPERATIONS.md"]
          and all("`AD-60` chưa đóng" not in text and "Chạy lại bộ đầy đủ xếp ở lượt đóng" not in text and "chưa chạy lại" not in text for text in docs.values())
          and len(mlines) == 2 and len(p9) == 1 and all("đang làm" not in line and "chưa đóng ở mức L3" not in line for line in mlines + p9)
          and all(f"chạy lại ở lượt 113 trên cây `{MEASURE}`" in text for text in docs.values())
          and all(f"({P['pg_passed']} đạt, {P['pg_failed']} lỗi đã biết của AD-44, {P['pg_skipped']} bỏ qua, 0 lỗi mới)" in text or f"với {P['pg_passed']} đạt, {P['pg_failed']} lỗi đã biết của AD-44, 0 lỗi mới" in text for text in docs.values()), [len(mlines), len(p9)])
# E. Git
if not SEED:
    files = sorted(git("show", "--name-only", "--format=", "HEAD").split())
    pfiles = sorted(git("show", "--name-only", "--format=", "HEAD~1").split())
    check("records commit touches the three record documents only", files == sorted(NAMES) and git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 114 records"), files)
    check("parent is the item commit: the three documents, subject of the closing", PARENT == CODE and pfiles == sorted(F["files"]) and git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-60 closed at L3 in lab"), (PARENT, pfiles))
    since = [f for f in git("diff", "--name-only", MEASURE, "HEAD").split() if f]
    check("the code of HEAD equals the code of the measured tree (only docs/ differ)", bool(since) and all(f.startswith("docs/") for f in since), since)
    check("the backup equals HEAD; nothing uncommitted", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip() and git("status", "--porcelain").strip() == "")
bad = [r for r in results if not r[1]]
out = [f"run 114 spot check on {'SEEDED copies in ' + str(SEED) if SEED else 'Git HEAD ' + HEAD}: {len(results) - len(bad)} ok, {len(bad)} red"]
out += [f"RED   {name} | {str(detail)[:300]}" for name, _, detail in bad]
out += [f"ok    {name}" for name, ok, _ in results if ok]
text = "\n".join(out) + "\n"
sys.stdout.write(text if not SEED else "\n".join(out[:1 + len(bad)]) + "\n")
if not SEED:
    (E / "spotcheck-114.txt").write_text(text, encoding="utf-8", newline="\n")
else:
    (E / "spotcheck-114-seeded.txt").write_text(text, encoding="utf-8", newline="\n")
sys.exit(1 if bad and not SEED else 0)
