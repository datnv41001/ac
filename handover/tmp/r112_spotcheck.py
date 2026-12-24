"""Run 112: check the committed records of run 112 (a documentation run: the MKT-14 line of two status documents) against the logs, the facts
file, Git and the two documents. The three record documents are read at <records commit> through git show, so the same check runs on a
seeded clone. Times, minutes and hashes come from the facts file and the labels, never typed.
Usage: r112_spotcheck.py <repo> <W> <records commit> <result file>
Prints one line per check and ends with RESULT: spotcheck-112: N ok, M failed"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, REC, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-112.json").read_text(encoding="utf-8"))
RUN, CODE, PREV, FLOOR_TREE, ITEM = F["run"], F["code"], F["head"]["backup"], F["floor_tree"], F["item"]
assert (RUN, PREV, FLOOR_TREE, ITEM) == (112, "9e87ea2", "4161326", "AD-60"), (RUN, PREV, FLOOR_TREE, ITEM)
IMPL, PR9 = "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"
DOCS = [IMPL, PR9]
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f" | {str(detail)[:220]}" if not ok else ""))


def at(commit, path):
    return git("show", f"{commit}:{path}").replace("\r\n", "\n")


def row(text, prefix):
    return [line for line in text.split("\n") if line.startswith(prefix)]


def field(text, number):
    """The row of field <number> in the sheet of AD-60: the ledger holds two sheets, AD-60's is the later one."""
    hits = row(text, f"| {number}. ")
    assert len(hits) == 2, (number, len(hits))
    return hits[-1]


def text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


L, A, S = at(REC, "docs/AMC-AUTO-DEV-LEDGER.md"), at(REC, "docs/AMC-AUTO-DEV-ARCHIVE.md"), at(REC, "docs/AMC-AUTO-DEV-LESSONS.md")
LP, AP, SP = at(PREV, "docs/AMC-AUTO-DEV-LEDGER.md"), at(PREV, "docs/AMC-AUTO-DEV-ARCHIVE.md"), at(PREV, "docs/AMC-AUTO-DEV-LESSONS.md")
AT, LOCK, GAP, BEFORE = F["at"], F["lock"][len("started="):], F["gap"], F["agent_before"]
LOCKHM = LOCK[11:16]
labels = dict(line.split("=", 1) for line in text(E / "labels-112.txt").strip().split("\n"))

