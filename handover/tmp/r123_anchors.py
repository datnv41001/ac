"""Run 123 records agent: dump the anchors this closing needs from the real repo (read-only) into r123_anchors-out.txt.
Usage: r123_anchors.py <repo> <out>"""
import subprocess
import sys

repo, out = sys.argv[1], sys.argv[2]


def git(*args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
L = []


def put(title, text, cut=1500):
    L.append(f"##### {title} (len {len(text)})")
    L.append(text[:cut])


# ledger rows
for p in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Trong đó thất bại:", "| Lượt BUSY",
          "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |",
          "| Lịch |", "| Lượt trước |", "| Hạng mục đang làm |", "| Việc kế |", "| Kế tiếp |", "| Milestone |",
          "| Sàn test |", "| Fingerprint runtime |", "| Lab |", "| Kiểm thử |", "| Chờ chủ dự án |",
          "| Hạng mục của vòng tự động |", "| Chất lượng đầu ra |", "| AD-59 |"):
    for i, r in enumerate(led):
        if r.startswith(p):
            put(f"ledger line {i+1} {p}", r, 3300 if p in ("| Lượt trước |", "| Hạng mục đang làm |", "| Việc kế |", "| Kế tiếp |") else 2400)
            break
# checkpoint
cp = next(r for r in led if r.startswith("**Checkpoint cho lượt kế"))
put("ledger checkpoint", cp, 8000)
# the AD-59 sheet: heading and the 15 field-row heads (first 200 chars each)
h = next(i for i, r in enumerate(led) if r.startswith("### AD-59 · "))
put(f"ledger sheet heading line {h+1}", led[h], 300)
end = next(i for i in range(h + 1, len(led)) if led[i].startswith(("### ", "## ")))
for i in range(h, end):
    if led[i].startswith("| ") and led[i][2:4].strip(".").isdigit() or led[i].startswith("| Trường | Nội dung |"):
        put(f"ledger sheet line {i+1} field-head", led[i], 330)
put("ledger: line numbers of section headings", "; ".join(f"{i+1}:{r[:44]}" for i, r in enumerate(led) if r.startswith("## ")))
put("ledger total lines", str(len(led)))

# archive
put("archive lines 1..24 (top of part A)", "\n".join(f"{n+1}: {r[:220]}" for n, r in enumerate(arc[:24])))
# the journal table and its top rows
ji = next(i for i, r in enumerate(arc) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
put(f"archive journal table header line {ji+1}", "\n".join(f"{n+1}: {r[:260]}" for n, r in enumerate(arc[ji:ji + 8])))
# run 122 journal row (line 424) and the erratum precedent of run 116 (line 430)
put("archive line 424 (journal row of run 122, head 1700)", arc[423], 1700)
put("archive line 424 TAIL 700", arc[423][-700:], 800)
for n in (425, 426, 427, 428, 429, 430, 431, 432):
    put(f"archive line {n}", arc[n - 1], 1400)
# all erratum-like rows in part A (start with '| <date> (dòng đính chính')
err = [(i + 1, r) for i, r in enumerate(arc) if r.startswith("| 20") and "đính chính" in r[:120]]
put("archive erratum-like rows (count)", str(len(err)) + " | " + "; ".join(str(n) for n, _ in err[:20]))
for n, r in err[:4]:
    put(f"archive erratum row line {n}", r, 1500)
# part D: the measurement table of section D
di = next(i for i, r in enumerate(arc) if r.startswith("## D."))
put(f"archive part D heading line {di+1}", arc[di], 200)
put("archive lines after part D heading", "\n".join(f"{n+1}: {r[:230]}" for n, r in enumerate(arc[di:di + 14])))
mi = next(i for i, r in enumerate(arc) if r.startswith("| Bộ test | Kết quả |"))
put(f"archive part D measurement header line {mi+1}", "\n".join(f"{n+1}: {r[:240]}" for n, r in enumerate(arc[mi:mi + 8])))
wr = next(i for i, r in enumerate(arc) if r.startswith("| Cửa sổ tám lượt của review quản trị lần thứ 14"))
put(f"archive review-14 window row line {wr+1}", arc[wr][:1200])
# review 14 block start
ri = next(i for i, r in enumerate(arc) if r.startswith("**Review quản trị"))
put(f"archive review-14 header line {ri+1}", arc[ri], 400)
put("archive line 19-21", "\n".join(f"{n+1}: {r[:200]}" for n, r in enumerate(arc[18:21])))
# the lessons: last numbered line and count
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md").split("\n")
nums = [r for r in les if r[:3].rstrip(".").isdigit()]
put("lessons last", nums[-1][:400] if nums else "(none)")
put("lessons count", str(len(nums)))
# fingerprint row and lock record newest key
import json
lockdoc = json.loads(git("show", "HEAD:migrations/registry-runtime.lock.json"))
keys = list(lockdoc["fingerprints"])
put("runtime lock record", f"count {len(keys)} newest {keys[-1]}")
put("runtime lock: the newest entry value shape", str(lockdoc["fingerprints"][keys[-1]])[:400])
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print(len(L), "blocks written to", out)
