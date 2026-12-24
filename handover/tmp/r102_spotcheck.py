"""Run 102, read-only: spot check the committed records of this run against HEAD~1, the closing facts, the labels and the logs.
Whole-row comparison for the floor row (the head demoted, the link repaired, the rest identical); phrases for the other rows are
copied from r102.py. Prints every failed check with the facts behind it.
Usage: r102_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
facts = json.loads((E / "closing-facts-102.json").read_text(encoding="utf-8"))
labels = dict(line.split("=", 1) for line in (E / "labels-102.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def check(name, ok, **shown):
    results.append((name, bool(ok), shown))


def doc(name, rev):
    return git("show", f"{rev}:{name}").replace("\r\n", "\n").split("\n")


L, L0 = doc("docs/AMC-AUTO-DEV-LEDGER.md", "HEAD"), doc("docs/AMC-AUTO-DEV-LEDGER.md", "HEAD~1")
A, A0 = doc("docs/AMC-AUTO-DEV-ARCHIVE.md", "HEAD"), doc("docs/AMC-AUTO-DEV-ARCHIVE.md", "HEAD~1")
S, S0 = doc("docs/AMC-AUTO-DEV-LESSONS.md", "HEAD"), doc("docs/AMC-AUTO-DEV-LESSONS.md", "HEAD~1")


def row(lines, prefix):
    hits = [line for line in lines if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


# --- Git and backup ---
head = git("rev-parse", "HEAD").strip()
check("backup HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == head, head=head[:7])
check("commits: records on the item commit on the previous records", git("rev-list", "--reverse", "HEAD~2..HEAD").split() == [git("rev-parse", "HEAD~1").strip(), git("rev-parse", "HEAD").strip()]
      and git("rev-parse", "--short", "HEAD~1").strip() == "68762f4" and git("rev-parse", "--short", "HEAD~2").strip() == "3439891")
check("tree clean on main", not git("status", "--porcelain").strip() and git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main")
check("records commit touches the three documents only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
# --- ledger: counters, floor row (whole-row comparison), test row, journal row, risk row, next work ---
counters = [int(row(L, f"| {label} |").split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check("counters", counters == [102, 100, 2, 27, 3, 3] == facts["counters_after"], counters=counters)
F, F0 = row(L, "| Sàn test |"), row(L0, "| Sàn test |")
PRE = "| Sàn test | Mặc định (SQLite): chạy lại ở lượt "
LOST = "Trước đó, lượt giao diện phần một của AD-60: `app/static/influence-desk.js`"
BACK = "Trước đó, lượt 22:52 ngày 14/12/2026 trên cây sạch `152d649` (giao diện phần một của AD-60: `app/static/influence-desk.js`"
EARLIER = "Trước đó, lượt 23:31 ngày 14/12/2026 trên cây sạch `1843293` ("
check("floor row: the broken link is gone and the repaired one is there once", F.count(LOST) == 0 and F.count(BACK) == 1 and F0.count(LOST) == 1)
check("floor row: the demoted head is there once, before the repaired link", F.count(EARLIER) == 1 and F.index(EARLIER) < F.index(BACK))
head_new = F[len(PRE):F.index(EARLIER)]
rest = F[F.index(EARLIER) + len(EARLIER):]
check("floor row WHOLE: new text = new head + «Trước đó, lượt » + (old row minus its head, link repaired)",
      F0.startswith(PRE) and F0[len(PRE):] == EARLIER[len("Trước đó, lượt "):] + rest.replace(BACK, LOST),
      old_head_len=len(F0) - len(PRE), new_head_len=len(head_new), rest=len(rest))
check("floor row head states the run below the floor", head_new.startswith("00:10 ngày 15/12/2026 trên cây sạch `68762f4` (") and "1232 phép thử thu thập, 757 đạt, 474 bỏ qua, 1 lỗi, 0 xfail, 43 subtest đạt (782,49 s): dưới sàn 758 đạt, sàn giữ nguyên" in head_new)
KT = row(L, "| Kiểm thử |")
check("test row keeps the floor and names the run below it", KT.startswith("| Kiểm thử | Mặc định 1232 phép thử trên SQLite: 758 đạt, 474 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lần đạt sàn gần nhất: lượt 23:31 ngày 14/12/2026, cây `1843293`; lượt 00:10 ngày 15/12/2026 trên cây `68762f4`: 757 đạt, 1 lỗi, 474 bỏ qua, 43 subtest đạt, dưới sàn 1 đạt"))
J = row(L, "| Lượt trước |")
check("journal row of the ledger: start cell, below the floor, the stall", J.startswith("| Lượt trước | Lượt định kỳ 2026-12-14, 23:44 đến " + labels["AT"] + ": `AD-60` (IN_PROGRESS)")
      and "1232 thu thập, 757 đạt, 1 lỗi, 474 bỏ qua: dưới sàn 1 đạt" in J and "từ 00:10 tới 02:32" in J and "không đổi số" not in J)
R = row(L, "| Trên máy có đồng hồ thô")
check("risk row counts the second meeting", "(đã gặp hai lần: lượt 01:19 ngày 12/12/2026 và lượt 102, 00:10 ngày 15/12/2026 trên cây `68762f4`" in R and R.endswith("sửa gốc ở lượt 103) | Vòng tự động (AD-54) | Mở từ lượt 01:19 ngày 12/12/2026 |"), tail=R[-60:])
for name in ("| Hạng mục đang làm |", "| Việc kế |", "**Checkpoint cho lượt kế"):
    r = row(L, name)
    check(f"next work in «{name.strip('|* ')}»: AD-54 first, part four the run after", "lượt 103 lấy khóa bằng mã `AD-54`" in r and "lượt 104" in r and "giao diện phần bốn (việc của sự kiện)" in r)
check("checkpoint time", row(L, "**Checkpoint cho lượt kế").startswith(f"**Checkpoint cho lượt kế (ghi lúc {labels['AT']} ngày {labels['WRITTEN']}).** Việc ưu tiên: lượt 103"))
R60 = row(L, "| AD-60 |")
check("AD-60 row: part three at the item commit, still IN_PROGRESS", R60.endswith("phần ba ở `68762f4` (lượt " + labels["AT"] + " ngày " + labels["WRITTEN"] + ": khối hồ sơ thỏa thuận trong panel thực thi, ba hành trình Chromium 3 đạt); còn giao diện phần bốn, năm, tài liệu và đóng L3 | IN_PROGRESS |"), tail=R60[-200:])
F10, F11 = row(L, "| 10. Acceptance criteria | Phần một"), row(L, "| 11. Test requirements | `tests/test_in")
check("sheet field 10 grows and still names what is missing", "Tiến độ lượt " + labels["AT"] + " ngày " + labels["WRITTEN"] + " (`68762f4`)" in F10 and F10.endswith("Chưa làm: giao diện phần bốn, năm, tài liệu module và đóng L3. |"))
check("sheet field 11 names the run below the floor", "Lượt 102: " in F11 and "757 đạt, 1 lỗi, 474 bỏ qua: dưới sàn 1 đạt" in F11 and F11.rstrip().endswith("không fingerprint mới. |"))
# --- archive and lessons: only lines gained ---
newA = [line for line in A if line and line not in A0]
newS = [line for line in S if line and line not in S0]
check("archive gained lines only", all(line in A for line in A0 if line) and len(A) - len(A0) == 5, gained=len(newA))
check("archive gained five lines: journal, decision, three measurements", len(newA) == 5 and [line[:2] for line in newA] == ["| ", "| ", "| ", "| ", "| "] and newA[0].startswith("| 2026-12-14, 23:44 đến " + labels["AT"] + " | AD-60 | ") and newA[1].startswith("| " + labels["WRITTEN"] + " | Khối hồ sơ thỏa thuận"))
check("archive journal row: six cells, below the floor, lock minutes, next work", all(line.count("|") == 7 for line in newA[:2]) and "dưới sàn 758 đạt, sàn giữ nguyên" in newA[0]
      and f"Lượt giữ khóa {facts['lock_minutes']} phút: bị treo từ 00:10 tới 02:32" in newA[0] and newA[0].endswith("| Lượt 103: sửa gốc rủi ro đồng hồ thô (AD-54); lượt 104: giao diện phần bốn (việc của sự kiện) của trang `#/influence` |"))
check("archive measurements: the suite, the old journey, the three journeys", newA[2].startswith("| Bộ mặc định trên SQLite, cây sạch `68762f4` (commit của ba tệp hạng mục), xong lúc 00:10 ngày " + labels["WRITTEN"])
      and "1232 phép thử thu thập, 757 đạt, 1 lỗi, 474 bỏ qua, 0 xfail, 43 subtest đạt (782,49 s). So với sàn (758 đạt, 474 bỏ qua): dưới sàn 1 đạt, sàn giữ nguyên." in newA[2]
      and "3 đạt (3,19 s, 2,95 s, 3,09 s)" in newA[2] and newA[3].startswith("| `tests/browser_influence.py`") and newA[4].startswith("| Ba hành trình của `tests/browser_influence_execution.py`") and "60 ảnh" in newA[4])
check("lessons gained one line, number 150", len(newS) == 1 and newS[0].startswith("150. ") and newS[0].endswith("Lượt 102."))
# --- facts, labels and logs ---
D = facts["default"]
check("facts: the run, the code, the suite below the floor", facts["run"] == 102 and facts["code"] == "68762f4" and facts["prev"] == "3439891" and D["exit"] == 1 and (D["passed"], facts["failed"], D["skipped"], D["subtests"]) == (757, "1", 474, 43) and facts["floor"] == [1232, 758, 474, 43] and facts["suite_at"] == "00:10")
check("facts: the three single runs pass", len(facts["solo"]) == 3 and all(facts["solo"][n][0] is None and facts["solo"][n][1] == "1" for n in facts["solo"]))
log = (W / "logs" / "AD-60k-default.log").read_text(encoding="utf-8", errors="replace")
check("default log: first line names the clean tree, last verdict and exit match the facts", log.split("\n")[0].startswith("tree 68762f4 uncommitted=0") and log.rstrip().split("\n")[-1].startswith("suite end 00:10:") and "pytest exit=1" in log and "1 failed, 757 passed, 474 skipped, 43 subtests passed in 782.49s" in log)
check("labels: lock day and start from the lock, release in the release log", labels["STARTED"] == "23:44" and labels["DAY"] == "2026-12-14" and ("nhả khóa lúc " + labels["RELEASE"]) in (W / "logs" / "AD-60k-release.log").read_text(encoding="utf-8", errors="replace"))
shots = sorted((E / "screens-102").glob("*.png"))
check("screens: 60 pictures and three observation files", len(shots) == 60 and sorted(p.name for p in (E / "screens-102").glob("*.json")) == ["browser-observations-agreements.json", "browser-observations-drafts.json", "browser-observations.json"], pictures=len(shots))
check("lock gone, token scan clean", not (W / "lab" / "RUN.lock").exists() and "SCAN clean" in (E / "token-scan-102.txt").read_text(encoding="utf-8"))

failed = [name for name, ok, _ in results if not ok]
out = [f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else " | " + json.dumps(shown, ensure_ascii=False, default=str)[:400]) for name, ok, shown in results]
out.append(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed | {failed}")
(E / "spotcheck-102.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
sys.exit(1 if failed else 0)
