"""Run 74, read-only: the records read back from the committed files and compared with the facts (closing-facts-74.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count.
Usage: r74_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def check(name, condition, detail=""):
    results.append((name, bool(condition)))
    print(f"{'ok' if condition else 'FAILED'} | {name}" + (f" | {detail}" if not condition and detail else ""))


def section(text, start, end):
    a, b = text.index(start), text.index(end)
    return text[a:b]


FACTS = json.loads((W / "evidence" / "AD-19" / "closing-facts-74.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (W / "logs" / "AD-19b-labels.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
DMY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
AT, STARTED, RELEASE = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
D, N, G = FACTS["default"], FACTS["review"], FACTS["doc"]
check("facts file: run 74, counters after [74, 73, 1, 12, 0, 8], default 711 / 420 / 43, review at run 82",
      FACTS["run"] == 74 and FACTS["counters_after"] == [74, 73, 1, 12, 0, 8] and (D["passed"], D["skipped"], D["subtests"]) == (711, 420, 43)
      and (N["next_review_no"], N["next_review_run"], N["next_r32"]) == (10, 82, 97) and N["gap"] == 344 and FACTS["attempts_red"] == 3, (FACTS["run"], FACTS["counters_after"]))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is the records commit, branch main, tree clean", head == "e306809" and git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip(), head)
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(head))
last = git("log", "-3", "--format=%h").split()
check("three newest commits: records, the item's files, the records of run 73", last == ["e306809", FACTS["code"], FACTS["prev"]], last)
check("the records commit touches the three record files only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check("the item's files are not changed by the records commit", not git("diff", "--stat", FACTS["code"], "HEAD", "--", "docs/AMC-THREAT-MODEL-STAGE3.md", "tests/test_threat_model_stage3.py").strip())
# --- the ledger ---
row = next(line for line in L if line.startswith("| Lượt trước |"))
check("«Lượt trước»: day, start, end, item, no model call",
      row.startswith(f"| Lượt trước | Lượt định kỳ {LABELS['DAY']}, {STARTED} đến {AT}: `AD-19` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ 9 viết ở đầu lượt"), row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), FACTS["counters_after"]):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
lich = next(line for line in L if line.startswith("| Lịch |"))
check("«Lịch»: the application reported the schedule paused, the tenth review at the head of run 82",
      "`enabled` 0, trạng thái `paused`" in lich and "lần thứ 10 mở ở đầu lượt 82" in lich and "344 phút" in lich and "Bảy mươi bốn lượt định kỳ có khóa" in lich)
san = next(line for line in L if line.startswith("| Sàn test |"))
check("«Sàn test»: new head with the tree, the time and the floor", san.startswith(
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DMY} trên cây `{FACTS['code']}`") and f"{D['passed'] + D['skipped']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in san, san[:200])
old_ledger = git("show", f"{FACTS['code']}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
check("section 10 of the ledger identical to the state before the run", section(LEDGER, "## 10.", "## 11.") == section(old_ledger, "## 10.", "## 11."))
for code, level in (("T-01", "mức trung bình"), ("T-07", "mức thấp"), ("T-09", "mức thấp")):
    own = [line for line in L if line.startswith(f"| {code} · ")]
    check(f"risk row {code}: one row, level «{level}», closes with a pipe, opened in this run", len(own) == 1 and level in own[0] and own[0].endswith("|") and f"Mở từ lượt {AT} ngày {DMY}" in own[0], own and own[0][-120:])
s, e = next(n for n, line in enumerate(L) if line.startswith("### AD-19 ")), next(n for n, line in enumerate(L) if line.startswith("## 9."))
fields = {line.split("|")[1].strip(): line for line in L[s:e] if line.startswith("| ") and line.count("|") >= 3}
check("sheet AD-19, field 5: the item's commit, the full PostgreSQL suite measured on tree 3f627c5", "`e001641`" in fields["5. Current baseline commit"] and "`3f627c5`" in fields["5. Current baseline commit"])
check("sheet AD-19, field 10: the stray quote is gone, the progress of this run is written", "PostgreSQL`)" not in fields["10. Acceptance criteria"] and f"Tiến độ lượt {AT} ngày {DMY}" in fields["10. Acceptance criteria"])
check("sheet AD-19, fields 11, 14 and 15 carry the progress of this run", f"Lượt {AT}: `tests/test_threat_model_stage3.py`" in fields["11. Test requirements"]
      and "`closing-facts-74.json`" in fields["14. Required evidence"] and f"Việc dang sau lượt {AT}" in fields["15. Stop, rollback, handoff"])
cp = next(line for line in L if line.startswith("**Checkpoint cho lượt kế"))
check("checkpoint: written in this run, run 75 takes the lock with AD-19, names r74.py once and proposal G-10",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DMY}).** Việc ưu tiên: lượt 75 lấy khóa bằng mã `AD-19`") and cp.count("$W/tmp/r74.py") == 1 and "đề xuất G-10" in cp and "enabled` 0, `paused`" in cp)
vk = next(line for line in L if line.startswith("| Việc kế |"))
check("«Việc kế»: the order after AD-56, the tenth review, r74.py once", "AD-58, rồi AD-57, rồi AD-60, rồi AD-59. `AD-56`" in vk and "lần thứ 10 mở ở đầu lượt 82" in vk and vk.count("$W/tmp/r74.py") == 1)
ke = next(line for line in L if line.startswith("| Kế tiếp |"))
check("«Kế tiếp» ends with the entry of run 74", ke.endswith(f"Lượt 74 ({AT}): review quản trị lần thứ 9 (sau sáu lượt có tiến triển; sau AD-56: AD-58, AD-57, AD-60, AD-59), tài liệu threat model của bốn module và phép thử đọc tài liệu (`{FACTS['code']}`) |"), ke[-200:])
check("the sheet of AD-19 is still the only sheet in progress", re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-19"])
# --- the archive ---
title9 = f"**Review quản trị sau tám lượt có tiến triển (lần thứ 9) · viết lúc {AT} ngày {DMY} ở đầu lượt 74 ·"
t9 = [n for n, line in enumerate(A) if line.startswith(title9)]
t8 = [n for n, line in enumerate(A) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 8) · viết lúc 09:19 ngày 13/12/2026 ở đầu lượt 66")]
check("review 9: one title, written above review 8", len(t9) == 1 and len(t8) == 1 and t9[0] < t8[0], (t9, t8))
block = A[t9[0]:t8[0]] if t9 and t8 else []
check("review 9: the ten items, each once", all(sum(line.startswith(f"{number}. **") for line in block) == 1 for number in range(1, 11)), [line[:40] for line in block if line[:3] in ("1. ", "9. ", "10.")])
check("review 9 states how it was written (one session, no independent reviewer, after six productive runs, the schedule paused)",
      "chưa có người phản biện độc lập" in block[0] and "review này viết sau sáu" in "\n".join(block) and "`enabled` 0, trạng thái `paused`" in "\n".join(block))
j = [n for n, line in enumerate(A) if line.startswith(f"| 2026-12-13, {STARTED} đến {AT} | AD-19 |")]
h = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table", len(j) == 1 and j[0] == h + 2 and A[j[0]].count("|") == 7, (j, h))
d1 = [n for n, line in enumerate(A) if line.startswith("| 13/12/2026 | Thứ tự sau AD-56: AD-58")]
d2 = [n for n, line in enumerate(A) if line.startswith("| 13/12/2026 | Cách chọn dạng đe dọa")]
check("two decisions, newest on top", len(d1) == 1 and len(d2) == 1 and d2[0] == d1[0] - 1, (d1, d2))
m = [line for line in A if line.startswith(f"| Bộ mặc định trên SQLite, cây `{FACTS['code']}`, lượt {AT} ngày {DMY} |")]
check("one measurement row for the default suite", len(m) == 1 and m[0].count("|") == 3 and f"{D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi" in m[0])
g = [line.split("|")[1].strip() for line in A if line.startswith("| G-")]
g10 = [line for line in A if line.startswith("| G-10 |")]
check("part G: G-1 to G-10 in order; G-10 awaits the owner and names old and new text", g == [f"G-{n}" for n in range(1, 11)] and len(g10) == 1 and g10[0].endswith("| Chờ duyệt |")
      and "Văn bản cũ: sau AD-56 là AD-58, AD-57, AD-60, AD-59." in g10[0], g)
# --- the lessons ---
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons end with 122, 123, 124, each closed with «Lượt 74.»", [int(line.split(".")[0]) for line in numbered[-3:]] == [122, 123, 124] and all(line.endswith("Lượt 74.") for line in numbered[-3:]))
# --- the logs ---
default = (W / "logs" / "AD-19b-default.log").read_text(encoding="utf-8", errors="replace")
check("default suite log: tree e001641 clean, the verdict, exit 0", "tree e001641 uncommitted=0" in default and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in default and "pytest exit=0" in default)
scan = (W / "logs" / "AD-19b-token-scan.log").read_text(encoding="utf-8", errors="replace")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-19b-run-begin.out']" in scan)
release = (W / "logs" / "AD-19b-release.log").read_text(encoding="utf-8", errors="replace")
check("release log: HEAD equals the backup, released with run-end", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock released" in release and "trùng khít: yes" in release)
check("red first, then green on SQLite and with the PostgreSQL branch", "1 failed" in (W / "logs" / "AD-19b-red.log").read_text(encoding="utf-8", errors="replace")
      and "1 passed" in (W / "logs" / "AD-19b-green4.log").read_text(encoding="utf-8", errors="replace") and "1 passed" in (W / "logs" / "AD-19b-green-pg.log").read_text(encoding="utf-8", errors="replace"))
app = (W / "logs" / "AD-19b-automation-check.log").read_text(encoding="utf-8", errors="replace")
check("automation check: prompt identical to its copy, schedule reported paused", app.count("IDENTICAL") == 1 and "enabled: 0 | status: paused" in app)
check("no model call in this run", "model calls after: 0" in (W / "logs" / "AD-19b-model-after.txt").read_text(encoding="utf-8", errors="replace"))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
