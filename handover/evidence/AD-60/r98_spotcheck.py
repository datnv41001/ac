"""Run 98, read-only: spot check the committed records of the stalled run against closing-facts-98.json, labels-98.txt,
Git (HEAD~1), backup and logs. Typed phrases are copied from the strings of r98.py.
Usage: r98_spotcheck.py <repo> <W>"""
import json
import os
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


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def row(text, prefix):
    found = [line for line in text.split("\n") if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def swapped(old_line, old_segment, new_segment):
    assert old_line.count(old_segment) == 1, (old_segment[:60], old_line.count(old_segment))
    return old_line.replace(old_segment, new_segment, 1)


def section(text, n):
    a = next(m.start() for m in re.finditer(rf"(?m)^## {n}\. ", text))
    b = next(m.start() for m in re.finditer(rf"(?m)^## {n + 1}\. ", text))
    return text[a:b]


EVIDENCE = W / "evidence" / "AD-60"
F = json.loads((EVIDENCE / "closing-facts-98.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-98.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
OLD_LESSONS = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n")
L, OL, A, OA = LEDGER.split("\n"), OLD_LEDGER.split("\n"), ARCHIVE.split("\n"), OLD_ARCHIVE.split("\n")
HELD = int(re.search(r"age=([0-9]+) minutes", log("AD-60g-release.log")).group(1))  # the minutes the release tool measured
check("facts file: run 98, item AD-60, head d0488a6, kind failed, 0 model calls, 7 arrivals, the stall minutes (145) and the hold minutes (156) measured by the write and by the release, reviews moved to 99",
      (F["run"], F["item"], F["head"], F["kind"], F["arrivals"], F["stall_minutes"], F["held_minutes"], F["reviews_moved_to"]) == (98, "AD-60", "d0488a6", "failed: lock held, no verified result", 7, F["stall_minutes"], HELD, 99)
      and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and F["stall_clocks"] == ["18:55:39", "21:21:21"], (F["kind"], F["calls"], F["stall_clocks"]))
check("counters: total +1, failed +1, without lock +7, the two review counters kept",
      CA == [98, 96, 2, 27, 7, 31] and CB == [97, 96, 1, 20, 7, 31], (CA, CB))
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
check("folded tally equals the unfolded line count (27), the seven busy arrivals of this run appended",
      (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == str(len(tally_lines)) == "27"
      and all(line.endswith(" BUSY AD-60") for line in tally_lines[-7:]))
check("HEAD is the records commit on main directly above the previous records commit; tree clean",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-2", "--format=%h").split() == [git("rev-parse", "--short", "HEAD").strip(), "d0488a6"])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only (no code)",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names the stalled run 98: 18:51 to 21:27, no model call, no code, the stall, what was kept for run 99, the seven arrivals",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Lượt có khóa mà không ra kết quả kiểm chứng, không đổi mã, không viết được hai lần review")
      and f"phiên làm việc đứng khoảng {F['stall_minutes']} phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền (490 dòng bọc); khi tiếp tục thì khóa đã {HELD} phút, quá hạn hai giờ, nên chốt ngay" in prev_row
      and "kết quả `$W/tmp/r98-review-facts.txt`" in prev_row and "Gộp 7 lượt kích hoạt tới trong lúc giữ khóa (tổng 27)." in prev_row
      and "`enabled` 1, `active` ở đầu lượt |" in prev_row)
lich = row(LEDGER, "| Lịch |")
check("«Lịch»: active at runs 97 and 98, tenth consecutive, 98/96 in words, two failed runs, 27 without lock, #12 and rà 32 both at run 99",
      "ở đầu lượt 97 và lượt 98 (lượt 98 mở lúc 18:51, 12 phút sau khi lượt 97 nhả khóa lúc 18:38:56), lượt thứ mười liên tiếp báo hoạt động trở lại" in lich
      and "Chín mươi tám lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi sáu lượt có tiến triển và hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt 18:51 ngày 14/12/2026); hai mươi bảy lượt không có khóa;" in lich
      and "lần thứ 12 mở ở đầu lượt 99 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in lich
      and "lần kế ở đầu lượt 99 (lượt 71 và lượt 98 thất bại dời thêm hai lượt; sửa ở lượt 98) |" in lich
      and "(lần kiểm gần nhất 14/12/2026 lúc 18:51)" in lich)
vk, ovk = row(LEDGER, "| Việc kế |"), row(OLD_LEDGER, "| Việc kế |")
check("«Việc kế»: exactly the two swaps (rà 32 at 99 with the reason; the next work at 99), the owner list and everything else identical",
      vk == swapped(swapped(ovk, "lần rà 32 kế tiếp ở đầu lượt 98 (lượt 71 thất bại dời thêm một lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt 97).",
                            "lần rà 32 kế tiếp ở đầu lượt 99 (lượt 71 và lượt 98 thất bại dời thêm hai lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt 98)."),
                    "Việc kế: hai lần review ở đầu lượt 98 (review 8 lần thứ 12 và lần rà 32 lần thứ ba)",
                    "Việc kế: hai lần review ở đầu lượt 99 (review 8 lần thứ 12 và lần rà 32 lần thứ ba)"))
danglam, odanglam = row(LEDGER, "| Hạng mục đang làm |"), row(OLD_LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: exactly one swap (the next run number and why), everything else identical",
      danglam == swapped(odanglam, "Việc kế: lượt 98 lấy khóa bằng mã `AD-60`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (dòng «Lịch»), rồi trang",
                         "Việc kế: lượt 99 lấy khóa bằng mã `AD-60`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (dòng «Lịch»; lượt 98 có khóa mà không viết được review), rồi trang"))
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: written at 21:27, run 99 takes the lock, step (0) the lesson of the stall with the facts file for the reviews, schedule 97 and 98, check at 99, both reviews at 99, r98.py named",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 14/12/2026).** Việc ưu tiên: lượt 99 lấy khóa bằng mã `AD-60`")
      and f"(0) Bài học lượt 98: có khóa lúc 18:51 nhưng phiên đứng khoảng {F['stall_minutes']} phút trong lúc chờ tác tử đọc sổ chạy nền trả lời" in cp
      and "số liệu của hai lần review đã gom ở `$W/tmp/r98-review-facts.txt` (`$W/tmp/r98_review_facts.py`), chỉ cần đọc lại rồi viết review. " in cp
      and f"ở đầu lượt 97 và lượt 98 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 99, không tự tạo lịch mới." in cp
      and "Lần review 8 kế (lần thứ 12) ở đầu lượt 99, lần rà 32 kế ở đầu lượt 99." in cp
      and "`$W/tmp/r82.py`, `r65.py` (lượt review), `r98.py` (lượt chốt ngắn khi khóa quá hạn), `r97.py` (mẫu lượt viết mã của một hạng mục đã mở)" in cp
      and "ở đầu lượt 98 lấy khóa bằng mã `AD-60`" not in cp)
P11 = "| Quy tắc hai giờ của khóa (ghi ở lượt 13:13 ngày 13/12/2026): "
r11, or11 = row(LEDGER, P11), row(OLD_LEDGER, P11)
SENT = f"Lặp lại ở lượt 98 (AD-60, khóa từ 18:51 ngày 14/12/2026, {HELD} phút khi chốt): phiên đứng trong lúc chờ tác tử chỉ đọc đọc sổ ở nền; từ lượt 99 đọc sổ trong phiên chính theo từng phần, hoặc đóng lượt ngay khi khóa quá sáu mươi phút."
check("section 11: the two-hour rule row got exactly one sentence, the rest identical",
      r11 == or11.rstrip()[:-1].rstrip() + ". " + SENT + " |" if or11.rstrip().endswith("|") else False)
CHANGED = ["| Hạng mục đang làm |", "| Việc kế |", "| Lượt trước |", "| Lịch |", "| Lượt đã lấy khóa, tính dồn |", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |",
           "| Lượt BUSY hoặc BLOCKED: không có khóa |", "**Checkpoint cho lượt kế", "| Quy tắc hai giờ của khóa (ghi ở lượt 13:13 ngày 13/12/2026): "]
changed = [n for n, old in enumerate(OL) if n >= len(L) or L[n] != old]
check("ledger: same number of lines, exactly 9 lines changed, each under a prefix the closing script names",
      len(L) == len(OL) and len(changed) == 9 and sorted(next((p for p in CHANGED if L[n].startswith(p)), "??") for n in changed) == sorted(CHANGED))
check("sections 1, 3, 4, 5, 6 and 10 byte-identical to HEAD~1; sections 7 and 8 (items and sheets) identical too",
      all(section(LEDGER, n) == section(OLD_LEDGER, n) for n in (1, 3, 4, 5, 6, 7, 8, 10)))
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ot = next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
jr = A[t + 2]
check("archive: exactly one journal row added on top of the run-97 row, 6 cells, ISO date with the time range, the cause and the cost",
      len(A) == len(OA) + 1 and A[t + 3] == OA[ot + 2] and OA[ot + 2].startswith("| 2026-12-14, 17:31 đến 18:37 | AD-60 |")
      and jr.startswith(f"| 2026-12-14, {STARTED} đến {AT} | AD-60 | Lượt có khóa mà không ra kết quả kiểm chứng: không đổi mã") and jr.count(" | ") == 5
      and f"phiên làm việc đứng khoảng {F['stall_minutes']} phút (đồng hồ 18:55:39 trước khi đứng, 21:21:21 khi tiếp tục)" in jr
      and "Chi phí đo được: 0 lần gọi mô hình." in jr and f"Lượt {F['reviews_moved_to']}: hai lần review ở đầu lượt (số liệu đã gom)" in jr
      and [line for line in A if line != jr] == OA)
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
onumbered = [line for line in OLD_LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons: 146 numbered, the new one is number 146 about not waiting on a background agent without a clock while holding the lock, every other line identical",
      len(numbered) == 146 and len(onumbered) == 145 and numbered[:-1] == onumbered
      and numbered[-1].startswith("146. Khi đang giữ khóa runtime, không chờ một tác tử chạy nền mà không có mốc giờ") and numbered[-1].endswith("Lượt 98.")
      and [line for line in LESSONS.split("\n") if line != numbered[-1]] == OLD_LESSONS.split("\n"))
scan = (EVIDENCE / "token-scan-98.txt").read_text(encoding="utf-8")
check("token scan clean (the token lives only in the run-begin record)", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60g-run-begin.out']" in scan)
release = log("AD-60g-release.log")
check(f"release log clean, own token matched, no lock left, released {RELEASE} after 156 minutes",
      f"nhả khóa lúc {RELEASE} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát 0; công cụ trả: run lock released" in release
      and "run lock: none" in release and "age=156 minutes" in release and "token của lượt này khớp token trong tệp khóa: yes" in release
      and "run-revoke" not in release.replace("(không gọi run-revoke)", "") and not (W / "lab" / "RUN.lock").exists())
receipt = (EVIDENCE / "close-receipt-98.txt").read_text(encoding="utf-8")
check("close receipt of run 98 equals the release log and carries the run 98 heading",
      receipt.strip() == release.strip() and receipt.lstrip().startswith("=== AD-60 lượt 98 có khóa mà không ra kết quả (phiên đứng quá hạn hai giờ, hai lần review dời sang lượt 99)"))
guard = (EVIDENCE / "guard-98.log").read_text(encoding="utf-8")
check("guard clean: counters, 62 items, DONE 23, 6 protected sections identical, sections 0 and 11 changed, archive +1, diff scan clean",
      f"counters {CA} | items 62 | DONE 23" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 11. Rủi ro và blocker']" in guard
      and "archive numstat: 0 removed, 1 added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-60g-shape.log")
check("shape check: 3 files, 0 unterminated rows, the new archive row has 6 cells",
      len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
facts = (W / "tmp" / "r98-review-facts.txt").read_text(encoding="utf-8")
check("the facts file for the two reviews exists (127 lines) and holds the two time totals quoted for run 99",
      len(facts.splitlines()) == 127 and "minutes with the lock: total 435 (7.2 h)" in facts and "minutes with the lock: total 1212 (20.2 h)" in facts
      and "files with a non-zero count: []" in facts)
check("model counts before and after: 0; fingerprint check APPROVED",
      "model calls after: 0" in log("AD-60g-model-before.txt") and "model calls after: 0" in log("AD-60g-model-after.txt") and "RESULT: APPROVED" in log("AD-60g-fp-check-pre.log"))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