# --- commits and the code tree ------------------------------------------------------------------------------------------------------------------
subject = git("log", "-1", "--format=%s", REC).strip()
check("records commit subject starts 'AD-60 run 112 records'", subject.startswith("AD-60 run 112 records:"), subject[:60])
check("records commit changes exactly the three record documents", sorted(git("show", "--name-only", "--format=", REC).split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
since = git("rev-list", "--reverse", f"{PREV}..{REC}").split()
check("two commits since the records of run 111: the two status documents, then the records", len(since) == 2 and since[0].startswith(CODE) and since[1].startswith(REC[:7]), [p[:7] for p in since])
check("item commit holds the two status documents only, subject 'AD-60 status line:'", git("show", "--name-only", "--format=", CODE).split() == DOCS and git("log", "-1", "--format=%s", CODE).startswith("AD-60 status line:"))
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
check("numstat of the records commit: archive 2/0, lessons 1/0, ledger 15/15", numstat.get("docs/AMC-AUTO-DEV-ARCHIVE.md") == (2, 0) and numstat.get("docs/AMC-AUTO-DEV-LESSONS.md") == (1, 0) and numstat.get("docs/AMC-AUTO-DEV-LEDGER.md") == (15, 15), numstat)
changed_since_floor = git("diff", "--name-only", FLOOR_TREE, CODE).split()
check("the code tree equals the tree of the floor: only documents changed since 4161326", bool(changed_since_floor) and all(f.startswith("docs/") for f in changed_since_floor) and set(DOCS) <= set(changed_since_floor), changed_since_floor)

# --- the two documents at the item commit ----------------------------------------------------------------------------------------------------------
for doc, numbers in ((IMPL, [9, 100]), (PR9, [59])):
    new, old = at(CODE, doc).split("\n"), at(PREV, doc).split("\n")
    diff = [i for i, (a, b) in enumerate(zip(old, new), 1) if a != b]
    check(f"{Path(doc).name}: same number of lines ({len(old)}), only {'lines 9 and 100' if doc == IMPL else 'line 59'} differ", len(old) == len(new) and diff == numbers, diff)
I, P = at(CODE, IMPL), at(CODE, PR9)
NEW = {I: ["pha thực thi của brief đang làm ở mục `AD-60` (đã có mã của năm phần và lối rút lại, chưa đóng)", "chưa chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng, nên pha thực thi chưa ghi «đóng ở mức L3»",
           "ứng viên 5/5, bản thảo 6/6 sau 4/6 ở lần đầu, thỏa thuận 4/4, việc của sự kiện 5/5, kết quả đo 4/4, lối rút lại 8/8", "đang đóng ở mức L3 (mục `AD-60`)"],
       P: ["đang làm, chưa đóng ở mức L3:", "(lần cuối 54/54), bộ PostgreSQL đầy đủ chưa chạy lại cho lần đóng", "[tài liệu module](INFLUENCE-OPERATIONS.md)"]}
for doc, needles in NEW.items():
    check(f"{'IMPLEMENTATION_STATUS' if doc is I else 'PR9-TRACEABILITY'}.md: the {len(needles)} key statements are each there once", all(doc.count(s) == 1 for s in needles), [s[:40] for s in needles if doc.count(s) != 1])
check("the sentences that listed the five parts as not done are gone", "Phần chưa làm, cần hạng mục riêng: nghiên cứu và chọn KOL" not in I and "đo lường và nối lượt bàn giao của brief vào đường bàn giao thật còn mở ở hạng mục riêng" not in P)
dc_pre, dc_post = text(W / "tmp" / "r112-doccheck-pre.out"), text(E / "doccheck-112.txt")
check("document check before the commit equals the check on the committed tree: 28/28 names, 17 statement checks, 0 failed, no FAIL or MISSING line",
      dc_pre == dc_post == text(W / "logs" / "AD-60s-doccheck.out") and dc_post.rstrip().endswith("RESULT: names 28 of 28 names found; statement checks 17 ok, 0 failed") and "FAIL" not in dc_post and "MISSING" not in dc_post)
patch = text(W / "tmp" / "r112-patch-write.out")
check("the patch wrote once with 6 counted edits", patch.count("ok   ") == 6 and patch.rstrip().endswith("RESULT: 6 edits written") and patch.count("     written ") == 2)
check("model calls: none before, none after", "model calls after: 0" in text(W / "logs" / "AD-60s-model-before.txt") and "model calls after: 0" in text(W / "logs" / "AD-60s-model-after.txt") and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0})
auto = text(W / "logs" / "AD-60s-automation.log")
check("automation check IDENTICAL at the lock minute", "IDENTICAL" in auto and F["app"]["app"]["checked"] == LOCKHM[:5], F["app"])
check("runtime lock check APPROVED", "RESULT: APPROVED" in text(W / "tmp" / "r112-fpcheck.out"))
spans = text(W / "tmp" / "r112-doc-spans.out")
check("the differences read span by span: 3 hunks, 29 spans, equal to the rehearsal copy", spans.count("=== hunk ") == 3 and spans.count("\n  before: ") == 29 == F["patch"]["diff_spans"] and spans == text(W / "tmp" / "r112-rehearsal-impl-spans.out") + text(W / "tmp" / "r112-rehearsal-pr9-spans.out"))

# --- ledger ---------------------------------------------------------------------------------------------------------------------------------------------
labels6 = ["Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"]
values = [int(row(L, f"| {label} |")[0].split("|")[2]) for label in labels6]
check("counters 112 / 110 / 2 / 27 / 5 / 13", values == [112, 110, 2, 27, 5, 13] == F["counters_after"] and [int(row(LP, f"| {label} |")[0].split("|")[2]) for label in labels6] == F["counters_before"] == [111, 109, 2, 27, 4, 12], values)
items = [r for r in L.split("\n") if re.match(r"\| (?:AD|XD)-\d+[a-z]? \| ", r)]
done = sum(1 for r in items if r.rstrip().endswith("| DONE |"))
check("62 item rows, 24 DONE", len(items) == 62 and done == 24 == F["items"]["done"], (len(items), done))
item = row(L, "| AD-60 |")
check("item row records the status line and what is left (closing at L3), IN_PROGRESS", len(item) == 1 and item[0].endswith(f"26 khẳng định đạt); dòng MKT-14 ở `{IMPL}` và `{PR9}` ở `{CODE}` (lượt {AT} ngày 15/12/2026: 28/28 tên đối chiếu với mã bằng script, 17 khẳng định đạt); còn đóng L3 | IN_PROGRESS |"), item[0][-160:] if item else None)
check("item row: the mutation counts of parts two and three follow the logs", len(item) == 1 and "migration v3, 4 hàm phép thử, 4/6 đột biến ở lượt 94 rồi 6/6 ở lượt 95, `08940d2`" in item[0] and "migration v4, 4 hàm phép thử, 4/4 đột biến riêng của phần ba (lần chạy của lượt 95 gồm sáu: bốn của phần ba, hai của phần hai chạy lại), `2d4fb97`" in item[0] and "6/6 đột biến, `2d4fb97`" not in item[0])
prev = row(L, "| Lượt trước |")
PREV_OK = (len(prev) == 1 and prev[0].startswith(f"| Lượt trước | Lượt định kỳ 2026-12-15, {LOCKHM} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Dòng MKT-14 của `{IMPL}` và `{PR9}` cập nhật ở `{CODE}` theo mã đã có:")
           and "28/28 tên có trong mã, 17 khẳng định đạt, 0 lỗi; `doc_shape_check.py` đạt. Không đổi mã, không chạy test (cây mã bằng cây của sàn `4161326`)." in prev[0]
           and f"({F['lines']} dòng bọc), tác tử trả lời trước khi lấy khóa {BEFORE} phút; Mười nhận xét của bản đọc kiểm bằng lệnh: một đúng và đã sửa" in prev[0] and prev[0].rstrip().endswith("lượt thứ hai mươi bốn liên tiếp |"))
check("«Lượt trước»: the documentation run with its checks, the reader and the remarks", PREV_OK, prev[0][:100] if prev else None)
lich = row(L, "| Lịch |")
check(f"«Lịch»: check at {LOCKHM[:5]}, active at runs 111 and 112, opened {GAP} minutes after run 111 released", len(lich) == 1 and f"(lần kiểm gần nhất 15/12/2026 lúc {LOCKHM[:5]})" in lich[0]
      and f"`active` ở đầu lượt 111 và lượt 112 (lượt 112 mở lúc {LOCKHM[:5]}, {GAP} phút sau khi lượt 111 nhả khóa lúc {F['prev_release']}), lượt thứ hai mươi bốn liên tiếp" in lich[0]
      and "Một trăm mười hai lượt định kỳ có khóa tính đến lượt này; trong đó một trăm mười lượt có tiến triển" in lich[0] and "lần thứ 14 mở ở đầu lượt 115 " in lich[0], (GAP, F["gap"]))
check("floor row, «Kiểm thử» and «Lab» row unchanged (no suite and no lab run)", row(L, "| Sàn test |") == row(LP, "| Sàn test |") and row(L, "| Kiểm thử |") == row(LP, "| Kiểm thử |") and row(L, "| Lab |") == row(LP, "| Lab |"))
hd, vk = row(L, "| Hạng mục đang làm |"), row(L, "| Việc kế |")
HD_NEW = ["migration v3, 4 hàm phép thử, 4/6 đột biến ở lượt 94 rồi 6/6 ở lượt 95 nhờ phép thử chèn đối thủ assert câu chữ) ở `08940d2`", "migration v4, 4 hàm phép thử, 4/4 đột biến riêng của phần ba; lần chạy của lượt 95 gồm sáu, trong đó hai của phần hai chạy lại) ở `2d4fb97`",
          f"dòng MKT-14 ở `{IMPL}` và `{PR9}` ở `{CODE}` từ lượt {AT} ngày 15/12/2026; còn đóng ở mức L3 trong lab.", "Việc kế: lượt 113 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab, chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ;",
          "lượt kế nữa: AD-59 theo review 8 lần thứ 12 (lần thứ 14 mở ở đầu lượt 115)."]
check("«Hạng mục đang làm»: the status line recorded, run 113 closes at L3, mutation counts made exact", len(hd) == 1 and all(s in hd[0] for s in HD_NEW) and "còn cập nhật dòng MKT-14" not in hd[0], [s[:40] for s in HD_NEW if len(hd) == 1 and s not in hd[0]])
VK_NEW = ["Việc kế: lượt 113 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ; tài liệu module ở `2932153`, đã nói lối rút lại; dòng MKT-14 ở hai tệp trạng thái ở `" + CODE + ";",
          "sau đó AD-59 theo review 8 lần thứ 12;", "`$W/tmp/r112.py` cho lượt cập nhật dòng trạng thái của một hạng mục đang làm (chỉ tài liệu, không chạy test),"]
VK_NEW[0] = VK_NEW[0][:VK_NEW[0].rindex(";")] + "`;"  # the code is closed by a backtick before the semicolon
check("«Việc kế»: run 113 closes AD-60 at L3, then AD-59; the closing model noted", len(vk) == 1 and all(s in vk[0] for s in VK_NEW) and "cập nhật dòng MKT-14 ở hai tệp trạng thái (tài liệu module" not in vk[0], [s[:40] for s in VK_NEW if len(vk) == 1 and s not in vk[0]])
kep = row(L, "| Kế tiếp |")
check("«Kế tiếp» ends with run 112", len(kep) == 1 and kep[0].rstrip().endswith(f"; Lượt 112 ({AT}): dòng MKT-14 của `{IMPL}` và `{PR9}` (`{CODE}`; 28/28 tên đối chiếu với mã bằng script, 17 khẳng định đạt), không đổi mã, không chạy test |"), kep[0][-120:] if kep else None)
cp = [line for line in L.split("\n") if line.startswith("**Checkpoint cho lượt kế")]
CP_NEW = [f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 15/12/2026).** ", f"Việc ưu tiên: lượt 113 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `2932153` (đã nói lối rút lại, từ lượt 111); dòng MKT-14 ở hai tệp trạng thái ở `{CODE}` (từ lượt 112);",
         ") và đóng `AD-60` ở mức L3 trong lab, chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab (quyết định của lượt 100", "`$W/tmp/r112.py` cho lượt cập nhật dòng trạng thái của một hạng mục đang làm (chỉ tài liệu, không chạy test),",
         f"Bắt đầu bằng: lượt đóng `AD-60` ở mức L3 trong lab (mẫu `$W/tmp/r79.py`, `r86.py`:", "sửa câu «`AD-60` chưa đóng» của `docs/INFLUENCE-OPERATIONS.md` và dòng MKT-14 của hai tệp trạng thái trong cùng lượt đóng;",
         "`active` ở đầu lượt 111 và lượt 112 (sau chuỗi", "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 113,", "Lần review 8 kế (lần thứ 14) ở đầu lượt 115"]
