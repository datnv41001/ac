"""Run 100, read-only: spot check the committed records against closing-facts-100.json, labels-100.txt, Git (HEAD~1), backup and logs.
Expectations are read from the facts file and from the files of the previous commit; typed phrases are copied from r100.py.
Usage: r100_spotcheck.py <repo> <W>"""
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
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


def row(text, prefix):
    found = [line for line in text.split("\n") if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def one(rows, prefix):
    found = [r for r in rows if r.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


EVIDENCE = W / "evidence" / "AD-60"
F = json.loads((EVIDENCE / "closing-facts-100.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-100.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dd/mm/yyyy
CA, CB = F["counters_after"], F["counters_before"]
N, FL, T, J, D = F["review"], F["floor"], F["facts"], F["journey"], F["default"]
CODE, G, S = F["code"], F["grown"], F["steps"]
SECS = D["seconds"].replace(".", ",")
RUN = F["run"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
OLD_LESSONS = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n")
L, OL, A, OA = LEDGER.split("\n"), OLD_LEDGER.split("\n"), ARCHIVE.split("\n"), OLD_ARCHIVE.split("\n")
NS, OS = LESSONS.split("\n"), OLD_LESSONS.split("\n")
held = re.search(r"age=([0-9]+) minutes", log("AD-60i-release.log"))
HELD = int(held.group(1)) if held else -1
PREV_RELEASE, GAP = F["prev_release"], F["gap"]
check("facts file: run 100, item AD-60, page part one, above the records commit of run 99, 0 model calls, floor unchanged, default suite green",
      (RUN, F["item"], F["prev"], F["kind"], F["at"], F["lock"]) == (100, "AD-60", "dea3af6", "page part one (no Python change)", AT, "22:18:09")
      and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and FL == [1232, 758, 474, 43]
      and (D["exit"], D["passed"], D["skipped"], D["subtests"]) == (0, 758, 474, 43), (RUN, F["kind"], F["calls"], FL, D))
check("facts file: the journey (failed on the old page; eight runs on the new page, seven failed; the old journey passed), the route table, the screens",
      J["red"][0] == "1" and J["last"][1] == "1" and J["evidence"][1] == "1" and J["old"][1] == "1"
      and sorted(J["runs"], key=int) == [str(n) for n in range(1, 9)] and sum(1 for r in J["runs"].values() if r[0] == "1") == T["red_runs"] == 7 and T["journey_runs"] == 8
      and (T["routes"], T["staff"], T["client"], T["reads"], T["page_defects"], T["test_faults"], T["screen"]) == (29, 16, 2, 11, 2, 3, [1440, 820, 390])
      and (F["shots"], F["readings"], S) == (24, 24, {"add_to_list_ms": 156, "shortlist_to_list_ms": 62, "stale_decide_to_list_ms": 94, "decide_to_list_ms": 94, "contacted_to_list_ms": 125}),
      (J["red"], J["last"], J["evidence"], T))
check("sheet growth: fields 10 and 11 within the caps of review 12, fields 14 and 15 grew, the other eleven did not",
      0 < G["10"] <= T["cap10"] and 0 < G["11"] <= T["cap11"] and G["14"] > 0 and G["15"] > 0 and all(G[k] == 0 for k in map(str, (1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13))), G)
check("next run, review and ra 32 numbers",
      (N["run"], N["prev"], N["next_run"], N["review_no"], N["next_review_run"], N["next_r32"], N["lines"], N["failed_run"]) == (100, 99, 101, 12, 107, 131, 493, 98), N)
check("counters: total and progressed +1, both review counters 0 -> 1, the others kept", CA == [100, 98, 2, 27, 1, 1] and CB == [99, 97, 2, 27, 0, 0], (CA, CB))
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    new, old = row(LEDGER, f"| {label} |"), row(OLD_LEDGER, f"| {label} |")
    nb, ob = new.split("|")[2], old.split("|")[2]
    check(f"counter «{label}» = {value}; the rest of the row as before",
          new == old.replace("|" + ob + "|", "|" + nb + "|", 1) and nb.strip() == str(value), new[:80])
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
arrivals = [line for line in tally_lines if re.match(r"2026-12-14T22:(1[89]|[2-4][0-9]|5[0-3]):[0-9][0-9] BUSY ", line)]
check("folded tally equals the unfolded line count (27) and no scheduled activation was tallied while this run held the lock (22:18 to 22:53)",
      (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == str(len(tally_lines)) and len(tally_lines) == 27 and not arrivals, (len(tally_lines), arrivals[:3]))
check("HEAD is the records commit on main directly above the item commit; tree clean",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-2", "--format=%h").split() == [git("rev-parse", "--short", "HEAD").strip(), CODE])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only (no code, no test)",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
numstat = {r.split("\t")[2]: (int(r.split("\t")[0]), int(r.split("\t")[1])) for r in git("show", "--numstat", "--format=", "HEAD").split("\n") if r.strip()}
check("records commit numstat: ledger 18 added 18 removed, archive 5 added 0 removed, lessons 1 added 0 removed",
      numstat == {"docs/AMC-AUTO-DEV-LEDGER.md": (18, 18), "docs/AMC-AUTO-DEV-ARCHIVE.md": (5, 0), "docs/AMC-AUTO-DEV-LESSONS.md": (1, 0)}, numstat)
check("the commit below touches exactly the three item files of the facts",
      sorted(git("show", "--name-only", "--format=", "HEAD~1").split()) == sorted(F["files"]) == ["app/static/influence-desk.css", "app/static/influence-desk.js", "tests/browser_influence_execution.py"])


def sheet(rows):
    out, inside = [], False
    for r in rows:
        if r.startswith("## ") or r.startswith("### "):
            inside = r.startswith("### AD-60 ")
        if inside:
            out.append(r)
    return out


NEW_SHEET, OLD_SHEET = sheet(L), sheet(OL)
check("the sheet of AD-60 kept its line count", len(NEW_SHEET) == len(OLD_SHEET) and len(OLD_SHEET) > 20, (len(NEW_SHEET), len(OLD_SHEET)))
for field, key in (("10. Acceptance criteria", "10"), ("11. Test requirements", "11"), ("14. Required evidence", "14"), ("15. Stop, rollback, handoff", "15")):
    new, old = one(NEW_SHEET, f"| {field} |"), one(OLD_SHEET, f"| {field} |")
    head = old.rstrip()[:-1].rstrip()
    added = new[len(head):-2] if new.startswith(head) and new.endswith(" |") else None
    check(f"sheet field {key}: one sentence appended, grew by the measured number, within the cap",
          added is not None and added.startswith(" ") and added.strip() != "" and added == " " + added.strip() and len(new) - len(old) == G[key]
          and (key not in ("10", "11") or G[key] <= T["cap" + key]), added[:70] if added else new[:100])
check("the sheet intro keeps the review-12 order", "thứ tự của review 8 lần thứ 12 (AD-60, rồi AD-59)" in one(NEW_SHEET, "Ưu tiên bậc 3"))
new, old = row(LEDGER, "| Kế tiếp |"), row(OLD_LEDGER, "| Kế tiếp |")
core = old.rstrip()[:-1].rstrip()
added = new[len(core):-2] if new.startswith(core) and new.endswith(" |") else None
check("«Kế tiếp»: exactly one entry appended at the end",
      added == f"; Lượt {RUN} ({AT}): giao diện phần một của AD-60 (ứng viên của brief đã bàn giao, hành trình Chromium {J['last'][1]} đạt, bảng màn hình ↔ route ↔ vai cho {T['routes']} route, `{CODE}`)", added)
new, old = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
old_head = "Mặc định (SQLite): chạy lại ở lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` ("
m = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt " + re.escape(AT) + rf" ngày {re.escape(VDAY)} trên cây sạch `{CODE}` \(.*?Trước đó, lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` \(", new)
check("«Sàn test»: the new head carries the measured floor and seconds, the earlier head kept as «Trước đó», the rest identical",
      bool(m) and new.replace(m.group(0), old_head, 1) == old
      and f"{FL[0]} phép thử thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, 0 xfail, {FL[3]} subtest đạt ({SECS} s)" in m.group(0)
      and "So với sàn trước đó (758 đạt, 474 bỏ qua): không đổi số. Trước đó," in m.group(0), m.group(0)[:200] if m else new[:120])
new, old = row(LEDGER, "| AD-60 |"), row(OLD_LEDGER, "| AD-60 |")
old_tail = "còn giao diện phần một đến năm, tài liệu và đóng L3 | IN_PROGRESS |"
at = new.find("giao diện phần một ở `152d649`")
check("the row of AD-60 in section 7: only its tail changed, still IN_PROGRESS",
      at > 0 and old.count(old_tail) == 1 and old.replace(old_tail, new[at:], 1) == new
      and new[at:] == f"giao diện phần một ở `{CODE}` (lượt {AT} ngày {VDAY}: panel thực thi, khối ứng viên, hành trình Chromium {J['evidence'][1]} đạt); còn giao diện phần hai đến năm, tài liệu và đóng L3 | IN_PROGRESS |",
      new[at:] if at > 0 else new[-160:])
new, old = row(LEDGER, "| Kiểm thử |"), row(OLD_LEDGER, "| Kiểm thử |")
old_stem = "lượt 18:37 ngày 14/12/2026, cây `26253da`"
check("«Kiểm thử»: only the time and the tree of the latest default run changed",
      old.count(old_stem) == 1 and old.replace(old_stem, f"lượt {AT} ngày {VDAY}, cây `{CODE}`", 1) == new)
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: the page part, the journey numbers, the floor, the twelfth consecutive arrival",
      prev_row == f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Giao diện phần một của hạng mục ở `{CODE}`: panel «Pha thực thi» trong thẻ brief đã bàn giao, khối ứng viên (thêm, sửa, chuyển danh sách, khách quyết định theo phiên bản và digest, ghi kết quả ngoài hệ thống). "
      f"Hành trình Chromium mới {J['last'][1]} đạt sau {T['red_runs']} lần đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử), đỏ trên trang cũ; hành trình brief có sẵn chạy lại {J['old'][1]} đạt. "
      f"Bộ mặc định trên cây `{CODE}`: {FL[0]} thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, sàn không đổi số; ruff đạt. Ứng dụng báo lịch `enabled` {F['app']['enabled']}, `{F['app']['status']}` ở đầu lượt, lượt thứ mười hai liên tiếp |",
      prev_row[:140])
lich = row(LEDGER, "| Lịch |")
check("«Lịch»: active at runs 99 and 100, twelfth consecutive, 100 and 98 in words",
      f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich
      and f"ở đầu lượt 99 và lượt 100 (lượt 100 mở lúc {STARTED}, {GAP} phút sau khi lượt 99 nhả khóa lúc {PREV_RELEASE}), lượt thứ mười hai liên tiếp" in lich
      and "Một trăm lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi tám lượt có tiến triển và hai lượt" in lich, lich[:160])
danglam = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: part one recorded, the next run builds part two by the table in archive part B",
      f"giao diện phần một (ứng viên của brief đã bàn giao) ở `{CODE}` từ lượt {AT} ngày {VDAY}; còn giao diện phần hai đến năm" in danglam
      and f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và dựng giao diện phần hai (bản thảo) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {RUN}; thứ tự của review 8 lần thứ {N['review_no']}), rồi các phần ba đến năm" in danglam
      and "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |" in danglam, danglam[-420:])
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: the same order, the code of each part named",
      f"theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{CODE}`), rồi giao diện phần ba đến năm (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`)" in vk
      and "rồi AD-59 theo review 8 lần thứ 12;" in vk)
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: written at the write time, run 101 builds part two, the lesson of this run, the schedule sentence, the next reviews",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;")
      and f"giao diện phần một ở `{CODE}`) và dựng giao diện phần hai (bản thảo) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {RUN};" in cp
      and f"(lỗi của lượt {RUN})." in cp
      and f"Lịch: ứng dụng báo `enabled` {F['app']['enabled']}, `{F['app']['status']}` ở đầu lượt 99 và lượt 100 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới." in cp
      and f"Lần review 8 kế (lần thứ {N['review_no'] + 1}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế (lần thứ tư) ở đầu lượt {N['next_r32']}" in cp
      and "Fingerprint runtime `APPROVED`." in cp, cp[:160])
new_lines = [r for r in A if r not in OA]
check("archive: exactly five new lines (one journal row, one decision row, three measure rows)",
      len(new_lines) == 5 and sum(1 for r in new_lines if r.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |")) == 1
      and sum(1 for r in new_lines if r.startswith(f"| {VDAY} | Bảng màn hình ↔ route ↔ vai")) == 1
      and sum(1 for r in new_lines if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in new_lines if r.startswith(f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`")) == 1
      and sum(1 for r in new_lines if r.startswith("| Hành trình `tests/browser_influence_execution.py`")) == 1, [r[:60] for r in new_lines])
jr = one(new_lines, f"| {DAY}, {STARTED} đến {AT} | AD-60 |")
check("journal row: the journey counts, the default suite with its seconds, the ledger read by one agent, the next run",
      jr.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 | Giao diện phần một của AD-60 (`{CODE}`): panel «Pha thực thi» trong thẻ brief đã bàn giao, khối ứng viên.")
      and f"đỏ trên trang cũ ở bước một, {T['journey_runs']} lần chạy trên trang mới ({T['red_runs']} đỏ: {T['page_defects']} lỗi của trang (ô lý do bị bắt buộc cả khi chấp thuận; tiêu điểm rơi vào nút trong ô đóng), {T['test_faults']} lỗi của phép thử), lần thứ {T['journey_runs']} đạt; chạy lại để lấy ảnh: {J['evidence'][1]} đạt ({J['evidence'][4]} s)" in jr
      and f"4 màn × ba độ rộng × sáng tối, {F['readings']} lần đọc tương phản đạt" in jr
      and f"Bộ mặc định trên cây sạch `{CODE}`: {FL[0]} thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, {FL[3]} subtest đạt ({SECS} s), sàn không đổi số; ruff đạt; không đổi tệp Python dưới `app/` hay `migrations/`, không fingerprint mới." in jr
      and f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc)." in jr
      and jr.endswith(f"lượt thứ mười hai liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt 99 nhả khóa). | `{CODE}` (trang `app/static/influence-desk.js`, `app/static/influence-desk.css`, hành trình) và commit sổ của lượt này | hành trình 1 đạt, 24 ảnh và `browser-observations.json` ở `$W/evidence/AD-60/screens-100/`; bộ mặc định 1232 thu thập (758 đạt, 474 bỏ qua, 0 lỗi, 43 subtest) trên cây `{CODE}`; `$W/logs/AD-60i-*` (không kể tệp chứa token) | Lượt {N['next_run']}: giao diện phần hai (bản thảo) của trang `#/influence` |"),
      jr[-260:])
dr = one(new_lines, f"| {VDAY} | Bảng màn hình ↔ route ↔ vai")
headA, headB = A.index("## A. Nhật ký"), A.index("## B. Quyết định")
old_headsB = [i for i, r in enumerate(OA) if i > OA.index("## B. Quyết định") and r.startswith("| 14/12/2026 |")]
check("journal row sits in part A directly above the journal row of run 99; the decision row sits in part B directly above the newest decision row of before",
      headA < A.index(jr) < headB and A[A.index(jr) + 1] == next(r for r in OA if r.startswith("| 2026-12-14, 21:37"))
      and headB < A.index(dr) and A[A.index(dr) + 1] == OA[old_headsB[0]], (A[A.index(jr) + 1][:60], A[A.index(dr) + 1][:60]))
cells = [c.strip() for c in dr.strip().strip("|").split(" | ")]
check("decision row: six cells, the route counts of the facts, the citation",
      len(cells) == 6 and cells[0] == VDAY and f"`$W/tmp/r100_routes.py`, {T['routes']} route của `app/influence_execution.py`" in cells[1]
      and f"đọc {T['reads']} route GET" in cells[1] and f"ghi {T['staff']} route" in cells[1] and f"quyết định {T['client']} route" in cells[1]
      and "(quy định (f) của review 11, quyết định của review 8 lần thứ 12)" in cells[2]
      and cells[-1] == "Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác)", (len(cells), cells[2][-80:]))
heads = [r for r in OA if r.startswith("**Review quản trị")]
check("the cited clause exists in the committed archive as read this run (review 11, point 8, clause f: a button <-> route <-> role table from the server code before the journey)",
      OA.index(next(r for r in heads if "(lần thứ 11)" in r)) < 40 < OA.index(next(r for r in heads if "(lần thứ 10)" in r))
      and OA[40].startswith("8. **Đơn giản hóa.**") and "(f) Mới từ lượt này: trước khi viết hành trình duyệt của một màn hình mới, lập bảng nút ↔ route ↔ vai được phép theo mã server" in OA[40],
      OA[40][:60])
m1 = one(new_lines, f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")
m2 = one(new_lines, f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`")
m3 = one(new_lines, "| Hành trình `tests/browser_influence_execution.py`")
obs = json.loads((EVIDENCE / "screens-100" / "browser-observations.json").read_text(encoding="utf-8"))
BROWSER = obs.get("browser", "")
check("three measure rows with the numbers of the logs and of the observations file",
      m1 == f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của ba tệp hạng mục), lượt {AT} ngày {VDAY} | {FL[0]} phép thử thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, 0 xfail, {FL[3]} subtest đạt ({SECS} s). So với sàn trước đó: không đổi số; tệp hành trình mới không thuộc bộ mặc định (AD-38) |"
      and m2 == f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`, lượt {AT} ngày {VDAY} | {J['old'][1]} đạt ({J['old'][4]} s): thẻ brief đã bàn giao vẫn không đưa nút nào cho tới khi panel thực thi được mở |"
      and m3.startswith(f"| Hành trình `tests/browser_influence_execution.py` (Chromium {BROWSER}, ngoài bộ mặc định), cây `{CODE}`, lượt {AT} ngày {VDAY} | {J['evidence'][1]} đạt, 0 lỗi ({J['evidence'][4]} s theo pytest) ở lần chạy lấy ảnh; trước đó trên trang đã commit: {J['red'][0]} lỗi ở bước một (thẻ brief đã bàn giao chưa có «Pha thực thi»); trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ rồi {J['last'][1]} đạt ({J['last'][4]} s).")
      and f"× {T['screen'][0]} px, {T['screen'][1]} px, {T['screen'][2]} px × sáng và tối: {F['readings']} lần đọc tương phản, 0 lỗi, tràn ngang 0, animation đang chạy 0; {F['shots']} ảnh." in m3
      and m3.endswith(f"thêm {S['add_to_list_ms']}, chuyển danh sách {S['shortlist_to_list_ms']}, quyết định trên bản cũ tới lúc đọc lại {S['stale_decide_to_list_ms']}, quyết định tới danh sách {S['decide_to_list_ms']}, ghi đã liên hệ {S['contacted_to_list_ms']} |"),
      (m1 == m1, m2[:60], m3[-170:]))
numbered = [r for r in NS if re.match(r"^\d+\. ", r)]
old_numbered = [r for r in OS if re.match(r"^\d+\. ", r)]
check("lessons: one line added, numbered 148, about the hidden button and the conditionally required field",
      len(NS) == len(OS) + 1 and numbered[:-1] == old_numbered and numbered[-1].startswith("148. Trong Chromium một nút nằm trong `<details>` đóng vẫn có `offsetParent`")
      and "trường chỉ bắt buộc theo điều kiện phải đặt lại `required=false` ngay khi dựng" in numbered[-1] and numbered[-1].endswith(f"Lượt {RUN}."), numbered[-1][:80])
shots = sorted((EVIDENCE / "screens-100").glob("*.png"))
check("screens and observations of the journey are in the evidence folder (24 pictures, the measured steps)",
      len(shots) == F["shots"] == 24 and obs["steps"] == S and len(obs["readings"]) == F["readings"], (len(shots), obs.get("steps")))
dlog = log("AD-60i-default.log")
check("default-suite log: clean tree of the item commit, exit 0, the verdict line of the facts, ended",
      dlog.startswith(f"tree {CODE} uncommitted=0") and "pytest exit=0" in dlog and D["line"] in dlog and dlog.rstrip().split("\n")[-1].startswith("suite end "), dlog[:90])


def verdict(name):
    return [line for line in log(name).split("\n") if re.match(r"^\d+ (passed|failed)", line)]


def verdict_is(name, count, kind, seconds):
    lines = verdict(name)
    return len(lines) == 1 and lines[0].startswith(f"{count} {kind} in {seconds}s")


runs_ok = all(verdict_is(f"AD-60i-journey-{n}.log", J["runs"][str(n)][0] or J["runs"][str(n)][1], "failed" if J["runs"][str(n)][0] else "passed", J["runs"][str(n)][4]) for n in range(1, 9))
others = [p.name for p in (W / "logs").glob("AD-60i-journey*.log") if not re.match(r"AD-60i-journey(-old|-red)?\.log$|AD-60i-journey-\d+\.log$", p.name)]
evidence_logs = [name for name in sorted(p.name for p in (W / "logs").glob("AD-60i-journey-*.log")) if verdict_is(name, J["evidence"][1], "passed", J["evidence"][4])]
check("journey logs: red on the old page; runs 1 to 8 as the facts say; a log of the evidence run; the old journey passed",
      verdict_is("AD-60i-journey-red.log", J["red"][0], "failed", J["red"][4]) and runs_ok and len(evidence_logs) >= 1
      and verdict_is("AD-60i-journey-old.log", J["old"][1], "passed", J["old"][4]) and not others,
      (verdict("AD-60i-journey-red.log"), runs_ok, evidence_logs, verdict("AD-60i-journey-old.log"), others))
scan = (EVIDENCE / "token-scan-100.txt").read_text(encoding="utf-8")
check("token scan clean (the token lives only in the run-begin record)", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60i-run-begin.out']" in scan)
release = log("AD-60i-release.log")
check("release log: own token, no pytest process left, released at the label time, no lock after, clean tree, backup equal, lock held 30 to 40 minutes",
      f"nhả khóa lúc {RELEASE} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát 0; công cụ trả: run lock released" in release
      and "run-status sau đó: run lock: none" in release and "--- tiến trình pytest còn chạy: 0" in release
      and "token của lượt này khớp token trong tệp khóa: yes (giá trị không ghi)" in release and "cây sạch sau commit ghi sổ: yes" in release
      and "trùng khít: yes" in release and f"item=AD-60 started={DAY}T22:18:09 age={HELD} minutes" in release and 30 <= HELD <= 40, HELD)
receipt = (EVIDENCE / "close-receipt-100.txt").read_text(encoding="utf-8")
check("close receipt of run 100 equals the release log and carries the run 100 heading",
      receipt.strip() == release.strip() and receipt.lstrip().startswith("=== AD-60 lượt 100: giao diện phần một của trang influence"))
guard = (EVIDENCE / "guard-100.log").read_text(encoding="utf-8")
check("guard log: protected sections identical, the allowed sections changed, archive 0 removed 5 added, counters, no token",
      "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 8. Phiếu hạng mục đang làm', '## 12. Bảng điều khiển và chi phí']" in guard
      and "archive numstat: 0 removed, 5 added" in guard and "token and secret scan of the diff: clean" in guard
      and f"counters [{', '.join(map(str, CA))}] | items {F['items']['total']} | DONE {F['items']['done']}" in guard and "token=" not in guard, guard[-160:])
check("logs of the run: model calls 0 before and after, fingerprint APPROVED, the lock copy of this run, the shape check without traceback",
      "model calls after: 0" in log("AD-60i-model-before.txt") and "model calls after: 0" in log("AD-60i-model-after.txt")
      and "RESULT: APPROVED" in log("AD-60i-fp-check-pre.log") and f"started={DAY}T22:18:09" in log("AD-60i-lock.txt")
      and log("AD-60i-lock.txt").strip().split("\n")[0] == "item=AD-60" and "Traceback" not in log("AD-60i-shape.log"))
shape = log("AD-60i-shape.log")
check("shape check: the archive gained five rows, nothing unterminated; the new row of part A has six cells",
      "docs/AMC-AUTO-DEV-ARCHIVE.md HEAD {'rows': 870, 'unterminated': 0, 'cr': 0, 'placeholders': 6} now {'rows': 875, 'unterminated': 0," in shape
      and "new A row cells: 6" in shape, shape[:260])
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed" + (f" | {failed}" if failed else ""))
sys.exit(0 if not failed else 1)
