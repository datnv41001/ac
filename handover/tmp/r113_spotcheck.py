"""Run 113: spot check of the committed records against the facts file and the logs (every needle is built from closing-facts-113.json,
from Git and from the logs; nothing typed by hand).
Usage: r113_spotcheck.py <repo> <W> [--seeded <dir>]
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
F = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
assert F["run"] == 113 and F["provisional"] is False, (F["run"], F["provisional"])
P, L, J, S = F["pg"], F["lab_journeys"], F["journeys"], F["shards"]
NAMES = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"]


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


AT, DAY, END = F["at"], F["day"], P["pg_ended"]
# A. the ledger
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), F["counters_after"]):
    check(f"counter {label}", cells(row(f"| {label} |"))[1] == str(value), cells(row(f"| {label} |"))[1])
lich = row("| Lịch |")
for needle in (f"(lần kiểm gần nhất {DAY} lúc {F['app']['app']['checked']})", f"ở đầu lượt 112 và lượt 113 (lượt 113 mở lúc {F['lock'][-8:][:5]}, {F['gap']} phút sau khi lượt 112 nhả khóa lúc {F['prev_release']})",
              "lượt thứ hai mươi lăm liên tiếp", "Một trăm mười ba lượt định kỳ có khóa tính đến lượt này; trong đó một trăm mười một lượt có tiến triển"):
    check(f"«Lịch» holds {needle[:48]}", needle in lich)
pg = row("| Bộ đầy đủ có PostgreSQL |")
for needle in (f"chạy ở lượt {F['lock'][-8:][:5]} đến {END} ngày {DAY} trên cây sạch `{F['code']}`", f"{P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua, 0 xfail, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ",
              f"mã thoát {P['pg_exit']})", f"{len(P['new'])} lỗi mới", "Trước đó, chạy ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5`", "$W/logs/AD-60t-pg-full-1.log"):
    check(f"PostgreSQL row holds {needle[:48]}", (needle in pg) if needle in (f"mã thoát {P['pg_exit']})", f"{len(P['new'])} lỗi mới") else pg.count(needle) == 1, pg.count(needle))
san = row("| Sàn test |")
for needle in (f"(chạy lại ở lượt {F['lock'][-8:][:5]} ngày {DAY}; trước đó ở lượt 14:29 ngày 13/12/2026)",
              f"Đo ở lượt 113 trên nhánh lab: {J['runnable_files']} tệp thu thập {J['journey_collected']} phép thử, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi",
              f"Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt {F['lock'][-8:][:5]} đến {END} ngày {DAY} trên cây sạch `{F['code']}` ({P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua"):
    check(f"«Sàn test» holds {needle[:48]}", san.count(needle) == 1, san.count(needle))
kt = row("| Kiểm thử |")
check("«Kiểm thử» holds the new measurement", kt.count(f"lần gần nhất ở lượt {F['lock'][-8:][:5]} đến {END} ngày {DAY} trên cây sạch `{F['code']}` ({P['pg_passed']} đạt, {P['pg_failed']} lỗi (") == 1)
lab = row("| Lab |")
check("«Lab» starts with the measurement of this run at the measured level", lab.startswith(f"| Lab | Đo ở lượt {F['lock'][-8:][:5]} ngày {DAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1, dòng PR & Influence ở mức {F['lab_versions']['influence_level']},")
       and "ở mức 6, dòng support desk" not in lab, lab[:300])
bill = [r for r in rows if r.startswith("| Hành trình `tests/browser_billing.py` bước 4:")]
check("risk row for the billing journey exists with four cells", len(bill) == 1 and bill[0].count(" | ") == 3 and bill[0].rstrip().endswith("chưa sửa |")
       and f"Mở từ lượt {AT} ngày {DAY}; chạy riêng {F['billing']['billing_alone_runs']} lần: {F['billing']['billing_alone_passed']} đạt" in bill[0], [b.count(" | ") for b in bill])
ad38 = row("| Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`.")
check("row of AD-38 holds the new count", f"Đo lại ở lượt 113: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {J['runnable_files']} tệp thu thập được {J['journey_collected']} phép thử và {J['server_files']} tệp cần máy chủ đang chạy" in ad38)
item = row("| AD-60 |")
check("item row still IN_PROGRESS with the measurement", item.rstrip().endswith("; còn đóng L3 | IN_PROGRESS |") and f"lượt {AT} ngày {DAY}: bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']}" in item)
check("«Lượt trước» describes this run", row("| Lượt trước |").startswith(f"| Lượt trước | Lượt định kỳ 2026-12-15, {F['lock'][-8:][:5]} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Lượt đo hai nhánh của lần đóng"))
check("«Hạng mục đang làm» names run 114", row("| Hạng mục đang làm |").count("Việc kế: lượt 114 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab bằng hai số đo của lượt 113") == 1)
check("«Việc kế» names run 114", row("| Việc kế |").count("Việc kế: lượt 114 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (lượt 113 đã đo:") == 1)
knext = row("| Kế tiếp |")
check("«Kế tiếp» ends with this run", knext.rstrip().endswith("không đổi mã, không đổi tài liệu |") and f"; Lượt 113 ({AT}): đo hai nhánh của lần đóng `AD-60` (bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi" in knext, knext[-200:])
cp = [line for line in led.split("\n") if line.startswith("**Checkpoint cho lượt kế")]
check("checkpoint head names run 114", len(cp) == 1 and cp[0].startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 114 lấy khóa bằng mã `AD-60`"), len(cp))
check("checkpoint cites the tool of this run", "`$W/tmp/r113.py` cho lượt đo hai nhánh của một lần đóng (không đổi mã)" in cp[0] and "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 114," in cp[0])
lines = led.split("\n")
hs = [i for i, line in enumerate(lines) if line.startswith("### AD-60 · ")]
assert len(hs) == 1, hs
he = next(i for i in range(hs[0] + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
sheet = [line for line in lines[hs[0]:he] if line.startswith("|")]
f10, f11, f14, f15 = (next(line for line in sheet if line.startswith(p)) for p in ("| 10. Acceptance criteria |", "| 11. Test requirements |", "| 14. Required evidence |", "| 15. Stop, rollback, handoff |"))
check("sheet stays in section 8 with its 15 fields", sum(1 for r in sheet if re.match(r"^\| (?:[1-9]|1[0-5])\. ", r)) == 15)
check("field 10 ends with the remaining work", f10.rstrip().endswith(f"Chưa làm: đóng L3 (lượt 114). |") and f"{P['pg_passed']} đạt, {P['pg_failed']} lỗi" in f10, f10[-120:])
check("field 11 names the two logs", "Lượt 113: bộ PostgreSQL đầy đủ" in f11 and "`$W/logs/AD-60t-pg-full-1.log`" in f11 and "`$W/logs/AD-60t-journeys-lab-1.log`" in f11)
check("field 14 lists the evidence of this run", "Thêm lượt 113:" in f14 and "`$W/logs/AD-60t-knowledge-browser-evidence/`" in f14)
check("field 15 hands over to run 114", "Bàn giao từ lượt 113:" in f15 and f"Lượt 114 lấy khóa bằng mã `AD-60`" in f15)
# B. the archive
jr = [line for line in arc.split("\n") if line.startswith("| 2026-12-15, 13:58 đến ")]
check("journal row of this run: one row, six cells, both ends", len(jr) == 1 and jr[0].count(" | ") == 5 and jr[0].startswith(f"| 2026-12-15, {F['lock'][-8:][:5]} đến {AT} | AD-60 | Lượt đo hai nhánh của lần đóng")
      and jr[0].rstrip().endswith("| Lượt 114: đóng `AD-60` ở mức L3 trong lab bằng hai số đo của lượt này |"), f"{[j.count(' | ') for j in jr]} separators of five for six cells: «Commit» and «Test» are merged into one cell (repair in run 114)")
check("journal row carries both measurements", jr and f"{P['pg_passed']} đạt, {P['pg_failed']} lỗi" in jr[0] and f"{L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {L['jl_failed']} lỗi" in jr[0]
      and f"bốn nhóm chạy song song lúc {S['shard_started']}: {S['shard_passed']} đạt, {S['shard_skipped']} bỏ qua, {S['shard_failed']} lỗi" in jr[0])
mr = [line for line in arc.split("\n") if line.startswith("| Bộ PostgreSQL đầy đủ (`$W/logs/AD-60t-pg-full-1.log`) và hành trình trên nhánh lab")]
check("measurement row of this run", len(mr) == 1 and f"cây `{F['code']}`, lượt {F['lock'][-8:][:5]} đến {L['jl_ended']} ngày {DAY}" in mr[0] and mr[0].count(" | ") == 1)
# C. the lesson
last = [line for line in les.split("\n") if re.match(r"^161\. ", line)]
check("lesson 161 added once", len(last) == 1 and last[0].startswith("161. Trước khi chạy lại toàn bộ hành trình cho một lần đóng") and last[0].rstrip().endswith("Lượt 113."), len(last))
# D. the facts equal the logs
pglog = log("AD-60t-pg-full-1.log")
summary = [m.group(0) for m in (re.match(r"^.* in [\d.]+s(?: \([\d:]+\))?$", line) for line in pglog.split("\n")) if m and " passed" in m.group(0)]
counts = {k: int(n) for n, k in re.findall(r"(\d+) (failed|passed|skipped)", summary[-1])} if summary else {}
check("PostgreSQL log summary equals the facts", len(summary) == 1 and counts.get("passed") == P["pg_passed"] and counts.get("failed") == P["pg_failed"] and counts.get("skipped") == P["pg_skipped"]
      and f" in {P['pg_seconds'].replace(',', '.')}s" in summary[-1] and re.search(rf"^{P['pg_subtests']} subtests? passed", summary[-1]) is None and f"{P['pg_subtests']} subtests passed" in summary[-1], summary[-1:] )
check("PostgreSQL exit file equals the facts", (W / "logs" / "AD-60t-pg-full-1.exit").read_text(encoding="utf-8").strip() == f"exit {P['pg_exit']}")
failed = sorted(re.findall(r"^FAILED (\S+)", pglog, re.M))
check("the failed tests of the log are the known three and nothing else", failed == sorted(P["failed"]) and len(failed) == 3 and len(P["new"]) == 0 and all("test_production_studios" in t or "test_business_authority_paths" in t for t in failed), failed)
jl = log("AD-60t-journeys-lab-1.log")
check("lab journeys log summary equals the facts", f"{L['jl_passed']} passed" in jl and f" in {L['jl_seconds'].replace(',', '.')}s" in jl and f"pytest exit=" in jl and f"journeys end {L['jl_ended']}" in jl)
# E. Git
if not SEED:
    files = sorted(git("show", "--name-only", "--format=", "HEAD").split())
    check("records commit touches the three record documents only", files == sorted(NAMES) and git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 113 records") and PARENT == F["code"], files)
    check("parent is the tree the suites ran on; the backup equals HEAD", PARENT == "ec7f755" and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
    check("HEAD unchanged since the records commit (nothing committed after it)", git("status", "--porcelain").strip() == "")
bad = [r for r in results if not r[1]]
out = [f"run 113 spot check on {'SEEDED copies in ' + str(SEED) if SEED else 'Git HEAD ' + HEAD}: {len(results) - len(bad)} ok, {len(bad)} red"]
out += [f"RED   {name} | {str(detail)[:300]}" for name, _, detail in bad]
out += [f"ok    {name}" for name, ok, _ in results if ok]
text = "\n".join(out) + "\n"
sys.stdout.write(text if not SEED else "\n".join(out[:1 + len(bad)]) + "\n")
if not SEED:
    (E / "spotcheck-113.txt").write_text(text, encoding="utf-8", newline="\n")
else:
    (E / "spotcheck-113-seeded.txt").write_text(text, encoding="utf-8", newline="\n")
sys.exit(1 if bad and not SEED else 0)
