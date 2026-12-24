"""r116 helper: print every anchor line of the ledger and the archive at HEAD of <repo> (read-only), plus the diff of the
records commit of run 109 in the archive (how a fingerprint row is added). Writes nothing outside W/tmp/r116-w.
Usage: r116_rec_anchors.py <repo> <W> [<gitrev>]"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
REV = sys.argv[3] if len(sys.argv) > 3 else "HEAD"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


ledger = git("show", f"{REV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
archive = git("show", f"{REV}:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
out = []
ADD = out.append

ADD("=== LEDGER section 0: counters ===")
for i, line in enumerate(ledger):
    if re.match(r"^\| (Lượt đã lấy khóa|Trong đó có tiến triển|Trong đó thất bại|Lượt BUSY|Lượt có tiến triển từ review 8|Lượt có tiến triển từ lần rà 32|Fingerprint runtime|Hạng mục của vòng tự động) ", line):
        ADD(f"[{i}] {line}")

ADD("=== named rows ===")
for prefix in ("| Lịch |", "| Milestone |", "| Sàn test |", "| Kiểm thử |", "| Lượt trước |", "| Hạng mục đang làm |", "| Việc kế |", "| Kế tiếp |", "**Checkpoint cho lượt kế", "| Chờ chủ dự án |"):
    found = [i for i, line in enumerate(ledger) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, found)
    ADD(f"[{found[0]}] {ledger[found[0]]}")

ADD("=== section 7: the row of AD-59 ===")
for i, line in enumerate(ledger):
    if re.match(r"^\| AD-59 \|", line):
        ADD(f"[{i}] {line}")

ADD("=== section 8: the sheet of AD-59 (all rows) ===")
start = next(i for i, line in enumerate(ledger) if line.startswith("### AD-59 · "))
end = next(i for i in range(start + 1, len(ledger)) if ledger[i].startswith(("### ", "## ")))
ADD(f"heading [{start}] {ledger[start]}")
for i in range(start, end):
    if re.match(r"^\| \d+\. ", ledger[i]):
        ADD(f"[{i}] {ledger[i]}")
ADD(f"after-sheet [{end}] {ledger[end]}")

ADD("")
ADD("=== ARCHIVE part D: the fingerprint table ===")
di = next(i for i, line in enumerate(archive) if line == "| Lần | Commit | Interpreter | Fingerprint | Lý do |")
ADD(f"header [{di}] {archive[di]}")
ADD(f"sep [{di + 1}] {archive[di + 1]}")
k = di + 2
while k < len(archive) and archive[k].startswith("| "):
    ADD(f"[{k}] {archive[k]}")
    k += 1
    if k - di > 12:
        ADD("…")
        break

ADD("")
ADD("=== ARCHIVE: journal table head ===")
ji = next(i for i, line in enumerate(archive) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ADD(f"header [{ji}] {archive[ji]}")
for j in range(ji, min(ji + 6, len(archive))):
    ADD(f"[{j}] {archive[j][:400]}{' …' if len(archive[j]) > 400 else ''}")

ADD("")
ADD("=== ARCHIVE: measurements table head ===")
mi = next(i for i, line in enumerate(archive) if line == "| Bộ test | Kết quả |")
for j in range(mi, mi + 4):
    ADD(f"[{j}] {archive[j][:400]}{' …' if len(archive[j]) > 400 else ''}")

ADD("")
ADD("=== run 109 records commit in the archive (subject AD-60 run 109 records) ===")
ADD(git("log", "-5", "--format=%h %s", "--", "docs/AMC-AUTO-DEV-ARCHIVE.md"))
hashes = git("log", "--format=%h", "--grep=^AD-60 run 109 records", "-1", "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").strip()
ADD(f"records commit of run 109: {hashes}")
diff = git("show", "--format=", hashes, "--", "docs/AMC-AUTO-DEV-ARCHIVE.md")
lines = diff.split("\n")
fp = [line for line in lines if line.startswith("+| ") and "cpython" in line]
ADD("fingerprint rows added by run 109:")
for line in fp:
    ADD("  " + line)
jr = [line for line in lines if line.startswith("+| 2026-")]
ADD(f"journal/measurement/decision rows added by run 109: {len(jr)} rows; first two:")
for line in jr[:2]:
    ADD("  " + line[:400])

text = "\n".join(out)
dest = W / "tmp" / "r116-w" / "anchors.txt"
dest.write_text(text + "\n", encoding="utf-8")
print(text)
print(f"\n[saved to {dest}]")
