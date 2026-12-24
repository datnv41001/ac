"""Run 115: spot check of the committed records of run 115, by command on the repository and the archive (reads the files, changes nothing).
Usage: r115_spotcheck.py <repo> <evidence dir of AD-59> [--seeded <label file>]
Every check prints ok or RED; the exit code is 1 when a check is red. --seeded is only a label for the output."""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, E = Path(sys.argv[1]), Path(sys.argv[2])
SEED = "--seeded" in sys.argv
out, red = [], 0


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


def check(name, ok):
    global red
    out.append(f"{'RED ' if not ok else 'ok  '}{name}")
    red += not ok


F = json.loads((E / "closing-facts-115.json").read_text(encoding="utf-8"))
AT, DAY, C, I = F["at"], F["day"], F["counters_after"], F["items"]
led = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
arc = (repo / "docs/AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
les = (repo / "docs/AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
row = lambda prefix: next((l for l in led if l.startswith(prefix)), "")  # noqa: E731
num = lambda label: int(row(f"| {label} |").split("|")[2]) if row(f"| {label} |") else -1  # noqa: E731
check("commit on top of the records commit of run 114", git("log", "-1", "--format=%P").strip().startswith("33e1031"))
changed = sorted(l.strip() for l in git("diff", "--name-only", "HEAD~1", "HEAD").split("\n") if l.strip())
check("three record documents changed, nothing else", changed == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check("six counters equal the facts file", [num(x) for x in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")] == C == [115, 113, 2, 27, 0, 16])
check("note of the review counter", row("| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip() == f"Sau review quản trị lần thứ 14; review gần nhất ở đầu lượt {AT} ngày {DAY}")
lich = row("| Lịch |")
check("schedule: review 14 at the head of run 115, review 15 at run 123, ra 32 at run 131", f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ 14), lần thứ 15 mở ở đầu lượt 123 " in lich and "lần kế ở đầu lượt 131 " in lich)
check("schedule: 115 locked runs and 113 with progress in words", "Một trăm mười lăm lượt định kỳ có khóa tính đến lượt này; trong đó một trăm mười ba lượt có tiến triển" in lich)
check("item row AD-59 is IN_PROGRESS", row("| AD-59 |").rstrip().endswith("| IN_PROGRESS |"))
check("item summary: 62, DONE 25, OPEN 33, IN_PROGRESS 1, BLOCKED 3", "62 hạng mục (AD-00 đến AD-61): DONE 25, OPEN 33, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in row("| Hạng mục của vòng tự động |"))
heads = [n for n, l in enumerate(led) if l.startswith("### AD-59 · ")]
check("sheet heading of AD-59 exactly once", len(heads) == 1)
start = heads[0] if heads else 0
end = next((n for n in range(start + 1, len(led)) if led[n].startswith("## ")), len(led))
fields = [l for l in led[start:end] if re.match(r"^\| \d+\. ", l)]
check("sheet has 15 numbered fields before section 9", [l.split(".")[0][2:] for l in fields] == [str(n) for n in range(1, 16)] and led[end].startswith("## 9. ") and led[start + 2].startswith(f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã"))


def body(number):
    return " | ".join(next(l for l in fields if l.startswith(f"| {number}. ")).rstrip()[2:-1].split(" | ")[1:])


check("sheet: field 10 within 700 characters, field 11 within 500", len(body(10)) <= 700 and len(body(11)) <= 500 and (len(body(10)), len(body(11))) == (F["sheet"]["field10"], F["sheet"]["field11"]))
check("sheet: no brace placeholder left", not any("{" in l or "}" in l for l in led[start:end]))
s9 = [l for l in led if "lượt 66 đến 97" in l and "1212" in l]
check("section 9: the ra-32 sentence names 32 lock-holding runs and 1148 minutes for the 31 runs with progress", len(s9) == 1 and "32 lượt có khóa từ lượt 66 đến 97 (31 lượt có tiến triển và lượt 71 không ra kết quả) giữ khóa 1212 phút (20,2 giờ), trung bình 38; riêng 31 lượt có tiến triển giữ khóa 1148 phút, trung bình 37;" in s9[0])
reviews = [n for n, l in enumerate(arc) if l.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 14) ·")]
check("review 14 is the newest review block of archive part A", len(reviews) == 1 and arc[reviews[0]].startswith(f"**Review quản trị sau tám lượt có tiến triển (lần thứ 14) · viết lúc {AT} ngày {DAY} ở đầu lượt 115 ·") and not any(l.startswith("**Review quản trị") for l in arc[:reviews[0]]))
points = [l[:12] for l in arc[reviews[0]:reviews[0] + 14] if re.match(r"^\d+\. \*\*", l)] if reviews else []
check("review 14 has its ten numbered points and the scope line", len(points) == 10 and arc[reviews[0] + 1].startswith("Phạm vi: tám lượt định kỳ có khóa, từ lượt 107") if reviews else False)
jh = next(n for n, l in enumerate(arc) if l.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
jrows = [l for l in arc[jh + 2:] if l.startswith("| 20")]
check("journal: first row is run 115 with six cells", jrows[0].startswith(f"| 2026-12-15, {F['lock'][19:24]} đến {AT} | AD-59 |") and jrows[0].count(" | ") == 5 and "Review quản trị lần thứ 14" in jrows[0] and "Lượt 116: mã phần một" in jrows[0])
check("journal: run 114, then the erratum row, then the unchanged malformed row of run 113", jrows[1].startswith("| 2026-12-15, 22:20 đến 22:21 | AD-60 | Đóng") and "đính chính dòng ngay dưới đây, nhật ký của lượt 113" in jrows[2] and jrows[2].count(" | ") == 5 and jrows[3].startswith("| 2026-12-15, 13:58 đến 15:15 |") and jrows[3].count(" | ") == 4)
dh = next(n for n, l in enumerate(arc) if l.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
drows = [l for l in arc[dh + 2:] if re.match(r"^\| \d\d", l)][:8]  # rows are dated day-first (15/12/2026)
check("decisions: eight rows of this run at the top of part B, six cells each", all(l.startswith(f"| {DAY} | ") and l.count(" | ") == 5 for l in drows) and sum("AD-59" in l for l in drows) >= 2 and drows[0].startswith("| 15/12/2026 | Chia `AD-59`") if DAY == "15/12/2026" else all(l.startswith(f"| {DAY} | ") and l.count(" | ") == 5 for l in drows))
sh = next(n for n, l in enumerate(arc) if l.startswith("| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |"))
srows = [l for l in arc[sh + 2:] if re.match(r"^\| \d\d", l)][:3]
check("sources: three rows of this run at the top of part C, six cells each", all(l.startswith(f"| {DAY} | ") and l.count(" | ") == 5 for l in srows) and sum("https://" in l for l in srows) == 3)
mh = next(n for n, l in enumerate(arc) if l.startswith("| Bộ test | Kết quả |"))
mrow = next(l for l in arc[mh + 2:] if l.startswith("| 20") or l.startswith("| Cửa sổ"))
check("measurement row of the review window at the top of its table", mrow.startswith("| Cửa sổ tám lượt của review quản trị lần thứ 14 (lượt 107 đến 114)") and "giữ khóa 299 phút" in mrow and mrow.count(" | ") == 1)
check("archive only gained lines since the records commit of run 114", git("diff", "--numstat", "HEAD~1", "HEAD", "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\t")[1] == "0")
check("next-work row ends with the segment of run 115", row("| Kế tiếp |").rstrip().endswith(f"; Lượt 115 ({AT}): review quản trị lần thứ 14 (tám lượt 107 đến 114 giữ khóa 299 phút, kiểm bằng script riêng), mở `AD-59` bằng phiếu 15 trường ở mục 8 trước khi viết mã (8 quyết định ở lưu trữ phần B, 3 nguồn ở phần C), sửa câu số ở khối rà 32 lần thứ ba của mục 9, không đổi mã, không chạy test |"))
cp = row("**Checkpoint cho lượt kế")
check("checkpoint: written by this run, names run 116 with code AD-59 and the repaired sentence", cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 116 lấy khóa bằng mã `AD-59` (đang IN_PROGRESS;") and "Lượt 115 sửa một câu số ở khối rà 32 lần thứ ba của mục 9" in cp and "Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in cp)
last = [l for l in les if re.match(r"^\d+\. ", l)][-1]
check("lessons: the last lesson is number 163 of run 115", last.startswith("163. ") and last.rstrip().endswith("Lượt 115.") and sum(1 for l in les if re.match(r"^\d+\. ", l)) == 163)
diff = git("diff", "HEAD~1", "HEAD")
check("no token line and no secret-like text in the commit", not re.search(r"token=", diff) and not re.search(r"postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S|sk-[A-Za-z0-9]{20,}", diff))
out.append(f"RESULT: spotcheck-115 {len(out) - red} ok, {red} red{' (seeded copy)' if SEED else ''}")
print("\n".join(out))
sys.exit(1 if red else 0)
