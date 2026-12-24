"""Run 70, spot check of the written records: read back from the committed files what the closing script meant to write. Every
expectation is built from the closing facts file and from Git; no phrase is typed twice. Read-only.
Usage: r70_spotcheck.py <repo> <W> <records commit>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, HEAD = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
F = json.loads((W / "evidence" / "AD-09" / "closing-facts-70.json").read_text(encoding="utf-8"))
D, N = F["default"], F["code"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ok = []


def check(name, condition):
    ok.append((name, bool(condition)))
    assert condition, name


git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()  # noqa: E731
check("head is the records commit", git("rev-parse", "--short=7", "HEAD") == HEAD)
check("tree clean", git("status", "--porcelain") == "")
check("records commit touches the three documents", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check("commits since the previous records", git("rev-list", "--reverse", "--count", F"{F['commits']['prev']}..HEAD") == "3")
lrows = [line for line in LEDGER.split("\n") if line.startswith("| ")]
check("item row", len([r for r in lrows if r.startswith("| AD-09 |") and r.endswith("| IN_PROGRESS |")]) == 1)
check("one item in progress", len([r for r in lrows if re.match(r"^\| (?:AD|XD)-\d+ \| ", r) and r.endswith("| IN_PROGRESS |")]) == F["items"][3])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), F["counters"]):
    check("counter " + label, len([r for r in lrows if r.startswith(f"| {label} | {value} |")]) == 1)
assert len(F["counters"]) == 6
check("items row", f"| Hạng mục của vòng tự động | {F['items'][0]} hạng mục (AD-00 đến AD-57): DONE {F['items'][1]}, OPEN {F['items'][2]}, IN_PROGRESS {F['items'][3]}, BLOCKED {F['items'][4]} (" in LEDGER)
check("previous run row", f"| Lượt trước | Lượt định kỳ {F['lock_day']}, {F['started']} đến {F['at']}: `AD-09` (IN_PROGRESS), không gọi mô hình." in LEDGER)
check("floor row", f"trên cây `{F['commits']['module']}` (" in LEDGER and f"{D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in LEDGER)
check("test row", f"| Kiểm thử | Mặc định {D['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {F['at']} ngày {F['day']}, cây `{F['commits']['module']}`;" in LEDGER)
check("checkpoint", f"**Checkpoint cho lượt kế (ghi lúc {F['at']} ngày {F['day']}).** Việc ưu tiên: lượt {F['run'] + 1} lấy khóa với mã `AD-09`" in LEDGER)
check("fingerprint", f"fingerprint mới nhất `{F['fingerprint']['short']}` ghi ở lượt {F['fingerprint']['at']} ngày {F['day']}" in LEDGER and f"{F['fingerprint']['count']} fingerprint trong tệp khóa" in LEDGER)
ke = [line for line in lrows if line.startswith("| Kế tiếp |")]
check("next row", len(ke) == 1 and ke[0].endswith(f"Lượt {F['run']} ({F['at']}): mở AD-09 bằng phiếu (`{F['commits']['sheet']}`), dữ liệu và API của MKT-14 với phép thử đạt trên SQLite và PostgreSQL lab (`{F['commits']['module']}`) |"))
h = LEDGER.index("### AD-09 · MKT-14 PR & Influence trong sandbox")
e = LEDGER.index("\n### ", h + 1) if "\n### " in LEDGER[h + 1:] else LEDGER.index("\n## 9.", h)
sheet = LEDGER[h:e]
fields = [line for line in sheet.split("\n") if re.match(r"^\| \d+\. ", line)]
check("sheet has fifteen fields", len(fields) == 15)
check("the progress of this run is in four fields and field 10 points to them", sum(f"lượt {F['at']}" in line for line in fields) == 4
      and sum(f"Có từ lượt {F['at']}: (1), (2) và (3) trong `{F['commits']['module']}`." in line for line in fields) == 1
      and sum(line.startswith("| 10. ") and "Tiến độ ghi ở trường 11 và trường 15" in line for line in fields) == 1)
check("field lengths", max(len(line) for line in fields) >= F["lengths"]["10. Acceptance criteria"] and max(F["lengths"].values()) <= 1500)
journal = [line for line in ARCHIVE.split("\n") if line.startswith(f"| {F['lock_day']}, {F['started']} đến {F['at']} | AD-09 |")]
check("journal row", len(journal) == 1 and journal[0].count(" | ") == 5 and journal[0].endswith(f"| Lượt {F['run'] + 1}: giao diện của module PR & Influence với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím, rồi rà sáu tiêu chí và đóng hạng mục |"))
decisions = [line for line in ARCHIVE.split("\n") if line.startswith(f"| {F['day']} | ") and "brief" in line.lower() or line.startswith(f"| {F['day']} | Bỏ bộ lọc") or line.startswith(f"| {F['day']} | Tệp migration của dòng mới")]
check("five decision rows of six cells", len(decisions) == 5 and all(line.count(" | ") == 5 for line in decisions))
measure = [line for line in ARCHIVE.split("\n") if line.startswith(f"| Bộ mặc định, cây `{F['commits']['module']}`, lượt {F['at']} ngày {F['day']} |")]
check("measure row", len(measure) == 1 and measure[0].count(" | ") == 1 and f"{D['passed']} đạt, {D['skipped']} bỏ qua" in measure[0] and f"{F['lab']['passed']} đạt" in measure[0])
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons", [int(line.split(".")[0]) for line in numbered[-5:]] == [112, 113, 114, 115, 116] and all(f"lượt {F['run']}" in line for line in numbered[-4:]))
check("risk row", len([line for line in lrows if line.startswith("| MKT-14 ở sandbox (AD-09, lượt ") and line.count(" | ") == 3]) == 1)
for name, good in ok:
    print(("ok   " if good else "FAIL ") + name)
print(f"{sum(good for _, good in ok)} ok, {sum(not good for _, good in ok)} failed, of {len(ok)}")
sys.exit(0 if all(good for _, good in ok) else 1)
