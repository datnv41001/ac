"""Run 99, read-only: spot check the committed records against closing-facts-99.json, labels-99.txt, Git (HEAD~1), backup and logs.
Expectations are read from the facts file and from the files of the previous commit; typed phrases are copied from r99.py.
Usage: r99_spotcheck.py <repo> <W>"""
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


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def row(text, prefix):
    found = [line for line in text.split("\n") if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def section(text, n):
    a = next(m.start() for m in re.finditer(rf"(?m)^## {n}\. ", text))
    b = next(m.start() for m in re.finditer(rf"(?m)^## {n + 1}\. ", text))
    return text[a:b]


EVIDENCE = W / "evidence" / "AD-60"
F = json.loads((EVIDENCE / "closing-facts-99.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-99.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dd/mm/yyyy
CA, CB = F["counters_after"], F["counters_before"]
N = F["review"]
W8, W32 = F["windows"]["w8"], F["windows"]["w32"]
FL = F["floors"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
OLD_LESSONS = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n")
L, OL, A, OA = LEDGER.split("\n"), OLD_LEDGER.split("\n"), ARCHIVE.split("\n"), OLD_ARCHIVE.split("\n")
HELD = int(re.search(r"age=([0-9]+) minutes", log("AD-60h-release.log")).group(1))  # the minutes the release tool measured
PREV_RELEASE = F["prev_release"]
check("facts file: run 99, item AD-60, above the records commit of run 98, the two reviews, 0 model calls, 413 lines read, agent back at 5 minutes, 8 stale rows, 12 review lines",
      (F["run"], F["item"], F["prev"], F["kind"], F["lines_read"], F["agent_age"], F["stale_rows"], F["review_lines"]) == (99, "AD-60", "774c4d2", "review8+ra32 (no code)", 413, 5, 8, 12)
      and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and (W8["total"], W8["over"], W32["total"], W32["over"]) == (435, [93, 94, 97], 1212, [71, 90, 93, 94, 97])
      and (F["model_runs"], F["next_review_run"], F["next_r32"], F["lessons"]) == (40, 107, 131, [101, 139, 146]), (F["kind"], W32["over"], F["lessons"]))
check("counters: total and progressed +1, both review counters reset to 0, the others kept",
      CA == [99, 97, 2, 27, 0, 0] and CB == [98, 96, 2, 27, 7, 31], (CA, CB))
for label, value, note in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                               "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA,
                              ("Không", "Không", "Không", "Không", f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt {AT} ngày {VDAY}", "Chỉ sau một lần rà 32; review 8 không đổi số này")):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| " + re.escape(note) + r" \|$", LEDGER, re.M)))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
arrivals = [line for line in tally_lines if re.match(r"2026-12-14T(21:[3-5][0-9]|22:0[0-6]):[0-9][0-9] BUSY ", line)]
check("folded tally equals the unfolded line count (27) and no scheduled activation arrived while this run held the lock",
      (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == str(len(tally_lines)) == "27" and not arrivals, arrivals)
check("HEAD is the records commit on main directly above the records commit of run 98; tree clean",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-2", "--format=%h").split() == [git("rev-parse", "--short", "HEAD").strip(), "774c4d2"])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only (no code, no test)",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: review 12 and rà 32 #3 at the head of the run, no model call, no code, the floor tree, the agent back at 5 minutes",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ {N['review_no']} và lần rà 32 lần thứ ba viết ở đầu lượt")
      and f"thời gian trung bình của một lượt gấp ba cửa sổ trước ({W8['mean']} phút so với {F['windows'].get('prev_mean', 20)})" in prev_row
      and "Không đổi mã, không chạy lại bộ mặc định (cây mã bằng cây của sàn `26253da`)" in prev_row and f"tác tử trả lời khi khóa mới {F['agent_age']} phút" in prev_row
      and "lượt thứ mười một liên tiếp |" in prev_row)
lich = row(LEDGER, "| Lịch |")
check("«Lịch»: active at runs 98 and 99, eleventh consecutive, 99/97 in words, review 12 at run 99 and #13 at 107, rà 32 #3 at run 99 and next at 131",
      f"ở đầu lượt 98 và lượt 99 (lượt 99 mở lúc {STARTED}, {F['gap']} phút sau khi lượt 98 nhả khóa lúc {PREV_RELEASE}), lượt thứ mười một liên tiếp báo hoạt động trở lại" in lich
      and "Chín mươi chín lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi bảy lượt có tiến triển và hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt 18:51 ngày 14/12/2026); hai mươi bảy lượt không có khóa;" in lich
      and f"review 8 gần nhất ở đầu lượt {AT} ngày {VDAY} (lần thứ 12), lần thứ 13 mở ở đầu lượt 107 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)" in lich
      and f"lần rà 32 gần nhất ở đầu lượt {AT} ngày {VDAY} (lần thứ ba), lần kế ở đầu lượt 131 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt) |" in lich
      and f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich)
i = next(n for n, line in enumerate(L) if line.startswith("**Rà 32 (lần thứ ba;"))
REBUILT = L[:i - 1] + L[i + 1:]  # the blank line and the block removed
changed = [n for n, old in enumerate(OL) if REBUILT[n] != old]
CHANGED = ["| Milestone |", "| Hạng mục đang làm |", "| Việc kế |", "| Lượt trước |", "| Lịch |", "| Sàn test |", "| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |",
           "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |", "**Checkpoint cho lượt kế", "| AD-05 |", "- AD-05:", "**M3 chốt lúc 01:00 ngày 13/12/2026",
           "| AGY-03 ở sandbox", "| SAA-05 ở sandbox", "| Kế tiếp |"]
check("ledger: two lines inserted (a blank line and the third ra-32 block after the second one), exactly 17 lines changed, each under a prefix the closing script names",
      len(L) == len(OL) + 2 and L[i - 1] == "" and L[i + 1] == "" and L[i + 2].startswith("- AD-04:") and len(REBUILT) == len(OL)
      and len(changed) == 17 and sorted(next((p for p in CHANGED if REBUILT[n].startswith(p)), "??") for n in changed) == sorted(CHANGED), (len(L) - len(OL), len(changed)))
BLOCK = L[i]
T32 = F["items"]["t32"]
check("section 9: the third ra-32 block carries the roadmap order, the gaps, the window numbers measured from Git and the pace remark",
      BLOCK.startswith(f"**Rà 32 (lần thứ ba; ghi ở lượt {AT} ngày {VDAY}; chi tiết ở review 8 lần thứ 12 của lưu trữ phần A).** Lộ trình giữ thứ tự đã có: hoàn tất `AD-60`")
      and f"số hạng mục từ {sum(T32.values())} lên {F['items']['total']}, đã đóng từ {T32['DONE']} lên {F['items']['done']}" in BLOCK
      and f"bộ mặc định từ {FL['rec32'][1]} phép thử thu thập ({FL['rec32'][2]} đạt, {FL['rec32'][3]} bỏ qua) ở commit ghi sổ của lượt 65 lên {FL['now'][1]} ({FL['now'][2]} đạt, {FL['now'][3]} bỏ qua)" in BLOCK
      and "bộ PostgreSQL đầy đủ chưa chạy lại từ lượt 73 (14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5`)" in BLOCK and "dừng ở trạng thái nhất quán khi khóa tới 60 phút" in BLOCK
      and (sum(T32.values()), T32["DONE"], F["items"]["total"], F["items"]["done"]) == (58, 16, 62, 23), (sum(T32.values()), T32["DONE"]))
check("sections 1, 3, 4, 5, 6, 8 and 10 byte-identical to HEAD~1 (sheets and protected sections untouched)",
      all(section(LEDGER, n) == section(OLD_LEDGER, n) for n in (1, 3, 4, 5, 6, 8, 10)))
ms, oms = row(LEDGER, "| Milestone |"), row(OLD_LEDGER, "| Milestone |")
check("Milestone: only the close time of AD-36 (00:11 to 00:10 with its reason) and the list of reviews changed",
      ms == oms.replace("lượt 00:11 ngày 12/12/2026 (gói XD-02 có số đo nền và giá)", "lượt 00:10 ngày 12/12/2026 (gói XD-02 có số đo nền và giá; giờ sửa lại ở lượt 99 theo bảng lượt của lưu trữ phần A và dòng M2 của mục 9)", 1)
      .replace("Review quản trị sau tám lượt có tiến triển: lần thứ 11 viết ở lượt 09:50 ngày 14/12/2026, lần thứ 10 ở lượt 02:40 ngày 14/12/2026, lần thứ 9 ở lượt 21:42 ngày 13/12/2026, lần thứ 8 ở lượt 09:19 ngày 13/12/2026 (lưu trữ phần A).",
               f"Review quản trị sau tám lượt có tiến triển: lần thứ 12 viết ở lượt {AT} ngày {VDAY}, lần thứ 11 ở lượt 09:50 ngày 14/12/2026, lần thứ 10 ở lượt 02:40 ngày 14/12/2026 và lần thứ 9 ở lượt 21:42 ngày 13/12/2026 (lưu trữ phần A).", 1)
      and "00:11" not in ms)
san, osan = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
check("«Sàn test»: only the six old sheet references moved to archive part E (two of AD-57, four of AD-58); the five AD-60 references stay",
      san == osan.replace("Lý do ghi ở trường 11 của phiếu AD-57 ở mục 8.", "Lý do ghi ở trường 11 của phiếu AD-57, nay ở lưu trữ phần E.")
      .replace("Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8.", "Lý do ghi ở trường 11 của phiếu AD-58, nay ở lưu trữ phần E.")
      and san.count("phiếu AD-57, nay ở lưu trữ phần E") == 2 and san.count("phiếu AD-58, nay ở lưu trữ phần E") == osan.count("phiếu AD-58, nay ở lưu trữ phần E") + 4 == 5 and san.count("phiếu AD-60 ở mục 8") == 5 and san.count("ở mục 8") == 5)
for prefix, old, new, extra in (
        ("| AGY-03 ở sandbox", "phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng", "phần ngoài tín hiệu nghiệm thu của module là hạng mục AD-58 (đã đóng)",
         "AD-58 đóng ở mức L3 trong lab ở lượt 04:25 ngày 14/12/2026 (hợp đồng và phụ lục có từ `424b4f4`); hóa đơn, thuế, chữ ký số vẫn chờ chủ dự án (sửa ở lượt 99) |"),
        ("| SAA-05 ở sandbox", "phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng", "phần ngoài tín hiệu nghiệm thu của module là hạng mục AD-59 (còn mở)",
         "AD-59 mở ở mục 7 cho phần ngoài tín hiệu nghiệm thu của module, còn mở (sửa ở lượt 99) |")):
    r, o = row(LEDGER, prefix), row(OLD_LEDGER, prefix)
    body = o.rstrip()[:-1].rstrip()
    expected = body.replace(old, new, 1) + ("." if not body.endswith((".", ":", ";", "?", "!")) else "") + " " + extra
    check(f"section 11, row {prefix[2:8]}: the risk cell names the item, the status cell got one sentence, everything else identical", r == expected and o.count(old) == 1, (r[-160:], expected[-160:]))
m3, om3 = row(LEDGER, "**M3 chốt lúc 01:00 ngày 13/12/2026"), row(OLD_LEDGER, "**M3 chốt lúc 01:00 ngày 13/12/2026")
check("M3 block: only «Việc còn lại» became «Việc còn lại lúc chốt» with the closing time of AD-55",
      m3 == om3.replace("Việc còn lại: AD-55 (chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3), AD-14 đến AD-18",
                        "Việc còn lại lúc chốt: AD-55 (chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3; đóng ở lượt 01:59 ngày 13/12/2026), AD-14 đến AD-18", 1))
a05, oa05 = row(LEDGER, "| AD-05 |"), row(OLD_LEDGER, "| AD-05 |")
check("AD-05 row: only the bracket about the two lines closed by reason grew",
      a05 == oa05.replace("hai dòng còn phần đóng bằng lý do (AD-56, AD-52), chi tiết", "hai dòng còn phần đóng bằng lý do (AD-56, AD-52; dòng 5 có phép thử từ lượt 00:36 ngày 14/12/2026 khi AD-56 đóng, còn AD-52), chi tiết", 1))
b05, ob05 = row(LEDGER, "- AD-05:"), row(OLD_LEDGER, "- AD-05:")
check("AD-05 bullet: only the bracket about the two lines closed by reason grew",
      b05 == ob05.replace("hai dòng còn phần đóng bằng lý do (dòng 5: AD-56; trường hợp tenant tạm ngưng của dòng 6: AD-52)",
                          "hai dòng còn phần đóng bằng lý do (dòng 5: AD-56, có phép thử từ lượt 00:36 ngày 14/12/2026 khi hạng mục đóng; trường hợp tenant tạm ngưng của dòng 6: AD-52)", 1))
kn, okn = row(LEDGER, "| Kế tiếp |"), row(OLD_LEDGER, "| Kế tiếp |")
tail = re.search(r"Lượt 97 \(18:37\): mã phần năm của AD-60 \([^();]*`26253da`\)", okn).group(0)
check("«Kế tiếp»: exactly two swaps (the third ra-32 in the review log; the run-99 entry at the end), everything else identical",
      kn == okn.replace("Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026 và lần thứ hai ở lượt 08:27 ngày 13/12/2026: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án.",
                        f"Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026, lần thứ hai ở lượt 08:27 ngày 13/12/2026 và lần thứ ba ở lượt {AT} ngày {VDAY}: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án.", 1)
      .replace(tail, tail + f"; Lượt 99 ({AT}): review quản trị lần thứ 12 và lần rà 32 lần thứ ba, tám dòng lỗi thời của sổ sửa lại", 1))
vk, ovk = row(LEDGER, "| Việc kế |"), row(OLD_LEDGER, "| Việc kế |")
OLDVK1 = "Review quản trị lần thứ 11 viết ở đầu lượt 90 (sau tám lượt có tiến triển, không lượt nào thất bại hay không có khóa ở giữa), lần thứ 12 mở ở đầu lượt 98 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt), lần rà 32 kế tiếp ở đầu lượt 99 (lượt 71 và lượt 98 thất bại dời thêm hai lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt 98)."
OLDVK2 = re.search(r"Việc kế: hai lần review ở đầu lượt 99 \(review 8 lần thứ 12 và lần rà 32 lần thứ ba\), rồi trang `#/influence` của cả năm phần, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab \([^)]*\), rồi AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", ovk).group(0)
MODEL_OLD, MODEL_NEW = ("`$W/tmp/r66.py` cho lượt review 8, `$W/tmp/r65.py` cho lần rà 32)",
                        "`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 (review viết theo số liệu gom bằng script ở lượt trước, khối rà 32 ở mục 9, hai bộ đếm đặt lại, các dòng lỗi thời sửa lại bằng phép thay có đối chiếu sau khi in nguyên văn), `$W/tmp/r66.py` cho lượt review 8, `$W/tmp/r65.py` cho lần rà 32)")
NEWVK2 = (f"Việc kế: lượt 100 lấy khóa bằng mã `AD-60` và làm trang `#/influence` của cả năm phần (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`), "
          f"rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59 theo review 8 lần thứ 12; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
exp = (ovk.replace(OLDVK1, f"Review quản trị lần thứ 12 viết ở đầu lượt 99 (sau tám lượt có tiến triển kể từ review lần thứ 11, một lượt thất bại là lượt 98 ở giữa), lần thứ 13 mở ở đầu lượt 107 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); lần rà 32 lần thứ ba ở đầu lượt 99, lần kế ở đầu lượt 131 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt 99).", 1)
       .replace("review 8 lần thứ 9 xếp sau AD-56: AD-58, rồi AD-57, rồi AD-60, rồi AD-59.", "review 8 lần thứ 9 xếp sau AD-56: AD-58, rồi AD-57, rồi AD-60, rồi AD-59; review 8 lần thứ 12 giữ thứ tự đó cho phần còn lại (AD-60 rồi AD-59).", 1)
       .replace("lần rà 32 lần thứ hai ở đầu lượt 65: lộ trình giữ thứ tự.", "lần rà 32 lần thứ hai ở đầu lượt 65: lộ trình giữ thứ tự; lần thứ ba ở đầu lượt 99: lộ trình giữ thứ tự.", 1)
       .replace(MODEL_OLD, MODEL_NEW, 1).replace(OLDVK2, NEWVK2, 1))
check("«Việc kế»: exactly five swaps (the review clause, the order of review 9 completed, the third ra-32, the model of this run, the next work at run 100), everything else identical",
      vk == exp and ovk.count(OLDVK1) == ovk.count(OLDVK2) == 1 and "lần thứ 12 mở ở đầu lượt 98" not in LEDGER, (vk[:0], exp[:0]))
danglam, odanglam = row(LEDGER, "| Hạng mục đang làm |"), row(OLD_LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: exactly one swap (the next work at run 100), everything else identical",
      danglam == odanglam.replace("Việc kế: lượt 99 lấy khóa bằng mã `AD-60`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (dòng «Lịch»; lượt 98 có khóa mà không viết được review), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.",
                                  "Việc kế: lượt 100 lấy khóa bằng mã `AD-60` và làm trang `#/influence` của cả năm phần theo bảng màn hình ↔ route ↔ vai (review 8 lần thứ 12), rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.", 1))
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: written at the write, run 100 takes the lock for the page, the lesson of run 98 kept, the screen-route-role table before drawing, next review at 107 and next ra-32 at 131, check at 100",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt 100 lấy khóa bằng mã `AD-60`")
      and "(0) Bài học lượt 98 giữ hiệu lực: đọc `date` ngay sau khi lấy khóa, sau mỗi bước và ngay khi một tác tử chạy nền trả lời; khóa quá sáu mươi phút thì chốt ngay bằng `$W/tmp/r98.py`. " in cp
      and "lập bảng màn hình ↔ route ↔ vai theo mã server cho 29 route của `app/influence_execution.py`" in cp
      and "Lần review 8 kế (lần thứ 13) ở đầu lượt 107, lần rà 32 kế (lần thứ tư) ở đầu lượt 131 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)." in cp
      and "Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 98 và lượt 99 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 100, không tự tạo lịch mới." in cp
      and "bộ đầy đủ chạy lần cuối ở lượt 73" in cp and "AD-52 ghi `OPEN` trong khi cả hạng mục chờ chủ dự án quyết" in cp and "MỞ BẰNG HAI LẦN REVIEW" not in cp)
# --- the archive: 16 new lines (12 review lines, a blank, 2 decisions, 1 journal row) ------------------------------------------------
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ot = next(n for n, line in enumerate(OA) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
r = next(n for n, line in enumerate(A) if line.startswith("**Review quản trị"))
d = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
od = next(n for n, line in enumerate(OA) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
jr, REVIEW = A[t + 2], A[r:r + 12]
rebuilt = A[:r] + A[r + 13:t + 2] + A[t + 3:d + 2] + A[d + 4:]
check("archive: 16 new lines at three places (the review above review 11, two decisions, one journal row); the file without them equals HEAD~1",
      len(A) == len(OA) + 16 and r < t < d and A[r + 12] == "" and A[r + 13].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 11)") and rebuilt == OA)
check("journal row: this run with its time range, 6 cells, both reviews, no code, no test, the eleventh active run, next run 100",
      jr.startswith(f"| 2026-12-14, {STARTED} đến {AT} | AD-60 | Review quản trị lần thứ 12 và lần rà 32 lần thứ ba viết ở đầu lượt") and jr.count(" | ") == 5
      and f"bảy lượt trước lượt này giữ khóa {W8['total']} phút, 31 lượt có tiến triển trước lượt này của cửa sổ 32 giữ khóa {W32['total']} phút" in jr
      and "Không đổi mã, không chạy test." in jr and f"(413 dòng bọc, không kể dòng trống), tác tử trả lời khi khóa mới 5 phút" in jr and "lượt thứ mười một liên tiếp" in jr
      and "Lượt 100: trang `#/influence` của cả năm phần theo bảng màn hình ↔ route ↔ vai" in jr and OA[ot + 2].startswith("| 2026-12-14, 18:51 đến 21:27 | AD-60 |"))
check("review 12: 12 lines, the header, the scope with 413 lines and the agent back at 5 minutes, ten numbered points, the corrected sentence about run 97",
      REVIEW[0] == f"**Review quản trị sau tám lượt có tiến triển (lần thứ 12) · viết lúc {AT} ngày {VDAY} ở đầu lượt 99 · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**"
      and REVIEW[1].startswith("Phạm vi: tám lượt định kỳ có tiến triển, từ lượt 91 (mở lúc 10:03 ngày 14/12/2026) đến lượt này (99, mở lúc 21:37 ngày 14/12/2026)")
      and "(413 dòng bọc, không kể dòng trống)" in REVIEW[1] and "tác tử trả lời khi khóa mới 5 phút" in REVIEW[1]
      and [line.split(" ")[0] for line in REVIEW[2:]] == [f"{n}." for n in range(1, 11)]
      and f"Bảy lượt trước lượt này giữ khóa {W8['total']} phút (7,2 giờ): trung bình {W8['mean']}" in REVIEW[3] and "156 phút cho tám lượt (review lần thứ 11), trung bình 20" in REVIEW[3]
      and "lượt 97 thiếu một route đọc một kết quả cho tới khi phép thử hành trình bắt" in REVIEW[4] and "lượt 97 ghi một lỗi sản phẩm khi đo đột biến" not in REVIEW[4]
      and f"từ {FL['rec8'][1]} phép thử thu thập ({FL['rec8'][2]} đạt, {FL['rec8'][3]} bỏ qua) ở commit ghi sổ của lượt 90 lên {FL['now'][1]}" in REVIEW[2]
      and f"thêm {FL['grow8'][0]} đạt và {FL['grow8'][1]} bỏ qua" in REVIEW[2] and "26 đột biến" not in "\n".join(REVIEW)
      and f"lần thứ 13 mở ở đầu lượt 107, lần rà 32 lần thứ tư ở đầu lượt 131" in REVIEW[11])
check("two decision rows: the page by a screen-route-role table with the reruns at the closing; the roadmap order kept after ra-32 #3",
      A[d + 3].startswith("| 14/12/2026 | Trang `#/influence` của `AD-60` dựng theo một bảng màn hình ↔ route ↔ vai lập trước cho 29 route của năm phần")
      and A[d + 2].startswith("| 14/12/2026 | Lộ trình giữ thứ tự sau lần rà 32 lần thứ ba: hoàn tất `AD-60` (trang, tài liệu, đóng ở mức L3 trong lab), rồi `AD-59`, rồi `AD-61`")
      and A[d + 4] == OA[od + 2] and A[d + 2].count(" | ") == 5 and A[d + 3].count(" | ") == 5 and "đóng 7 hạng mục ở mức L3 trong lab" in A[d + 2])
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
onumbered = [line for line in OLD_LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons: 147 numbered, the new one is number 147 about writing a due review in the same run and printing a stale row before swapping it, every other line identical",
      len(numbered) == 147 and len(onumbered) == 146 and numbered[:-1] == onumbered
      and numbered[-1].startswith("147. Một lần review đến hạn nên viết trong cùng lượt bằng số liệu đã gom bằng script từ lượt trước") and numbered[-1].endswith("Lượt 99.")
      and [line for line in LESSONS.split("\n") if line != numbered[-1]] == OLD_LESSONS.split("\n"))
scan = (EVIDENCE / "token-scan-99.txt").read_text(encoding="utf-8")
check("token scan clean (the token lives only in the run-begin record)", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60h-run-begin.out']" in scan)
release = log("AD-60h-release.log")
check(f"release log clean, own token matched, no lock left, released {RELEASE} after {HELD} minutes",
      f"nhả khóa lúc {RELEASE} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát 0; công cụ trả: run lock released" in release
      and "run lock: none" in release and f"age={HELD} minutes" in release and "token của lượt này khớp token trong tệp khóa: yes" in release
      and "run-revoke" not in release.replace("(không gọi run-revoke)", "") and not (W / "lab" / "RUN.lock").exists() and 0 <= HELD <= 60, HELD)
receipt = (EVIDENCE / "close-receipt-99.txt").read_text(encoding="utf-8")
check("close receipt of run 99 equals the release log and carries the run 99 heading",
      receipt.strip() == release.strip() and receipt.lstrip().startswith("=== AD-60 lượt 99: review 8 lần thứ 12 và lần rà 32 lần thứ ba viết ở đầu lượt"))
guard = (EVIDENCE / "guard-99.log").read_text(encoding="utf-8")
check("guard clean: counters, 62 items, DONE 23, 6 protected sections identical, sections 0, 7, 9, 11 and 12 changed, archive +16, diff scan clean",
      f"counters {CA} | items 62 | DONE 23" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 9. Milestone hiện tại và tiêu c', '## 11. Rủi ro và blocker', '## 12. Bảng điều khiển và chi phí']" in guard
      and "archive numstat: 0 removed, 16 added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-60h-shape.log")
check("shape check: 3 files, 0 unterminated rows, the placeholders unchanged (2 and 6), the new archive row has 6 cells",
      len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape
      and "'placeholders': 2} now {'rows': 225, 'unterminated': 0, 'cr': 422, 'placeholders': 2}" in shape)
check("model counts before and after: 0 (the before file carries the note about the overwritten first measurement); fingerprint check APPROVED",
      "model calls after: 0" in log("AD-60h-model-before.txt") and "overwritten at 21:51:40" in log("AD-60h-model-before.txt")
      and "model calls after: 0" in log("AD-60h-model-after.txt") and "RESULT: APPROVED" in log("AD-60h-fp-check-pre.log"))
facts = (W / "tmp" / "r98-review-facts.txt").read_text(encoding="utf-8")
check("the facts file collected in run 98 exists (127 lines), is byte-identical to its evidence copy, and holds the two time totals and the zero model calls",
      len(facts.splitlines()) == 127 and (W / "tmp" / "r98-review-facts.txt").read_bytes() == (EVIDENCE / "review-facts-98.txt").read_bytes()
      and "minutes with the lock: total 435 (7.2 h) | mean 62 | min 25 | max 131 | over 60: [97, 94, 93]" in facts
      and "minutes with the lock: total 1212 (20.2 h) | mean 38 | min 6 | max 131 | over 60: [97, 94, 93, 90, 71]" in facts and "files with a non-zero count: []" in facts)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