CP_GONE = ["Việc ưu tiên: lượt 112 lấy khóa", "và cập nhật dòng MKT-14 ở", "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 112,"]
check("checkpoint: run 113 closes AD-60 at L3, the status line recorded as done, the schedule rows moved", len(cp) == 1 and all(s in cp[0] for s in CP_NEW) and not any(s in cp[0] for s in CP_GONE), [s[:40] for s in CP_NEW if len(cp) == 1 and s not in cp[0]] + [s for s in CP_GONE if len(cp) == 1 and s in cp[0]])
TAIL = {"10": [f"Tiến độ lượt {AT} ngày 15/12/2026 (`{CODE}`): dòng MKT-14 ở", "Chưa làm: đóng L3. |"], "11": [f"Lượt 112: không chạy test (không đổi mã, không đổi phép thử; không phép thử nào đọc nội dung hai tệp trạng thái",
            "28/28 tên đối chiếu với mã, 17 khẳng định đạt, 0 lỗi; `doc_shape_check.py` đạt trên hai tệp đã sửa. |"], "14": [f"Thêm lượt 112: hai tệp trạng thái `{IMPL}` và `{PR9}` (`{CODE}`);", "`r112_patch_status.py` (6 điểm sửa, mỗi mỏ neo khớp đúng một lần), `r112_doccheck.py`. |"],
       "15": [f"Bàn giao từ lượt 112: dòng MKT-14 của hai tệp trạng thái đã ghi ở `{CODE}`. Lượt 113 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab", "chưa có API liệt kê nhân viên của tenant cho editor. |"]}
