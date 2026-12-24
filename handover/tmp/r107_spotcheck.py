"""Run 107: read the committed records of run 107 back with commands of their own (Git, the ledger, the archive, the lessons, the
logs and the evidence folder) and compare them with what the run measured. Every expectation is read from Git, from the run's own
fact files or from another row; nothing is typed from memory. Prints ok / FAIL per check and exits 1 when one failed.
Usage: r107_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


def row(rows, prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def check(name, ok):
    results.append((name, bool(ok)))
    print(("ok   " if ok else "FAIL ") + name)


led, led_old = text_at("HEAD", "docs/AMC-AUTO-DEV-LEDGER.md"), text_at("HEAD~1", "docs/AMC-AUTO-DEV-LEDGER.md")
arc, arc_old = text_at("HEAD", "docs/AMC-AUTO-DEV-ARCHIVE.md"), text_at("HEAD~1", "docs/AMC-AUTO-DEV-ARCHIVE.md")
les, les_old = text_at("HEAD", "docs/AMC-AUTO-DEV-LESSONS.md"), text_at("HEAD~1", "docs/AMC-AUTO-DEV-LESSONS.md")
R, RO = led.split("\n"), led_old.split("\n")
F = json.loads((E / "closing-facts-107.json").read_text(encoding="utf-8"))
RV = json.loads((E / "review13-facts.json").read_text(encoding="utf-8"))
AT, DAY = F["at"], F["day"]
# --- Git and the lock ---------------------------------------------------------------------------------------------------------------------
check("HEAD equals the backup and the tree is clean", git("rev-parse", "HEAD").strip() == (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() and not git("status", "--porcelain").strip())
check("the records commit touches the three record documents only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", "HEAD").strip().split("\n")}
check("ledger 13 lines changed, archive 15 added, lessons 1 added", numstat["docs/AMC-AUTO-DEV-LEDGER.md"] == (13, 13) and numstat["docs/AMC-AUTO-DEV-ARCHIVE.md"] == (15, 0) and numstat["docs/AMC-AUTO-DEV-LESSONS.md"] == (1, 0))
check("no lock file is left", not (W / "lab" / "RUN.lock").exists())
token = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-60n-run-begin.out").read_text(encoding="utf-8", errors="replace")).group(1)
check("the token of the run is in none of the committed documents", token not in led + arc + les)
# --- protected sections and untouched rows ------------------------------------------------------------------------------------------------
def sections(text):
    out, name = {}, None
    for line in text.split("\n"):
        m = re.match(r"^## (\d+)\. ", line)
        if m:
            name = m.group(1)
        if name is not None:
            out[name] = out.get(name, "") + line + "\n"
    return out


S, SO = sections(led), sections(led_old)
check("sections 1, 3, 4, 5, 6, 10 identical to the previous commit", all(S[n] == SO[n] for n in ("1", "3", "4", "5", "6", "10")))
check("only sections 0, 8 and 12 changed", sorted(n for n in S if n in SO and S[n] != SO[n]) == ["0", "12", "8"] and set(S) == set(SO))
check("the floor row and «Kiểm thử» are unchanged", row(R, "| Sàn test |") == row(RO, "| Sàn test |") and row(R, "| Kiểm thử |") == row(RO, "| Kiểm thử |"))
items = [r for r in R if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
check("62 items: DONE 24, OPEN 34, IN_PROGRESS 1, BLOCKED-OWNER 3; the AD-60 row unchanged", (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3) and row(R, "| AD-60 |") == row(RO, "| AD-60 |") and row(R, "| AD-60 |").rstrip().endswith("| IN_PROGRESS |"))
# --- counters, schedule, milestone --------------------------------------------------------------------------------------------------------
labels = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
          "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
new = [int(row(R, f"| {label} |").split("|")[2].strip()) for label in labels]
old = [int(row(RO, f"| {label} |").split("|")[2].strip()) for label in labels]
check("counters 107 / 105 / 2 / 27 / 0 / 8: lock, progress and ra-32 counters +1, the review counter reset to 0, failed and lockless unchanged",
      new == F["counters_after"] == [107, 105, 2, 27, 0, 8] and new[:4] == [old[0] + 1, old[1] + 1, old[2], old[3]] and new[4] == 0 and new[5] == old[5] + 1 and new[1] + new[2] == new[0])
lich = row(R, "| Lịch |")
check("«Lịch» names review 13 at the write time of the run and review 14 at the head of run 115; ra 32 unchanged",
      f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ 13), lần thứ 14 mở ở đầu lượt 115 " in lich and "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
      and "lần thứ 14 mở ở đầu lượt 107" not in lich)
check("counter note: «Sau review quản trị lần thứ 13» with the write time of «Lịch»", row(R, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip() == f"Sau review quản trị lần thứ 13; review gần nhất ở đầu lượt {AT} ngày {DAY}")
check("«Lịch»: nineteenth consecutive active arrival at runs 106 and 107, one hundred and seven runs with a lock, one hundred and five with progress"
      " (OPEN ERROR of run 107 at HEAD 76d8a81: the row names run 105 where 106 is meant; to repair in the records of run 108)",
      "ở đầu lượt 106 và lượt 107 (lượt 107 mở lúc 06:02, 5 phút sau khi lượt 106 nhả khóa lúc 05:56:53), lượt thứ mười chín liên tiếp" in lich
      and re.search(r"Một trăm bảy lượt định kỳ có khóa tính đến lượt này; trong đó một trăm lăm lượt có tiến triển", lich) is not None)
ms, ms_old = row(R, "| Milestone |"), row(RO, "| Milestone |")
INNER = re.search(r"Review quản trị sau tám lượt có tiến triển: (.+?) \(lưu trữ phần A\)\.", ms_old)
FIRST = "lần thứ 12 viết ở lượt 22:04 ngày 14/12/2026, "
# the sentence keeps the three previous reviews and drops the oldest one; expected text built from the previous commit, not typed
assert INNER and INNER.group(1).startswith(FIRST) and INNER.group(1).count(" và ") == 1, INNER and INNER.group(1)
EXPECTED_MS = f"Review quản trị sau tám lượt có tiến triển: lần thứ 13 viết ở lượt {AT} ngày {DAY}, lần thứ 12 ở lượt 22:04 ngày 14/12/2026, " + INNER.group(1)[len(FIRST):].rsplit(" و", 1)[0].rsplit(" và ", 1)[0] + " (lưu trữ phần A)."
check("«Milestone» lists review 13 first, then 12, 11 and 10 (the previous list minus its oldest entry), and no longer 9",
      EXPECTED_MS in ms and "lần thứ 9 ở lượt 21:42 ngày 13/12/2026" not in ms and "lần thứ 12 viết ở lượt" not in ms.split("Review quản trị sau tám lượt có tiến triển:", 1)[1])
# --- the review in the archive -------------------------------------------------------------------------------------------------------------
A = arc.split("\n")
h13 = [i for i, line in enumerate(A) if line.startswith(f"**Review quản trị sau tám lượt có tiến triển (lần thứ 13) · viết lúc {AT} ngày {DAY} ở đầu lượt 107 · ")]
h12 = [i for i, line in enumerate(A) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 12) · viết lúc")]
table = [i for i, line in enumerate(A) if re.match(r"^\| 2026-12-1[45], \d\d:\d\d đến \d\d:\d\d \| ", line)]
check("the heading of review 13 exists once, above review 12 and above the run table", len(h13) == 1 and len(h12) == 1 and table and h13[0] < h12[0] < min(table))
points = [line for line in A[h13[0]:h12[0]] if re.match(r"^\d+\. \*\*", line)]
check("review 13 has ten numbered points between its heading and review 12", len(points) == 10 and [int(p.split(".")[0]) for p in points] == list(range(1, 11)))
p2 = next(p for p in points if p.startswith("2. **Thời gian.**"))
check("point 2 carries the minutes of the fact file (352 total, longest 179 at run 102, shortest 17 at run 104, previous window 513)",
      RV["minutes_total"] == 352 and RV["minutes_longest"] == 179 and RV["minutes_shortest"] == 17 and RV["previous_window"]["minutes"] == 513
      and f"Tám lượt giữ khóa {RV['minutes_total']} phút" in p2 and f"dài nhất {RV['minutes_longest']} (lượt 102," in p2 and f"ngắn nhất {RV['minutes_shortest']} (lượt 104," in p2
      and f"Cửa sổ trước dùng {RV['previous_window']['minutes']} phút" in p2)
check("the facts file holds eight lock-holding rows of runs 99 to 106 and no failed run", len(RV["rows"]) == 8 and RV["failed_runs"] == 0 and RV["rows"][0]["review"] and RV["rows"][0]["start"] == "21:37" and RV["rows"][-1]["start"] == "05:32")
check("the archive gained exactly 15 lines: 12 of the review, the journal row, one measurement row, one blank", numstat["docs/AMC-AUTO-DEV-ARCHIVE.md"][0] == 15 and len(points) == 10)
# --- journal, measurement, lesson ----------------------------------------------------------------------------------------------------------
j = A[table[0]]
cells = [c.strip() for c in j.split(" | ")]
check("the journal row of run 107 is the first row of the table with six cells and the lock start of the lock copy",
      j.startswith(f"| 2026-12-15, 06:02 đến {AT} | AD-60 | Review quản trị lần thứ 13 viết ở đầu lượt") and j.count(" | ") == 5 and "started=2026-12-15T06:02:50" in (W / "logs" / "AD-60n-lock.txt").read_text(encoding="utf-8")
      and f"tám lượt 99 đến 106 giữ khóa {RV['minutes_total']} phút" in j and "không gọi mô hình" in j and cells[-1].startswith("Lượt 108: tài liệu module"))
check("the journal rows of the eight runs of the window (start times of the fact file, newest first) are the next eight rows of the table",
      all(A[table[i]].startswith(f"| {r['day']}, {r['start']} đến ") for i, r in enumerate(reversed(RV["rows"]), start=1)) and len(table) >= 9)
m = [line for line in A if line.startswith("| Cửa sổ tám lượt của review quản trị lần thứ 13 (lượt 99 đến 106)")]
check("one measurement row of the window with two cells", len(m) == 1 and m[0].count(" | ") == 1 and f"tám lượt giữ khóa {RV['minutes_total']} phút" in m[0])
numbered = [line for line in les.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons grow by one to 155, the new one about choosing a records commit by its subject", len(numbered) == 155 and numbered[-1].startswith("155. Chọn commit ghi sổ của một lượt bằng đầu chủ đề") and len([line for line in les_old.split("\n") if re.match(r"^\d+\. ", line)]) == 154)
# --- the handoff rows of the ledger --------------------------------------------------------------------------------------------------------
check("«Lượt trước» describes run 107", row(R, "| Lượt trước |").startswith(f"| Lượt trước | Lượt định kỳ 2026-12-15, 06:02 đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ 13 viết ở đầu lượt"))
hd, vk = row(R, "| Hạng mục đang làm |"), row(R, "| Việc kế |")
check("«Hạng mục đang làm» and «Việc kế» hand over to run 108 (module document) and no longer open run 107 with the review",
      "Việc kế: lượt 108 lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có (review 8 lần thứ 13 đã viết ở lượt 107)" in hd
      and "lượt 107 mở bằng review 8 lần thứ 13" not in hd + vk + row(R, "**Checkpoint cho lượt kế")
      and "Việc kế: lượt 108 lấy khóa bằng mã `AD-60` và viết tài liệu module" in vk and "lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence" in vk)
check("«Việc kế»: the review sentence names 13, 107, 14 and 115; the model list names r107.py",
      f"Review quản trị lần thứ 13 viết ở đầu lượt 107 (sau tám lượt có khóa kể từ review lần thứ 12, không lượt nào thất bại hay không có khóa ở giữa), lần thứ 14 mở ở đầu lượt 115 " in vk
      and "lần rà 32 lần thứ ba ở đầu lượt 99, lần kế ở đầu lượt 131 " in vk and "`$W/tmp/r107.py` cho lượt chỉ có review 8" in vk)
ke = row(R, "| Kế tiếp |")
check("«Kế tiếp» ends with the segment of run 107", ke.rstrip().endswith(f"; Lượt 107 ({AT}): review quản trị lần thứ 13 (tám lượt 99 đến 106 giữ khóa {RV['minutes_total']} phút), không đổi mã, không chạy test |"))
cp = row(R, "**Checkpoint cho lượt kế")
check("checkpoint: written at the run's time, priority of run 108, next review at 115, schedule checked at 108",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 108 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;")
      and "Lần review 8 kế (lần thứ 14) ở đầu lượt 115, lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in cp and "`active` ở đầu lượt 106 và lượt 107 (sau chuỗi" in cp
      and "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 108, không tự tạo lịch mới." in cp and "(3) sau tài liệu: mã của lối rút lại" in cp)
# --- the sheet of AD-60: fields 14 and 15 grow, the others are untouched ------------------------------------------------------------------
def sheet(text, code):
    lines = text.split("\n")
    s = next(i for i, line in enumerate(lines) if line.startswith(f"### {code} · "))
    e = next(i for i in range(s + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
    return {re.match(r"^\| (\d+)\. ", lines[i]).group(1): lines[i] for i in range(s, e) if re.match(r"^\| \d+\. ", lines[i])}


SN, SO_SN = sheet(led, "AD-60"), sheet(led_old, "AD-60")
check("AD-60 sheet: only fields 14 and 15 changed; 10 and 11 keep their length; 15 ends with the handoff of run 107",
      sorted(k for k in SN if SN[k] != SO_SN[k]) == ["14", "15"] and set(SN) == set(SO_SN) and len(SN["10"]) == 6128 == len(SO_SN["10"]) and len(SN["11"]) == 4413
      and SN["15"].rstrip().endswith("Giới hạn mang theo không đổi: trang chưa rút lại được kết quả đã khai; chưa có API liệt kê nhân viên của tenant cho editor. |")
      and "Bàn giao từ lượt 107: lượt này chỉ viết review 8 lần thứ 13 (không đổi mã, không chạy test); lượt 108 lấy khóa bằng mã `AD-60` và viết tài liệu module" in SN["15"]
      and SN["14"].count("Thêm lượt 107: `$W/evidence/AD-60/review13-facts.json`") == 1)
check("the sheet of AD-35 is untouched", sheet(led, "AD-35") == sheet(led_old, "AD-35"))
# --- logs and evidence ---------------------------------------------------------------------------------------------------------------------
rel = (W / "logs" / "AD-60n-release.log").read_text(encoding="utf-8")
check("release log: own token matched, released by run-end, no lock after", "token của lượt này khớp token trong tệp khóa: yes" in rel and "run-status sau đó: run lock: none" in rel and "không gọi run-revoke" in rel)
lab = dict(line.split("=", 1) for line in (E / "labels-107.txt").read_text(encoding="utf-8").strip().split("\n"))
check("labels agree with the release log and the ledger", lab["RELEASE"] in rel and f"Lượt định kỳ 2026-12-15, {lab['STARTED']} đến {lab['AT']}:" in row(R, "| Lượt trước |") and lab["AT"] == AT and lab["STARTED"] == "06:02")
check("close receipt of run 107 equals the release log", (E / "close-receipt-107.txt").read_text(encoding="utf-8").strip() == rel[rel.index(next(line for line in rel.split("\n") if line.startswith("=== ") and not line.startswith("=== Lượt "))):].strip())
guard = (E / "guard-107.log").read_text(encoding="utf-8")
check("guard log: six protected sections identical, token scan clean, counters of the run", "protected ledger sections identical to HEAD: 6" in guard and "token and secret scan of the diff: clean" in guard and "counters [107, 105, 2, 27, 0, 8] | items 62 | DONE 24" in guard)
check("token scan of the folder is clean: only the run-begin record holds the token", (E / "token-scan-107.txt").read_text(encoding="utf-8").rstrip().endswith("SCAN clean") and "files holding the token 1 ['logs/AD-60n-run-begin.out']" in (E / "token-scan-107.txt").read_text(encoding="utf-8"))
meta = json.loads((E / "agent-107-metadata.json").read_text(encoding="utf-8"))
check("the reader's report and usage are on disk (507 lines; the reader answered while the lock was under half an hour old)",
      (E / "agent-107-read.txt").read_text(encoding="utf-8").startswith("LINES READ: 507") and "totalTokens" in meta and "prompt" not in meta and F["lines"] == 507
      and 0 < F["agent_age"] <= 30 and 0 < meta["totalDurationMs"] <= (F["agent_age"] + 1) * 60000)
check("model calls of the run: 0 before and after", F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and "model calls after: 0" in (W / "logs" / "AD-60n-model-after.txt").read_text(encoding="utf-8"))
failed = [name for name, ok in results if not ok]
print(f"RESULT: spotcheck-107: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
