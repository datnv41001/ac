"""Run 106, read-only: spot check the committed records of this run against HEAD~1, HEAD~2, the logs and the evidence files.
Prints every failed check with the facts behind it; never prints the run token. Writes «RESULT: spotcheck-106: N ok, M failed».
Usage: r106_spotcheck.py <repo> <W>"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LED, ARC, LES = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
E = W / "evidence" / "AD-60"
DUP = "dựng giao diện phần bốn dựng giao diện phần bốn"
ok, bad = [], []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def rows(text):
    return text.replace("\r\n", "\n").split("\n")


def one(rs, prefix):
    hits = [r for r in rs if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def check(name, condition, facts=""):
    (ok if condition else bad).append(name)
    if not condition:
        print("FAILED:", name, "|", str(facts)[:600])


head_led, prev_led, prev2_led = (rows(git("show", f"{rev}:{LED}")) for rev in ("HEAD", "HEAD~1", "HEAD~2"))
head_arc, prev_arc = rows(git("show", f"HEAD:{ARC}")), rows(git("show", f"HEAD~1:{ARC}"))
head_les, prev_les = rows(git("show", f"HEAD:{LES}")), rows(git("show", f"HEAD~1:{LES}"))
CODE = "0a26104"
# --- Git, lock, backup, guard -------------------------------------------------------------------------------------------------------------
check("head subject", git("log", "-1", "--format=%s").startswith("AD-60 run 106 records"))
check("HEAD~1 is the item commit, HEAD~2 the records of run 105", (git("rev-parse", "--short", "HEAD~1").strip(), git("rev-parse", "--short", "HEAD~2").strip()) == (CODE, "fbe74e9"))
check("records commit touches the three record files only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == sorted([LED, ARC, LES]), git("show", "--name-only", "--format=", "HEAD"))
check("tree clean", not git("status", "--porcelain").strip())
check("no lock file", not (W / "lab" / "RUN.lock").exists())
release = (W / "logs" / "AD-60m-release.log").read_text(encoding="utf-8")
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release)
check("release log: own token, run-end, exit 0, no lock after", bool(rel) and "mã thoát 0; công cụ trả: run lock released" in release and "run-status sau đó: run lock: none" in release, release[-400:])
check("backup HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
guard = (E / "guard-106.log").read_text(encoding="utf-8")
check("guard log holds the counters of this run and a clean diff scan", "counters [106, 104, 2, 27, 7, 7] | items 62 | DONE 24" in guard and "token and secret scan of the diff: clean" in guard
      and "protected ledger sections identical to HEAD: 6" in guard, guard[-300:])
# --- section 0 --------------------------------------------------------------------------------------------------------------------------------
labels_ = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
           "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
before = [int(one(prev_led, f"| {n} |").split("|")[2]) for n in labels_]
after = [int(one(head_led, f"| {n} |").split("|")[2]) for n in labels_]
check("counters equal the previous ones plus 1, 1, 0, 0, 1, 1", before == [105, 103, 2, 27, 6, 6] and after == [106, 104, 2, 27, 7, 7], (before, after))
for n in labels_:
    check(f"note cell unchanged: {n}", one(prev_led, f"| {n} |").split("|")[3:] == one(head_led, f"| {n} |").split("|")[3:])
facts = json.loads((E / "closing-facts-106.json").read_text(encoding="utf-8"))
check("closing facts agree with the counters and the floor", facts["counters_after"] == after and facts["floor"] == [1234, 759, 475, 43], (facts["counters_after"], facts["floor"]))
suite = (W / "logs" / "AD-60m-default.log").read_text(encoding="utf-8").split("\n")
verdict = [line for line in suite if re.search(r"\d+ passed", line) and " in " in line][-1]
sv = {w: int(re.search(rf"(\d+) {w}", verdict).group(1)) for w in ("passed", "skipped")}
check("suite log: clean tree of the item commit, exit 0, 759 passed, 475 skipped, 43 subtests", suite[0].startswith("tree 0a26104 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
      and "pytest exit=0" in suite and sv == {"passed": 759, "skipped": 475} and "43 subtests passed" in verdict and suite[-1] == "" and suite[-2].startswith("suite end "), (suite[0][:60], verdict))
end_hour = re.search(r"^suite end (\d\d:\d\d):\d\d$", suite[-2]).group(1)
secs = re.search(r" in ([\d.]+)s", verdict).group(1).replace(".", ",")
floor_h, floor_p = one(head_led, "| Sàn test |"), one(prev_led, "| Sàn test |")
opening = "Mặc định (SQLite): chạy lại ở lượt "
old_tail = floor_p[floor_p.index(opening) + len(opening):]
check("floor row: the earlier head is kept whole behind the «Trước đó» link", floor_h.endswith("Trước đó, lượt " + old_tail) and floor_h.count("Trước đó, lượt 04:52 ngày 15/12/2026 trên cây sạch `e7c2ee0` (giao diện phần bốn") == 1, floor_h[:520])
new_head = re.match(r"^\| Sàn test \| Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): 1234 phép thử thu thập, 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt \(([\d,]+) s\); sàn không đổi số\. Trước đó, lượt ", floor_h)  # the shortest parenthetical: the head of this run, not a later one
check("floor head names the real end time of the suite, the item commit and the measured seconds",
      bool(new_head) and new_head.group(1) == end_hour and (new_head.group(3), new_head.group(5)) == (CODE, secs) and "giao diện phần năm của AD-60" in new_head.group(4), new_head and new_head.groups())
kt_h, kt_p = one(head_led, "| Kiểm thử |"), one(prev_led, "| Kiểm thử |")
kept = " lượt 03:31 ngày 15/12/2026 trên cây `6dac3ab`: sàn mới sau khi sửa gốc;"
check("«Kiểm thử»: new nearest-floor pointer, the rest of the row unchanged",
      kt_h.startswith(f"| Kiểm thử | Mặc định 1234 phép thử trên SQLite: 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lần đạt sàn gần nhất: lượt {end_hour} ngày 15/12/2026, cây `{CODE}`, sàn không đổi số; lượt 04:52 ngày 15/12/2026 trên cây `e7c2ee0`: sàn không đổi số;")
      and kt_h[kt_h.index(kept):] == kt_p[kt_p.index(kept):], kt_h[:360])
check("doubled phrase stays away, «đang làm … đang làm» removed", sum(r.count(DUP) for r in head_led) == 0 and one(head_led, "| Hạng mục đang làm |").startswith("| Hạng mục đang làm | `AD-60` (IN_PROGRESS;")
      and "đang làm (IN_PROGRESS" not in one(head_led, "| Hạng mục đang làm |"), one(head_led, "| Hạng mục đang làm |")[:60])
lock = (W / "logs" / "AD-60m-lock.txt").read_text(encoding="utf-8")
started = re.search(r"^started=2026-12-15T05:32:(\d\d)$", lock, re.M)
prev_rel = re.search(r"nhả khóa lúc 04:55:(\d\d)", (W / "logs" / "AD-60l-release.log").read_text(encoding="utf-8"))
gap = (5 * 3600 + 32 * 60 + int(started.group(1)) - (4 * 3600 + 55 * 60 + int(prev_rel.group(1)))) // 60
lich_h, lich_p = one(head_led, "| Lịch |"), one(prev_led, "| Lịch |")
auto = W / "logs" / "AD-60m-automation.log"
checked = datetime.datetime.fromtimestamp(auto.stat().st_mtime).strftime("%d/%m/%Y lúc %H:%M")
active = f"ở đầu lượt 105 và lượt 106 (lượt 106 mở lúc 05:32, {gap} phút sau khi lượt 105 nhả khóa lúc 04:55:{prev_rel.group(1)}), lượt thứ mười tám liên tiếp"
check("«Lịch»: automation check time, active runs and the gap measured from the lock copy and the release log of run 105",
      f"(lần kiểm gần nhất {checked})" in lich_h and active in lich_h and "Một trăm sáu lượt định kỳ có khóa tính đến lượt này; trong đó một trăm bốn lượt có tiến triển" in lich_h, (checked, active))
cut = "review 8 gần nhất ở đầu lượt"
check("«Lịch»: review and ra-32 schedule unchanged", lich_h[lich_h.index(cut):] == lich_p[lich_p.index(cut):])
prev_h = one(head_led, "| Lượt trước |")
at = re.search(r"đến (\d\d:\d\d): `AD-60` \(IN_PROGRESS\)", prev_h)
check("«Lượt trước»: run 106 with the decision, the floor numbers and the eighteenth active run",
      prev_h.startswith("| Lượt trước | Lượt định kỳ 2026-12-15, 05:32 đến ") and bool(at) and "Quyết câu hỏi thiết kế còn nợ: một kết quả đo đã khai không sửa mà rút lại rồi khai lại" in prev_h
      and "1234 thu thập, 759 đạt, 475 bỏ qua, 0 lỗi, 43 subtest đạt; sàn không đổi số" in prev_h and prev_h.endswith("lượt thứ mười tám liên tiếp. |"), prev_h[-160:])
hd_h, hd_p = one(head_led, "| Hạng mục đang làm |"), one(prev_led, "| Hạng mục đang làm |")
kept_head = hd_p[hd_p.index("(IN_PROGRESS; "):hd_p.index("giao diện phần một (ứng viên)")]
check("«Hạng mục đang làm»: part five named, what is left named, next run 107 after the review",
      f"phần năm (đo lường) ở `{CODE}` từ lượt {at.group(1)} ngày 15/12/2026; còn mã của lối rút lại, nút «Rút lại» của trang, tài liệu" in hd_h
      and "Việc kế: lượt 107 mở bằng review 8 lần thứ 13 rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có" in hd_h
      and "câu hỏi số khai sai đã quyết ở lượt 106 (lưu trữ phần B: rút lại rồi khai lại)" in hd_h
      and hd_h[:hd_h.index("giao diện phần một (ứng viên)")] == "| Hạng mục đang làm | `AD-60` " + kept_head,
      (f"phần năm (đo lường) ở `{CODE}` từ lượt {at.group(1)} ngày 15/12/2026; còn mã lối rút lại" in hd_h, hd_h[:60]))
vk_h = one(head_led, "| Việc kế |")
check("«Việc kế»: run 107 writes the module doc, run 108 the withdrawal code, the five page commits in order",
      "Việc kế: lượt 107 mở bằng review 8 lần thứ 13 rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có (mã của năm phần: phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`; giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4`, phần bốn ở `e7c2ee0`, phần năm ở `0a26104`" in vk_h
      and "lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence) cùng nút «Rút lại» của trang; sau đó đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ)" in vk_h)
ke_h, ke_p = one(head_led, "| Kế tiếp |"), one(prev_led, "| Kế tiếp |")
entry = ke_h[ke_h.index("; Lượt 106 ("):]
check("«Kế tiếp»: one entry added at the end, the rest unchanged", ke_h.endswith(entry) and ke_h[:ke_h.index("; Lượt 106 (")] == ke_p[:-2] and ke_p.endswith(" |")
      and entry.startswith(f"; Lượt 106 ({at.group(1)}): quyết câu hỏi số khai sai (rút lại rồi khai lại; lưu trữ phần B, yêu cầu ở trường 8 trước mã), giao diện phần năm (đo lường) của AD-60 (`0a26104`)") and entry.endswith("sàn không đổi số |"), entry[:120])
cp_h, cp_p = one(head_led, "**Checkpoint cho lượt kế"), one(prev_led, "**Checkpoint cho lượt kế")
check("checkpoint: write time, run 107 after the review, the model of this run, the decided question and the automation check",
      cp_h.startswith(f"**Checkpoint cho lượt kế (ghi lúc {at.group(1)} ngày 15/12/2026).** Việc ưu tiên: lượt 107 mở bằng review 8 lần thứ 13 (viết theo số của script;")
      and "phần năm ở `0a26104`) và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md` cho năm phần đã có;" in cp_h
      and "`$W/tmp/r106.py` cho lượt quyết một câu hỏi thiết kế" in cp_h and "route `PUT …/outcomes/<id>/withdraw`" in cp_h
      and "Câu hỏi thiết kế đã quyết ở lượt 106 (lưu trữ phần B): một kết quả đã khai không sửa mà rút lại rồi khai lại;" in cp_h
      and "`active` ở đầu lượt 105 và lượt 106 (sau chuỗi" in cp_h and "ở đầu lượt 107, không tự tạo lịch mới." in cp_h
      and "câu hỏi thiết kế còn nợ: chưa có đường sửa" not in cp_h and "Lần review 8 kế (lần thứ 13) ở đầu lượt 107" in cp_h and "lần thứ tư) ở đầu lượt 131" in cp_h)
# --- section 7, the sheet, section 11 -----------------------------------------------------------------------------------------------------
r60_h, r60_p = one(head_led, "| AD-60 |"), one(prev_led, "| AD-60 |")
check("section 7: the AD-60 row gains part five at its end and stays IN_PROGRESS",
      r60_h.endswith(f"phần năm ở `{CODE}` (lượt {at.group(1)} ngày 15/12/2026: khối đo lường kết quả trong panel thực thi, năm hành trình Chromium 5 đạt); còn mã lối rút lại và nút «Rút lại», tài liệu và đóng L3 | IN_PROGRESS |")
      and r60_h.startswith(r60_p[:len(r60_p) - len("; còn giao diện phần năm, tài liệu và đóng L3 | IN_PROGRESS |")]))
risk_h = [r for r in head_led if r.startswith("| MKT-14 ở sandbox (AD-09")]
check("section 11: the MKT-14 risk row names the five page commits", len(risk_h) == 1 and "giao diện phần một đến phần năm của trang `#/influence` ở `152d649`, `1843293`, `68762f4`, `e7c2ee0` và `0a26104` (trang đọc cả năm phần đã có mã)" in risk_h[0])


def fields(rs):
    h = rs.index(one(rs, "### AD-60 · "))
    e = next(i for i in range(h + 1, len(rs)) if rs[i].startswith("## 9."))
    out = {re.match(r"^\| (\d+)\. ", rs[i]).group(1): rs[i] for i in range(h, e) if re.match(r"^\| \d+\. ", rs[i])}
    return out, [rs[i] for i in range(h, e) if not re.match(r"^\| \d+\. ", rs[i])]


fh, around_h = fields(head_led)
fp, around_p = fields(prev_led)
grown = {n: len(fh[n]) - len(fp[n]) for n in fh}
check("sheet: fifteen fields, only 6, 8, 10, 11, 14 and 15 grow, each by a suffix",
      sorted(fh, key=int) == [str(n) for n in range(1, 16)] and [n for n in fh if fh[n] != fp[n]] == ["6", "8", "10", "11", "14", "15"]
      and all(fh[n].startswith(fp[n][:-1].rstrip() + " ") and fh[n].endswith(" |") for n in ("6", "8", "10", "11", "14", "15")), grown)
check("sheet: growth under the caps of review 12 and equal to the closing facts", grown["10"] <= 700 and grown["11"] <= 500 and grown == facts["grown"], (grown, facts["grown"]))
check("sheet: heading and the lines between the fields unchanged", around_h == around_p)
check("sheet field 8 holds the withdrawal requirement before any code",
      "Thêm ở lượt 106, trước khi viết mã: nhân viên rút lại một kết quả đang `declared` theo phiên bản đã đọc, kèm lý do dài 1 đến 240 ký tự; trạng thái thành `withdrawn`; kết quả đã rút lại không vào tổng «đã đối soát» lẫn «đã khai» nhưng vẫn đọc được" in fh["8"] and fp["8"].endswith("hạn mang múi giờ rõ. |"))
check("sheet field 15 hands over to run 107 (review, then the module doc) and run 108 (the withdrawal code)",
      "Bàn giao từ lượt 106: lượt 107 mở bằng review 8 lần thứ 13 rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md`" in fh["15"] and "lượt 108: mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8) rồi nút «Rút lại» của trang" in fh["15"])
check("sheet field 10 still ends with what is left to do", fh["10"].endswith("Chưa làm: mã của lối rút lại một kết quả đã khai và nút «Rút lại» của trang, tài liệu module và đóng L3. |"))
# --- archive and lessons -------------------------------------------------------------------------------------------------------------------
added = [r for r in head_arc if r not in set(prev_arc)]
check("archive: four lines added, none removed, the order of the others kept", len(added) == 4 and len(head_arc) == len(prev_arc) + 4 and [r for r in head_arc if r not in set(added)] == prev_arc, [r[:70] for r in added])
journal = [r for r in added if r.startswith("| 2026-12-15, 05:32 đến ")]
decision = [r for r in added if r.startswith("| 15/12/2026 | AD-60: xử lý một kết quả đo đã khai")]
measures = [r for r in added if not r.startswith("| ") or (not r.startswith("| 2026-12-15, 05:32 đến ") and not r.startswith("| 15/12/2026 | AD-60:"))]
check("archive: one decision row and one journal row of six cells, two measure rows of two",
      len(decision) == 1 and len(journal) == 1 and len(measures) == 2 and all(len(r.strip().strip("|").split("|")) == 6 for r in journal + decision)
      and all(len(r.strip().strip("|").split("|")) == 2 for r in measures) and journal[0].endswith("| Lượt 107: review 8 lần thứ 13 rồi tài liệu module của năm phần |")
      and decision[0].endswith("| Vòng tự động (quyết định kỹ thuật ở lượt 106, phiếu ghi trước mã; mã ở lượt sau) |"), [r[:80] for r in added])
ji = next(i for i, r in enumerate(head_arc) if r == journal[0])
di = next(i for i, r in enumerate(head_arc) if r == decision[0])
check("archive: the journal row sits under the run table, the decision row under the decision table",
      head_arc[ji - 1] == "|---|---|---|---|---|---|" and head_arc[di - 1] == "|---|---|---|---|---|---|" and head_arc[di - 2] == "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", (head_arc[ji - 1], head_arc[di - 2:di]))
for m in measures:
    mi = head_arc.index(m)
    check(f"archive: measure row under the measure table ({m[:44]}…)", head_arc[mi - 1] == "|---|---|" or (head_arc[mi - 1].startswith("| ") and head_arc[mi - 2] == "|---|---|"), head_arc[mi - 1][:60])
obs = json.loads((E / "screens-106" / "browser-observations-outcomes.json").read_text(encoding="utf-8"))["steps"]
jm = [r for r in measures if "Hành trình Chromium của giao diện phần năm" in r]
check("archive: the journey measure row carries the timing of the JSON and the verdicts of the logs",
      len(jm) == 1 and f"nhấn-đến-thẻ ghi kết quả {obs['add_outcome_to_card_ms']} ms, đối soát {obs['reconcile_to_card_ms']} ms, đối soát bị từ chối {obs['stale_reconcile_to_card_ms']} ms" in jm[0]
      and "một hành trình đỏ trên trang cũ (1 lỗi, 12,69 s)" in jm[0] and "xanh trên trang mới (1 đạt, 14,23 s)" in jm[0] and "cả năm hành trình của tệp: 5 đạt (64,88 s)" in jm[0] and "hành trình brief: 1 đạt (16,90 s)" in jm[0]
      and f"{len(list((E / 'screens-106').glob('*.png')))} ảnh" in jm[0], jm and jm[0][-330:])
sm = [r for r in measures if "Bộ mặc định trên SQLite" in r]
check("archive: the suite measure row carries the floor and the end time", len(sm) == 1 and f"xong lúc {end_hour} ngày 15/12/2026 | 1234 phép thử thu thập, 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt ({secs} s); sàn không đổi số |" in sm[0], sm)
num = lambda rs: [r for r in rs if re.match(r"^\d+\. ", r)]  # noqa: E731
check("lessons: one lesson added, numbered 154, the others unchanged", len(num(head_les)) == 154 and len(num(prev_les)) == 153 and num(head_les)[:-1] == num(prev_les)
      and num(head_les)[-1].startswith("154. Trước khi quyết cách sửa một bản ghi") and num(head_les)[-1].endswith("Lượt 106."))
scan = (E / "token-scan-106.txt").read_text(encoding="utf-8")
check("token scan of the evidence tree clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60m-run-begin.out']" in scan, scan[-160:])
result = f"RESULT: spotcheck-106: {len(ok)} ok, {len(bad)} failed"
out = "\n".join([result, "ok: " + "; ".join(ok)] + (["failed: " + "; ".join(bad)] if bad else [])) + "\n"
(E / "spotcheck-106.txt").write_text(out, encoding="utf-8", newline="\n")
print(result)
sys.exit(1 if bad else 0)