for n, needles in TAIL.items():
    new, old = field(L, n), field(LP, n)
    appended = new[len(old) - 1:] if new.startswith(old[:-1]) and new.endswith("|") else ""
    check(f"field {n} is the field of run 111 with the text of run 112 appended", len(new) > len(old) and new.startswith(old[:-1]) and new.endswith("|") and all(s in appended for s in needles), new[-100:])
g10, g11 = len(field(L, 10)) - len(field(LP, 10)), len(field(L, 11)) - len(field(LP, 11))
check(f"caps: field 10 grew {g10} (<= 700), field 11 grew {g11} (<= 500), as in the facts", g10 == F["grown"]["10"] and g11 == F["grown"]["11"] and g10 <= 700 and g11 <= 500, (g10, g11))
check("the other eleven fields of the sheet are unchanged", all(field(L, n) == field(LP, n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13)))
guard = text(E / "guard-112.log")
check("guard of run 112: six protected sections identical, token scan of the diff clean", "protected ledger sections identical to HEAD: 6" in guard and "token and secret scan of the diff: clean" in guard and "counters [112, 110, 2, 27, 5, 13] | items 62 | DONE 24" in guard)

# --- archive and lessons -----------------------------------------------------------------------------------------------------------------------------
j = [line for line in A.split("\n") if line.startswith(f"| 2026-12-15, {LOCKHM} đến {AT} | AD-60 |")]
JT_OK = (len(j) == 1 and j[0].startswith(f"| 2026-12-15, {LOCKHM} đến {AT} | AD-60 | Dòng MKT-14 của hai tệp trạng thái cập nhật ở `{CODE}` theo mã đã có, ở mức đúng:")
         and "28/28 tên có trong mã, 17 khẳng định đạt, 0 lỗi; `doc_shape_check.py`: 77 và 124 dòng bảng, 0 dòng hở" in j[0]
         and f"({F['lines']} dòng bọc; tác tử trả lời {BEFORE} phút trước khi lấy khóa, {F['agent']['agent_tokens']} token)" in j[0] and f"lời gọi định kỳ đến lúc {F['prompt_at']}, lấy khóa lúc {LOCKHM}" in j[0]
         and f"({GAP} phút sau khi lượt 111 nhả khóa)" in j[0] and "Không đổi mã, không chạy test, không gọi mô hình" in j[0])
