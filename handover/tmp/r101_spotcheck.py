"""Run 101, read-only: spot check the committed records against closing-facts-101.json, labels-101.txt, Git (HEAD~1), backup and logs.
Expectations are read from the facts file and from the files of the previous commit; typed phrases are copied from r101.py.
Usage: r101_spotcheck.py <repo> <W>"""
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
F = json.loads((EVIDENCE / "closing-facts-101.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-101.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
L100 = dict(line.split("=", 1) for line in (EVIDENCE / "labels-100.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT100, STARTED100 = L100["AT"], L100["STARTED"]
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dd/mm/yyyy
CA, CB = F["counters_after"], F["counters_before"]
N, FL, T, J, D = F["review"], F["floor"], F["facts"], F["journey"], F["default"]
CODE, PAGE1, G = F["code"], F["page1"], F["grown"]
RED, FIRST, BOTH, OLD, RUNS = J["red"], J["first"], J["both"], J["old"], J["runs"]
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
held = re.search(r"age=([0-9]+) minutes", log("AD-60j-release.log"))
HELD = int(held.group(1)) if held else -1
PREV_RELEASE, GAP = F["prev_release"], F["gap"]
check("facts file: run 101, item AD-60, page part two, above the records commit of run 100, 0 model calls, floor unchanged, default suite green",
      (RUN, F["item"], F["prev"], F["kind"], F["at"], F["lock"], PAGE1) == (101, "AD-60", "adc6999", "page part two (no Python change)", AT, "23:10:13", "152d649")
      and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and FL == [1232, 758, 474, 43]
      and (D["exit"], D["passed"], D["skipped"], D["subtests"]) == (0, 758, 474, 43), (RUN, F["kind"], F["calls"], FL, D))
check("facts file: the journey (red on the old page; four runs on the new page, two red, both test faults; two journeys passed; the old journey passed)",
      RED[0] == "1" and FIRST[1] == "1" and BOTH[1] == "2" and OLD[1] == "1"
      and sorted(RUNS, key=int) == [str(n) for n in range(1, 5)] and [(RUNS[str(n)][0], RUNS[str(n)][1]) for n in range(1, 5)] == [("1", None), (None, "1"), ("1", "1"), (None, "2")]
      and (T["part"], T["journey_runs"], T["red_runs"], T["page_defects"], T["test_faults"], T["draft_routes"], T["draft_writes"], T["screen"]) == (2, 4, 2, 0, 2, 6, 4, [1440, 820, 390])
      and (F["shots"], F["readings"], F["readings_all"]) == (42, 18, 42), (RED, FIRST, BOTH, OLD, RUNS, T))
check("sheet growth: fields 10 and 11 within the caps of review 12, fields 14 and 15 grew, the other eleven did not",
      0 < G["10"] <= T["cap10"] and 0 < G["11"] <= T["cap11"] and G["14"] > 0 and G["15"] > 0 and all(G[k] == 0 for k in map(str, (1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13))), G)
check("next run, review and ra 32 numbers; the ledger read by the agent",
      (N["run"], N["prev"], N["next_run"], N["review_no"], N["next_review_run"], N["next_r32"], N["lines"], N["pg_run"], N["agent_tokens"], N["agent_tool_uses"], N["agent_seconds"]) == (101, 100, 102, 12, 107, 131, 496, 73, 562451, 12, 349), N)
check("counters: total and progressed +1, both review counters +1, the others kept", CA == [101, 99, 2, 27, 2, 2] and CB == [100, 98, 2, 27, 1, 1], (CA, CB))
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    new, old = row(LEDGER, f"| {label} |"), row(OLD_LEDGER, f"| {label} |")
    nb, ob = new.split("|")[2], old.split("|")[2]
    check(f"counter «{label}» = {value}; the rest of the row as before", new == old.replace("|" + ob + "|", "|" + nb + "|", 1) and nb.strip() == str(value), new[:80])
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
arrivals = [line for line in tally_lines if re.match(r"2026-12-14T23:(1[0-9]|[2-5][0-9]):[0-9][0-9] BUSY ", line)]
check("folded tally equals the unfolded line count (27) and no scheduled activation was tallied while this run held the lock (from 23:10)",
      (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == str(len(tally_lines)) and len(tally_lines) == 27 and not arrivals, (len(tally_lines), arrivals[:3]))
check("HEAD is the records commit on main directly above the item commit; tree clean",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-2", "--format=%h").split() == [git("rev-parse", "--short", "HEAD").strip(), CODE])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only (no code, no test)",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
numstat = {r.split("\t")[2].split("/")[-1]: (int(r.split("\t")[0]), int(r.split("\t")[1])) for r in git("show", "--numstat", "--format=", "HEAD").split("\n") if r.strip()}
check("records commit numstat: ledger 17 added 17 removed, archive 5 added 0 removed, lessons 1 added 0 removed",
      numstat == {"AMC-AUTO-DEV-LEDGER.md": (17, 17), "AMC-AUTO-DEV-ARCHIVE.md": (5, 0), "AMC-AUTO-DEV-LESSONS.md": (1, 0)}, numstat)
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
check("the sheet intro is unchanged", [r for r in NEW_SHEET if r.startswith("Ưu tiên bậc 3")] == [r for r in OLD_SHEET if r.startswith("Ưu tiên bậc 3")])
for field, key in (("10. Acceptance criteria", "10"), ("11. Test requirements", "11"), ("14. Required evidence", "14"), ("15. Stop, rollback, handoff", "15")):
    new, old = one(NEW_SHEET, f"| {field} |"), one(OLD_SHEET, f"| {field} |")
    head = old.rstrip()[:-1].rstrip()
    added = new[len(head):-2] if new.startswith(head) and new.endswith(" |") else None
    check(f"sheet field {key}: one sentence appended, grew by the measured number, within the cap",
          added is not None and added.startswith(" ") and added.strip() != "" and added == " " + added.strip() and len(new) - len(old) == G[key]
          and (key not in ("10", "11") or G[key] <= T["cap" + key]), added[:70] if added else new[:100])
check("sheet field 10 says what is not done yet (parts three to five, the module document, the closing)",
      "Chưa làm: giao diện phần ba đến năm, tài liệu module và đóng L3." in one(NEW_SHEET, "| 10. Acceptance criteria |")
      and "giao diện phần hai (bản thảo của brief đã bàn giao) có hành trình Chromium đạt" in one(NEW_SHEET, "| 10. Acceptance criteria |"))
new, old = row(LEDGER, "| Kế tiếp |"), row(OLD_LEDGER, "| Kế tiếp |")
core = old.rstrip()[:-1].rstrip()
added = new[len(core):-2] if new.startswith(core) and new.endswith(" |") else None
check("«Kế tiếp»: exactly one entry appended at the end",
      added == f"; Lượt {RUN} ({AT}): giao diện phần hai của AD-60 (bản thảo: thêm, lập phiên bản theo digest, kiểm phạm vi, đánh dấu đã kiểm; hai hành trình Chromium {BOTH[1]} đạt, `{CODE}`)", added)
new, old = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
old_head = f"Mặc định (SQLite): chạy lại ở lượt {AT100} ngày {VDAY} trên cây sạch `{PAGE1}` ("
m = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt " + re.escape(AT) + rf" ngày {re.escape(VDAY)} trên cây sạch `{CODE}` \(.*?Trước đó, lượt {re.escape(AT100)} ngày {re.escape(VDAY)} trên cây sạch `{PAGE1}` \(", new)
check("«Sàn test»: the new head carries the measured floor and seconds, the earlier head kept as «Trước đó», the rest identical",
      bool(m) and new.replace(m.group(0), old_head, 1) == old
      and f"{FL[0]} phép thử thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, 0 xfail, {FL[3]} subtest đạt ({SECS} s)" in m.group(0)
      and f"So với sàn trước đó ({FL[1]} đạt, {FL[2]} bỏ qua): không đổi số. Trước đó, " in m.group(0) and f"({SECS} s)" not in old_head, m.group(0)[:200] if m else new[:120])
new, old = row(LEDGER, "| AD-60 |"), row(OLD_LEDGER, "| AD-60 |")
old_tail = f"giao diện phần một ở `{PAGE1}` (lượt {AT100} ngày {VDAY}: panel thực thi, khối ứng viên, hành trình Chromium 1 đạt); còn giao diện phần hai đến năm, tài liệu và đóng L3 | IN_PROGRESS |"
new_tail = f"giao diện phần một ở `{PAGE1}`, phần hai ở `{CODE}` (lượt {AT} ngày {VDAY}: khối bản thảo trong panel thực thi, hai hành trình Chromium {BOTH[1]} đạt); còn giao diện phần ba đến năm, tài liệu và đóng L3 | IN_PROGRESS |"
check("the row of AD-60 in section 7: only its tail changed, still IN_PROGRESS", old.count(old_tail) == 1 and old.replace(old_tail, new_tail, 1) == new, new[-200:])
new, old = row(LEDGER, "| Kiểm thử |"), row(OLD_LEDGER, "| Kiểm thử |")
old_stem = f"lượt {AT100} ngày {VDAY}, cây `{PAGE1}`"
check("«Kiểm thử»: only the time and the tree of the latest default run changed", old.count(old_stem) == 1 and old.replace(old_stem, f"lượt {AT} ngày {VDAY}, cây `{CODE}`", 1) == new)
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: the drafts block, the journey numbers, the floor, the thirteenth consecutive arrival",
      prev_row == f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Giao diện phần hai của hạng mục ở `{CODE}`: khối bản thảo trong panel «Pha thực thi» của thẻ brief đã bàn giao (thêm bản thảo, lập phiên bản từ digest đã đọc, kiểm phạm vi nêu đúng trích dẫn và số liệu, đánh dấu đã kiểm chỉ khi bản hiện tại trong phạm vi; người liên hệ của khách chỉ đọc). "
      f"Hành trình Chromium của phần hai đỏ trên trang cũ; trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử), rồi hai hành trình của tệp {BOTH[1]} đạt; hành trình brief có sẵn chạy lại {OLD[1]} đạt. "
      f"Bộ mặc định trên cây `{CODE}`: {FL[0]} thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, sàn không đổi số; ruff đạt trên tệp đã đổi. Ứng dụng báo lịch `enabled` {F['app']['enabled']}, `{F['app']['status']}` ở đầu lượt, lượt thứ mười ba liên tiếp |",
      prev_row[:140])
lich = row(LEDGER, "| Lịch |")
check("«Lịch»: active at runs 100 and 101, thirteenth consecutive, 101 and 99 in words",
      f"(lần kiểm gần nhất {VDAY} lúc {F['app']['checked']})" in lich
      and f"ở đầu lượt 100 và lượt 101 (lượt 101 mở lúc {STARTED}, {GAP} phút sau khi lượt 100 nhả khóa lúc {PREV_RELEASE}), lượt thứ mười ba liên tiếp" in lich
      and "Một trăm một lượt định kỳ có khóa tính đến lượt này; trong đó chín mươi chín lượt có tiến triển và hai lượt" in lich, lich[:160])
NEXT_OLD = f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và dựng giao diện phần hai (bản thảo) của trang `#/influence`"
NEXT_NEW = f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và dựng giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence`"
new, old = row(LEDGER, "| Hạng mục đang làm |"), row(OLD_LEDGER, "| Hạng mục đang làm |")
done1 = re.search(r"giao diện phần một \(ứng viên của brief đã bàn giao\) ở `" + PAGE1 + r"` từ lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}; còn giao diện phần hai đến năm,", old)
expected = old.replace(done1.group(0), f"giao diện phần một (ứng viên) ở `{PAGE1}`, phần hai (bản thảo) ở `{CODE}` từ lượt {AT} ngày {VDAY}; còn giao diện phần ba đến năm,", 1) if done1 else None
expected = expected.replace(NEXT_OLD, NEXT_NEW, 1).replace("(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi các phần ba đến năm, tài liệu", "(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi các phần bốn, năm, tài liệu", 1) if expected else None
check("«Hạng mục đang làm»: exactly three passages changed (part two recorded; the next run builds part three; the parts after it)", bool(done1) and expected == new, (done1 is None, new[-420:] if expected != new else ""))
new, old = row(LEDGER, "| Việc kế |"), row(OLD_LEDGER, "| Việc kế |")
expected = old.replace(NEXT_OLD, NEXT_NEW, 1).replace(f"theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{PAGE1}`), rồi giao diện phần ba đến năm (mã phần một ở `7f27941`",
                                                      f"theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{PAGE1}`, phần hai ở `{CODE}`), rồi giao diện phần bốn, năm (mã phần một ở `7f27941`", 1)
check("«Việc kế»: exactly two passages changed", old.count(NEXT_OLD) == 1 and expected == new and new[-200:] == old[-200:], new[-260:])
cp = row(LEDGER, "**Checkpoint cho lượt kế")
oldcp = row(OLD_LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: head rewritten up to point (2); everything from point (2) on kept, except the schedule sentence and the carried question of part two",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {VDAY}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;")
      and f"giao diện phần một ở `{PAGE1}`, phần hai ở `{CODE}`) và dựng giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {N['prev']}; mẫu: `$W/tmp/r101.py`" in cp
      and f"(lỗi của lượt {RUN})" in cp and f"(lỗi của lượt {N['prev']})" in cp and "(xem lại khi làm giao diện)" not in cp
      and cp[cp.index("(2) mỗi phần:"):].replace("Câu hỏi mang theo từ phần hai (giao diện phần hai đã vẽ ở lượt " + str(RUN) + ": trang nêu đúng chuỗi tìm thấy dưới nhãn «Số liệu»; vẫn chờ quyết của chủ dự án hoặc lần rà 32 kế)", "Câu hỏi mang theo từ phần hai (xem lại khi làm giao diện)", 1)
      .replace(f"Lịch: ứng dụng báo `enabled` {F['app']['enabled']}, `{F['app']['status']}` ở đầu lượt {N['prev']} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới.",
               f"Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt {N['prev'] - 1} và lượt {N['prev']} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới.", 1)
      == oldcp[oldcp.index("(2) mỗi phần:"):], cp[:160])
check("checkpoint: the next reviews and the fingerprint line are still there",
      f"Lần review 8 kế (lần thứ {N['review_no'] + 1}) ở đầu lượt {N['next_review_run']}, lần rà 32 kế (lần thứ tư) ở đầu lượt {N['next_r32']}" in cp and "Fingerprint runtime `APPROVED`." in cp)
new_lines = [r for r in A if r not in OA]
check("archive: exactly five new lines (one journal row, one decision row, three measure rows)",
      len(new_lines) == 5 and sum(1 for r in new_lines if r.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-60 |")) == 1
      and sum(1 for r in new_lines if r.startswith(f"| {DAY} | Khối bản thảo trong panel thực thi")) == 1
      and sum(1 for r in new_lines if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in new_lines if r.startswith(f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`")) == 1
      and sum(1 for r in new_lines if r.startswith("| Hai hành trình của `tests/browser_influence_execution.py`")) == 1, [r[:60] for r in new_lines])
jr = one(new_lines, f"| {DAY}, {STARTED} đến {AT} | AD-60 |")
screens = EVIDENCE / "screens-101"
obs = json.loads((screens / "browser-observations-drafts.json").read_text(encoding="utf-8"))
obs1 = json.loads((screens / "browser-observations.json").read_text(encoding="utf-8"))
BROWSER = obs.get("browser", "")
S = F["steps"]
fragments = [
    f"| {DAY}, {STARTED} đến {AT} | AD-60 | Giao diện phần hai của AD-60 (`{CODE}`): khối bản thảo trong panel «Pha thực thi» của thẻ brief đã bàn giao.",
    f"trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử: đọc chữ trong ô đóng bằng `inner_text`, khẳng định khối đặt trước khi mở panel), lần thứ {T['journey_runs']} đạt với cả hai hành trình ({BOTH[1]} đạt, {BOTH[4]} s); "
    f"{len({r['stage'] for r in obs1['readings'] + obs['readings']})} màn × ba độ rộng × sáng tối, {F['readings_all']} lần đọc tương phản đạt; hành trình brief có sẵn chạy lại {OLD[1]} đạt. ",
    f"Bộ mặc định trên cây sạch `{CODE}`: {FL[0]} thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, {FL[3]} subtest đạt ({SECS} s), sàn không đổi số; ruff đạt trên tệp đã đổi (cả cây còn {T['ruff_repo']} cảnh báo ruff ở thư mục lượt này không chạm); không đổi tệp Python dưới `app/` hay `migrations/`, không fingerprint mới. "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc). Ứng dụng báo lịch `enabled` {F['app']['enabled']}, `{F['app']['status']}` ở đầu lượt, lượt thứ mười ba liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt {N['prev']} nhả khóa). ",
]
missing = [f[:70] for f in fragments if f not in jr]
check("journal row: the drafts block, the journey counts, the default suite with its seconds, the ledger read by one agent, the next run",
      jr.startswith(fragments[0]) and not missing
      and jr.endswith(f"hai hành trình {BOTH[1]} đạt, {F['shots']} ảnh và hai tệp số đo ở `$W/evidence/AD-60/screens-101/`; bộ mặc định {FL[0]} thu thập ({FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, {FL[3]} subtest) trên cây `{CODE}`; `$W/logs/AD-60j-*` (không kể tệp chứa token) | Lượt {N['next_run']}: giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence` |"),
      (missing, jr[-200:]))
dr = one(new_lines, f"| {DAY} | Khối bản thảo trong panel thực thi")
headA, headB = A.index("## A. Nhật ký"), A.index("## B. Quyết định")
old_headsB = [i for i, r in enumerate(OA) if i > OA.index("## B. Quyết định") and r.startswith(f"| {VDAY} |")]
check("journal row sits in part A directly above the journal row of run 100; the decision row sits in part B directly above the newest decision row of before (run 100)",
      headA < A.index(jr) < headB and A[A.index(jr) + 1] == next(r for r in OA if r.startswith(f"| {DAY}, {STARTED100} đến "))
      and headB < A.index(dr) and A[A.index(dr) + 1] == OA[old_headsB[0]], (A[A.index(jr) + 1][:60], A[A.index(dr) + 1][:60]))
cells = [c.strip() for c in dr.strip().strip("|").split(" | ")]
check("decision row: six cells, the route counts of the facts, the mark rule, the sequential reads, the open question of the design run",
      len(cells) == 6 and cells[0] == DAY and f"({T['draft_routes']} route phần hai: {T['draft_writes']} ghi của nhân viên từ vai editor và hai lần đọc)" in cells[1]
      and "nút «Đánh dấu đã kiểm» chỉ hiện khi bản hiện tại trong phạm vi và chưa được đánh dấu" in cells[1] and "hai danh sách (ứng viên, bản thảo) đọc lần lượt" in cells[1]
      and f"(câu hỏi thiết kế của lượt {T['design_run']} còn nợ)" in cells[4]
      and cells[-1] == "Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác)", (len(cells), cells[4][-80:]))
m1 = one(new_lines, f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")
m2 = one(new_lines, f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`")
m3 = one(new_lines, "| Hai hành trình của `tests/browser_influence_execution.py`")
check("three measure rows with the numbers of the logs and of the observations files",
      m1 == f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của ba tệp hạng mục), lượt {AT} ngày {VDAY} | {FL[0]} phép thử thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, 0 xfail, {FL[3]} subtest đạt ({SECS} s). So với sàn trước đó: không đổi số; tệp hành trình mới không thuộc bộ mặc định (AD-38) |"
      and m2 == f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`, lượt {AT} ngày {VDAY} | {OLD[1]} đạt ({OLD[4]} s): thẻ brief đã bàn giao vẫn không đưa nút nào cho tới khi panel thực thi được mở |"
      and m3.startswith(f"| Hai hành trình của `tests/browser_influence_execution.py` (Chromium {BROWSER}, ngoài bộ mặc định), cây `{CODE}`, lượt {AT} ngày {VDAY} | {BOTH[1]} đạt, 0 lỗi ({BOTH[4]} s theo pytest) ở lần chạy lấy ảnh; hành trình phần hai trên trang đã commit: {RED[0]} lỗi ở bước một (panel chưa có khối bản thảo); trên trang mới {T['journey_runs']} lần chạy ({RUNS['1'][0]} lỗi và {RUNS['3'][0]} lỗi ở hai lần đỏ, rồi {FIRST[1]} đạt ở lần hai và {BOTH[1]} đạt ở lần bốn). ")
      and f"{len({r['stage'] for r in obs1['readings'] + obs['readings']})} màn (bốn của phần một, ba của phần hai: ngoài phạm vi, đã kiểm, người liên hệ đọc) × {T['screen'][0]} px, {T['screen'][1]} px, {T['screen'][2]} px × sáng và tối: {F['readings_all']} lần đọc tương phản, 0 lỗi, tràn ngang 0, animation đang chạy 0; {F['shots']} ảnh." in m3
      and m3.endswith(f"thêm bản thảo {S['add_draft_to_card_ms']}, kiểm phạm vi {S['scope_check_to_card_ms']}, lập bản từ digest đã cũ tới lúc đọc lại {S['stale_revise_to_card_ms']} |"),
      (m1 == m1, m2[:60], m3[-170:]))
numbered = [r for r in NS if re.match(r"^\d+\. ", r)]
old_numbered = [r for r in OS if re.match(r"^\d+\. ", r)]
check("lessons: one line added, numbered 149, about the hidden text, the assertion after the panel opens and the helper refactor",
      len(NS) == len(OS) + 1 and numbered[:-1] == old_numbered and numbered[-1].startswith("149. Chữ nằm trong `<details>` đóng đọc bằng `text_content()`")
      and "Khẳng định về khối trong panel đặt sau khi panel mở" in numbered[-1] and numbered[-1].endswith(f"Lượt {RUN}."), numbered[-1][:80])
shots = sorted(screens.glob("*.png"))
check("screens and observations of both journeys are in the evidence folder (42 pictures, the measured steps of the drafts journey)",
      len(shots) == F["shots"] == 42 and obs["steps"] == S and len(obs["readings"]) == F["readings"] == 18 and len(obs1["readings"]) == 24
      and len({(r["stage"], *r["viewport"], r["theme"]) for r in obs1["readings"] + obs["readings"]}) == 42, (len(shots), obs.get("steps")))
dlog = log("AD-60j-default.log")
check("default-suite log: clean tree of the item commit, exit 0, the verdict line of the facts, ended",
      dlog.startswith(f"tree {CODE} uncommitted=0") and "pytest exit=0" in dlog and D["line"] in dlog and dlog.rstrip().split("\n")[-1].startswith("suite end "), dlog[:90])


def verdict(name):
    return [line for line in log(name).split("\n") if re.match(r"^\d+ (passed|failed)", line)]


def verdict_is(name, count, kind, seconds):
    lines = verdict(name)
    return len(lines) == 1 and re.fullmatch(re.escape(f"{count} {kind}") + r"(, \d+ \w+)* in " + re.escape(seconds) + "s", lines[0]) is not None


runs_ok = all(verdict_is(f"AD-60j-journey-{n}.log", RUNS[str(n)][0] or RUNS[str(n)][1], "failed" if RUNS[str(n)][0] else "passed", RUNS[str(n)][4]) for n in range(1, 5))
others = [p.name for p in (W / "logs").glob("AD-60j-journey-*.log") if not re.match(r"AD-60j-journey(-old|-red0-refactor|-red)?\.log$|AD-60j-journey-\d+\.log$", p.name)]
check("journey logs: red on the old page (the drafts block missing); the run before it stopped on the test file itself; runs 1 to 4 as the facts say; the old journey passed",
      verdict_is("AD-60j-journey-red.log", RED[0], "failed", RED[4]) and "bản thảo nào" in log("AD-60j-journey-red.log") and "NameError" in log("AD-60j-journey-red0-refactor.log")
      and runs_ok and verdict_is("AD-60j-journey-old.log", OLD[1], "passed", OLD[4]) and not others,
      (verdict("AD-60j-journey-red.log"), runs_ok, verdict("AD-60j-journey-old.log"), others))
check("the page of this commit holds the drafts block and reads its two lists one after the other (no parallel pair)",
      "function draftCard(" in (repo / "app" / "static" / "influence-desk.js").read_text(encoding="utf-8") and "Promise.all" not in (repo / "app" / "static" / "influence-desk.js").read_text(encoding="utf-8")
      and "const found=await api(base+'/prospects'), written=await api(base+'/drafts');" in (repo / "app" / "static" / "influence-desk.js").read_text(encoding="utf-8"))
scan = (EVIDENCE / "token-scan-101.txt").read_text(encoding="utf-8")
check("token scan clean (the token lives only in the run-begin record)", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60j-run-begin.out']" in scan)
release = log("AD-60j-release.log")
check("release log: own token, no pytest process left, released at the label time, no lock after, clean tree, backup equal, lock held under 60 minutes",
      f"nhả khóa lúc {RELEASE} bằng run-end với token của chính lượt này (không gọi run-revoke); mã thoát 0; công cụ trả: run lock released" in release
      and "run-status sau đó: run lock: none" in release and "--- tiến trình pytest còn chạy: 0" in release
      and "token của lượt này khớp token trong tệp khóa: yes (giá trị không ghi)" in release and "cây sạch sau commit ghi sổ: yes" in release
      and "trùng khít: yes" in release and f"item=AD-60 started={DAY}T23:10:13 age={HELD} minutes" in release and 0 <= HELD < 60, HELD)
receipt = (EVIDENCE / "close-receipt-101.txt").read_text(encoding="utf-8")
check("close receipt of run 101 equals the release log and carries the run 101 heading",
      receipt.strip() == release.strip() and receipt.lstrip().startswith("=== AD-60 lượt 101: giao diện phần hai của trang influence"))
guard = (EVIDENCE / "guard-101.log").read_text(encoding="utf-8")
check("guard log: protected sections identical, the allowed sections changed, archive 0 removed 5 added, counters, no token",
      "protected ledger sections identical to HEAD: 6" in guard
      and "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 8. Phiếu hạng mục đang làm', '## 12. Bảng điều khiển và chi phí']" in guard
      and "archive numstat: 0 removed, 5 added" in guard and "token and secret scan of the diff: clean" in guard
      and f"counters [{', '.join(map(str, CA))}] | items {F['items']['total']} | DONE {F['items']['done']}" in guard and "token=" not in guard, guard[-160:])
check("logs of the run: model calls 0 before and after, fingerprint APPROVED, the lock copy of this run, the shape check without traceback, ruff clean on the changed file",
      "model calls after: 0" in log("AD-60j-model-before.txt") and "model calls after: 0" in log("AD-60j-model-after.txt")
      and "RESULT: APPROVED" in log("AD-60j-fp-check-pre.log") and f"started={DAY}T23:10:13" in log("AD-60j-lock.txt")
      and log("AD-60j-lock.txt").strip().split("\n")[0] == "item=AD-60" and "Traceback" not in log("AD-60j-shape.log")
      and log("AD-60j-ruff-1.log").strip() == "All checks passed!" and "Found 285 errors." in log("AD-60j-ruff-repo.log"))
shape = log("AD-60j-shape.log")
check("shape check: the archive gained five rows, nothing unterminated; the new row of part A has six cells",
      "docs/AMC-AUTO-DEV-ARCHIVE.md HEAD {'rows': 875, 'unterminated': 0, 'cr': 0, 'placeholders': 6} now {'rows': 880, 'unterminated': 0," in shape
      and "new A row cells: 6" in shape, shape[:260])
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed" + (f" | {failed}" if failed else ""))
sys.exit(0 if not failed else 1)
