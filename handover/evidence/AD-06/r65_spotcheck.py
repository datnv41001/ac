"""Read-only spot check of the records written by run 65, read back from the real files. Every expected value is derived
from the files or passed in; nothing is typed twice.
Usage: r65_spotcheck.py <repo> <W> <run>"""
import re
import sys
from collections import Counter
from pathlib import Path

repo, W, run = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
facts = __import__("json").loads((W / "evidence" / "AD-06" / f"closing-facts-{run}.json").read_text(encoding="utf-8"))
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
lessons = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").split("\n")
out = []


def one(rows, prefix):
    hits = [n for n, line in enumerate(rows) if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


at, day = facts["at"], facts["day"]
out.append(f"line 5: {ledger[4][:60]}")
assert ledger[4].startswith("**Trạng thái lịch: ĐANG CHẠY.**")
heads = [n for n, line in enumerate(ledger) if line.startswith("### ")]
assert [ledger[n][:10] for n in heads] == ["### AD-35 "], heads
out.append(f"section 8 headings left: {[ledger[n][:40] for n in heads]}")
counters = [int(ledger[one(ledger, f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert counters == facts["counters"], counters
out.append(f"counters: {counters}")
row = ledger[one(ledger, "| AD-06 |")]
assert row.rstrip().endswith("| DONE |") and f"(`{facts['head']}`)" in row and "IN_PROGRESS" not in row, row[-200:]
items = [r for r in ledger if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
assert (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (facts["items"]["total"], facts["items"]["done"], 39, 0, 3), tally
assert ledger[one(ledger, "| Hạng mục của vòng tự động |")] == f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {tally['DONE']}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |"
for prefix, needle in (("| Hạng mục đang làm |", "Không còn hạng mục IN_PROGRESS"), ("| Lượt trước |", f"2026-12-13, {facts['started']} đến {at}: `AD-06` (DONE)"), ("| Lịch |", f"lần rà 32 gần nhất ở đầu lượt {at} ngày {day} (lần thứ hai), lần kế ở đầu lượt {run + 32}"),
                       ("| Sàn test |", f"chạy lại ở lượt {at} ngày {day} trên cây `{facts['head']}`"), ("| Giai đoạn |", "AD-06 đóng ở mức L3 trong lab"), ("| Kiểm thử |", f"cây `{facts['head']}`;")):
    line = ledger[one(ledger, prefix)]
    assert needle in line, (prefix, needle)
assert "IN_PROGRESS: AD-06 đóng" in ledger[one(ledger, "| Hạng mục đang làm |")] and not any("đang làm (IN_PROGRESS)" in line for line in ledger)
r32 = [n for n, line in enumerate(ledger) if line.startswith("**Rà 32 (")]
assert len(r32) == 2 and ledger[r32[0]].startswith("**Rà 32 (ghi ở lượt") and ledger[r32[1]].startswith(f"**Rà 32 (lần thứ hai; ghi ở lượt {at} ngày {day}") and ledger[r32[1] + 1] == "", [ledger[n][:30] for n in r32]
assert sum(line.startswith("**Checkpoint cho lượt kế (ghi lúc") for line in ledger) == 1
out.append(f"rà 32 paragraphs at lines {[n + 1 for n in r32]}")
# --- the archive -----------------------------------------------------------------------------------------------------------------------------
e = next(n for n, line in enumerate(archive) if line.startswith("### AD-06 · SAA-09 Support/Admin trong sandbox"))
f_ = one(archive, "## F. Kiểm chứng lịch tự động")
part_e = one(archive, "## E.")
assert part_e < e < f_ and archive[e - 1].startswith("**Thách thức dành cho người phản biện.**") and archive[e + 1] == "" and archive[e + 2].startswith(f"Đóng ở lượt định kỳ {at} ngày {day}. Mức đạt: L3 trong lab")
assert archive[f_ - 1] == "" and archive[f_ - 2].startswith("**Thách thức dành cho người phản biện.**")
block = archive[e:f_ - 1]
k = next(n for n, line in enumerate(block) if line.startswith("**Kết quả.**"))
# heading, blank, closing line, blank, two intro paragraphs, table header, separator, fifteen fields, blank, result, blank, challenge.
assert block[k - 1] == "" and block[k + 1] == "" and block[k + 2].startswith("**Thách thức dành cho người phản biện.**") and len(block) == facts["part_e_block"], (len(block), k, facts["part_e_block"])
fields = [int(m.group(1)) for line in block if (m := re.match(r"^\| (\d+)\. ", line))]
assert fields == list(range(1, 16)), fields
out.append(f"part E: AD-06 sheet lines {e + 1}-{f_}, block {len(block)} lines, fields {len(fields)}; before `## F.` at line {f_ + 1}")
a = next(n for n, line in enumerate(archive) if line.startswith("**Review quản trị"))
assert archive[a].startswith("**Review quản trị sau ba mươi hai lượt có tiến triển (rà 32, lần thứ hai)") and archive[a - 1] == "" and a < one(archive, "## B.")
numbered = [int(m.group(1)) for line in archive[a:a + facts["review_lines"]] for m in [re.match(r"^(\d+)\. \*\*", line)] if m]
assert numbered == list(range(1, 11)), numbered
first_review = archive[a + facts["review_lines"] + 1]
assert archive[a + facts["review_lines"]] == ""
assert first_review.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 7)"), first_review[:60]
out.append(f"review block at lines {a + 1}-{a + 23}, next block: {first_review[:60]}")
header = one(archive, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert archive[header + 2].startswith(f"| 2026-12-13, {facts['started']} đến {at} | AD-06 |") and archive[header + 2].count(" | ") == 5, archive[header + 2][:70]
b = one(archive, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
new_decisions = [archive[b + 2 + k] for k in range(3)]
assert all(r.startswith(f"| {day} | ") and r.count(" | ") == 5 for r in new_decisions) and "Phép thử audit đọc bảng" in new_decisions[0] and "Đóng AD-06 (SAA-09 trong sandbox)" in new_decisions[1] and "Lộ trình giữ thứ tự sau lần rà 32 lần thứ hai" in new_decisions[2]
d = one(archive, "| Bộ test | Kết quả |")
assert archive[d + 2].startswith(f"| Bộ mặc định, cây `{facts['head']}`, lượt {at} ngày {day} | ")
out.append(f"journal row line {header + 3}; three decision rows lines {b + 3}-{b + 5}; measure row line {d + 3}")
# --- lessons and the two module docs ------------------------------------------------------------------------------------------------------------
numbered_lessons = [int(m.group(1)) for line in lessons for m in [re.match(r"^(\d+)\. ", line)] if m]
assert numbered_lessons == list(range(1, 102)), numbered_lessons[-3:]
out.append(f"lessons: {len(numbered_lessons)} numbered, last starts: {lessons[-1][:60]}")
status = (repo / "docs" / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8").split("\n")
trace = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8").split("\n")
assert sum(line.startswith("**Hỗ trợ và sự cố (SAA-09) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-06` đóng ở mức L3 trong lab.**") for line in status) == 1
assert sum(line.startswith("| SAA-09 | Support/Admin | in_progress |") and "mục `AD-06` đóng ngày" in line for line in trace) == 1
out.append("docs: the SAA-09 status line and the PR9 row state the closing")
out.append("SPOTCHECK OK")
(W / "logs" / f"AD-06c-spotcheck.log").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