check("journal: one row of run 112 with the change, the method, the checks, the reader and the schedule", JT_OK, (len(j), j[0][-80:] if j else None))
check("journal: ends with the next run; six cells as its header (Lượt, Hạng mục, Kết quả, Commit, Test, Việc kế); the floor quoted as measured by run 110", len(j) == 1 and j[0].rstrip().endswith("| Lượt 113: đóng `AD-60` ở mức L3 trong lab |") and j[0].count(" | ") == 5 and "đo ở lượt 110)" in j[0], j[0].count(" | ") if j else None)
m = [line for line in A.split("\n") if line.startswith(f"| Dòng MKT-14 của `{IMPL}` và `{PR9}`, cây `{CODE}`, lượt {AT} ngày 15/12/2026;")]
check("archive: the measurement row of the status line, once (28/28 names, 17 checks, 77 and 124 table rows)", len(m) == 1 and "17 khẳng định kiểm bằng lệnh đạt, 0 lỗi" in m[0] and "77 và 124 dòng bảng, 0 dòng hở |" in m[0], len(m))
check("archive without the two new rows is the archive of run 111", len(j) == 1 and len(m) == 1 and [line for line in A.split("\n") if line not in (j[0], m[0])] == AP.split("\n") and len(A.split("\n")) == len(AP.split("\n")) + 2)
les = [line for line in S.split("\n") if line.startswith("160. ")]
check("lessons: one new lesson 160, no 161, the rest as before", len(les) == 1 and les[0].startswith("160. Khi ghi dòng trạng thái của một hạng mục đang làm") and les[0].rstrip().endswith("Lượt 112.") and not any(line.startswith("161. ") for line in S.split("\n")) and S.replace(les[0] + "\n", "").replace(les[0], "") == SP, len(les))

# --- reader and release -------------------------------------------------------------------------------------------------------------------------------
report = text(W / "tmp" / "r112-ledger-read.txt")
meta = json.loads(Path(F["agent_meta"]).read_text(encoding="utf-8"))
check("reader report starts with the 516 wrapped lines, tokens and tool uses as in the facts", report.startswith(f"LINES READ: {F['lines']}") and F["lines"] == 516 and (meta["totalTokens"], meta["totalToolUseCount"]) == (F["agent"]["agent_tokens"], F["agent"]["agent_tool_uses"]), report[:20])
REL = text(W / "logs" / "AD-60s-release.log")
check("release: own token, lock none, backup equal to HEAD", f"nhả khóa lúc {labels['RELEASE']}" in REL and "run lock: none" in REL and "trùng khít: yes" in REL and "token của lượt này khớp token trong tệp khóa: yes" in REL and not (W / "lab" / "RUN.lock").exists() and labels["STARTED"] == LOCKHM[:5] and labels["AT"] == AT)
scan = text(E / "token-scan-112.txt") if (E / "token-scan-112.txt").exists() else ""
check("token scan clean: one holder, the run-begin record", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60s-run-begin.out']" in scan)

failed = [name for name, ok in results if not ok]
line = f"RESULT: spotcheck-112: {len(results) - len(failed)} ok, {len(failed)} failed"
print(line)
OUT.write_text("\n".join(f"{'ok  ' if ok else 'FAIL'} {name}" for name, ok in results) + "\n" + line + "\n", encoding="utf-8", newline="\n")
sys.exit(0 if not failed else 1)
