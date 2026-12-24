"""Run 105, read-only: spot check the committed records of this run against HEAD~1, HEAD~2, the logs and the evidence files.
Prints every failed check with the facts behind it; never prints the run token. Writes «RESULT: spotcheck-105: N ok, M failed».
Usage: r105_spotcheck.py <repo> <W>"""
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


def check(name, condition, facts=""):
    (ok if condition else bad).append(name)
    if not condition:
        print("FAILED:", name, "|", str(facts)[:600])


head_led, prev_led, prev2_led = (rows(git("show", f"{rev}:{LED}")) for rev in ("HEAD", "HEAD~1", "HEAD~2"))
head_arc, prev_arc = rows(git("show", f"HEAD:{ARC}")), rows(git("show", f"HEAD~1:{ARC}"))
head_les, prev_les = rows(git("show", f"HEAD:{LES}")), rows(git("show", f"HEAD~1:{LES}"))


def one(rs, prefix):
    hits = [r for r in rs if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


# --- Git, lock, backup, guard -------------------------------------------------------------------------------------------------------------
check("head subject", git("log", "-1", "--format=%s").startswith("AD-60 run 105 records"))
check("HEAD~1 is the item commit, HEAD~2 the records of run 104", (git("rev-parse", "--short", "HEAD~1").strip(), git("rev-parse", "--short", "HEAD~2").strip()) == ("e7c2ee0", "37be710"),
      (git("rev-parse", "--short", "HEAD~1").strip(), git("rev-parse", "--short", "HEAD~2").strip()))
check("records commit touches the three record files only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == sorted([LED, ARC, LES]), git("show", "--name-only", "--format=", "HEAD"))
check("tree clean", not git("status", "--porcelain").strip(), git("status", "--porcelain")[:200])
check("no lock file", not (W / "lab" / "RUN.lock").exists())
release = (W / "logs" / "AD-60l-release.log").read_text(encoding="utf-8")
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release)
check("release log: own token, run-end, exit 0, no lock after", bool(rel) and "mã thoát 0; công cụ trả: run lock released" in release and "run-status sau đó: run lock: none" in release, release[-400:])
check("backup HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
guard = (E / "guard-105.log").read_text(encoding="utf-8")
check("guard log holds the counters of this run and a clean diff scan", "counters [105, 103, 2, 27, 6, 6] | items 62 | DONE 24" in guard and "token and secret scan of the diff: clean" in guard
      and "protected ledger sections identical to HEAD: 6" in guard, guard[-300:])
# --- section 0 --------------------------------------------------------------------------------------------------------------------------------
labels_ = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
           "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
before = [int(one(prev_led, f"| {n} |").split("|")[2]) for n in labels_]
after = [int(one(head_led, f"| {n} |").split("|")[2]) for n in labels_]
check("counters equal the previous ones plus 1, 1, 0, 0, 1, 1", before == [104, 102, 2, 27, 5, 5] and after == [105, 103, 2, 27, 6, 6], (before, after))
for n in labels_:
    check(f"note cell unchanged: {n}", one(prev_led, f"| {n} |").split("|")[3:] == one(head_led, f"| {n} |").split("|")[3:])
facts = json.loads((E / "closing-facts-105.json").read_text(encoding="utf-8"))
check("closing facts agree with the counters and the floor", facts["counters_after"] == after and facts["floor"] == [1234, 759, 475, 43], (facts["counters_after"], facts["floor"]))
suite = (W / "logs" / "AD-60l-default.log").read_text(encoding="utf-8").split("\n")
verdict = [line for line in suite if re.search(r"\d+ passed", line) and " in " in line][-1]
sv = {w: int(re.search(rf"(\d+) {w}", verdict).group(1)) for w in ("passed", "skipped")}
check("suite log: clean tree of the item commit, exit 0, 759 passed, 475 skipped, 43 subtests", suite[0].startswith("tree e7c2ee0 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
      and "pytest exit=0" in suite and sv == {"passed": 759, "skipped": 475} and "43 subtests passed" in verdict and suite[-1] == "" and suite[-2].startswith("suite end 04:52:31"), (suite[0][:60], verdict))
end_hour = re.search(r"^suite end (\d\d:\d\d):\d\d$", suite[-2]).group(1)
floor_h, floor_p = one(head_led, "| Sàn test |"), one(prev_led, "| Sàn test |")
opening = "Mặc định (SQLite): chạy lại ở lượt "
old_tail = floor_p[floor_p.index(opening) + len(opening):]
check("floor row: the earlier head is kept whole behind the «Trước đó» link", floor_h.endswith("Trước đó, lượt " + old_tail) and floor_h.count("Trước đó, lượt 03:31 ngày 15/12/2026 trên cây sạch `6dac3ab` (sửa gốc thứ tự sự kiện") == 1, floor_h[:520])
new_head = re.match(r"^\| Sàn test \| Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*)\): 1234 phép thử thu thập, 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt \(([\d,]+) s\); sàn không đổi số\. Trước đó, lượt ", floor_h)
check("floor head names the real end time of the suite, the item commit and the measured seconds",
      bool(new_head) and new_head.group(1) == end_hour and (new_head.group(3), new_head.group(5)) == ("e7c2ee0", "633,17") and "giao diện phần bốn của AD-60" in new_head.group(4),
      new_head and new_head.groups())
kt_h, kt_p = one(head_led, "| Kiểm thử |"), one(prev_led, "| Kiểm thử |")
kept = " lượt 00:10 ngày 15/12/2026 trên cây `68762f4` dưới sàn 1 đạt;"
check("«Kiểm thử»: new nearest-floor pointer, the rest of the row unchanged",
      kt_h.startswith(f"| Kiểm thử | Mặc định 1234 phép thử trên SQLite: 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lần đạt sàn gần nhất: lượt {end_hour} ngày 15/12/2026, cây `e7c2ee0`, sàn không đổi số; lượt 03:31 ngày 15/12/2026 trên cây `6dac3ab`: sàn mới sau khi sửa gốc;")
      and kt_h[kt_h.index(kept):] == kt_p[kt_p.index(kept):], kt_h[:330])
check("doubled phrase: gone from HEAD, twice in the ledger of run 104", sum(r.count(DUP) for r in head_led) == 0 and sum(r.count(DUP) for r in prev_led) == 2,
      (sum(r.count(DUP) for r in head_led), sum(r.count(DUP) for r in prev_led)))
check("doubled phrase came with the records of run 104", sum(r.count(DUP) for r in rows(git("show", "HEAD~3:" + LED))) == 0 and sum(r.count(DUP) for r in prev2_led) == 2)
lock = (W / "logs" / "AD-60l-lock.txt").read_text(encoding="utf-8")
started = re.search(r"^started=2026-12-15T04:32:(\d\d)$", lock, re.M)
prev_rel = re.search(r"nhả khóa lúc 04:19:(\d\d)", (W / "logs" / "AD-54b-release.log").read_text(encoding="utf-8"))
gap = (32 * 60 + int(started.group(1)) - (19 * 60 + int(prev_rel.group(1)))) // 60
lich_h, lich_p = one(head_led, "| Lịch |"), one(prev_led, "| Lịch |")
auto = (W / "logs" / "AD-60l-automation.log")
import datetime  # noqa: E402
checked = datetime.datetime.fromtimestamp(auto.stat().st_mtime).strftime("%d/%m/%Y lúc %H:%M")
active = f"ở đầu lượt 104 và lượt 105 (lượt 105 mở lúc 04:32, {gap} phút sau khi lượt 104 nhả khóa lúc 04:19:{prev_rel.group(1)}), lượt thứ mười bảy liên tiếp"
check("«Lịch»: automation check time, active runs and the gap measured from the lock copy and the release log of run 104",
      f"(lần kiểm gần nhất {checked})" in lich_h and active in lich_h and "Một trăm năm lượt định kỳ có khóa tính đến lượt này; trong đó một trăm ba lượt có tiến triển" in lich_h, (checked, active))
cut = "review 8 gần nhất ở đầu lượt"
check("«Lịch»: review and ra-32 schedule unchanged", lich_h[lich_h.index(cut):] == lich_p[lich_p.index(cut):])
prev_h = one(head_led, "| Lượt trước |")
at = re.search(r"đến (\d\d:\d\d): `AD-60` \(IN_PROGRESS\)", prev_h)
check("«Lượt trước»: run 105 with the floor numbers, the repair from run 104 and the seventeenth active run",
      prev_h.startswith("| Lượt trước | Lượt định kỳ 2026-12-15, 04:32 đến ") and bool(at) and "1234 thu thập, 759 đạt, 475 bỏ qua, 0 lỗi, 43 subtest đạt; sàn không đổi số" in prev_h
      and "từ lượt 104 («Hạng mục đang làm», «Việc kế»)" in prev_h and prev_h.endswith("lượt thứ mười bảy liên tiếp. |"), prev_h[-160:])
hd_h, hd_p = one(head_led, "| Hạng mục đang làm |"), one(prev_led, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: part four named, only part five and the module doc left, next run 106",
      f"phần bốn (việc của sự kiện) ở `e7c2ee0` từ lượt {at.group(1)} ngày 15/12/2026; còn giao diện phần năm, tài liệu" in hd_h
      and "Việc kế: lượt 106 lấy khóa bằng mã `AD-60` và dựng giao diện phần năm (đo lường kết quả; quyết câu hỏi thiết kế còn nợ về sửa một số khai trước khi vẽ)" in hd_h
      and "còn giao diện phần bốn, năm" not in hd_h and hd_h[:hd_h.index("giao diện phần một (ứng viên)")] == hd_p[:hd_p.index("giao diện phần một (ứng viên)")])
vk_h = one(head_led, "| Việc kế |")
check("«Việc kế»: next run 106 draws part five, the page commits listed in order",
      "Việc kế: lượt 106 lấy khóa bằng mã `AD-60` và dựng giao diện phần năm (đo lường kết quả; quyết câu hỏi thiết kế còn nợ về sửa một số khai trước khi vẽ) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4`, phần bốn ở `e7c2ee0`); sau phần năm, với mã của năm phần (phần một ở `7f27941`" in vk_h)
ke_h, ke_p = one(head_led, "| Kế tiếp |"), one(prev_led, "| Kế tiếp |")
entry = ke_h[ke_h.index("; Lượt 105 ("):]
check("«Kế tiếp»: one entry added at the end, the rest unchanged", ke_h.endswith(entry) and ke_h[:ke_h.index("; Lượt 105 (")] == ke_p[:-2] and ke_p.endswith(" |")
      and entry.startswith(f"; Lượt 105 ({at.group(1)}): giao diện phần bốn (việc của sự kiện) của AD-60 (`e7c2ee0`)") and entry.endswith("sửa hai dòng bị lặp chữ từ lượt 104 |"), entry[:120])
cp_h, cp_p = one(head_led, "**Checkpoint cho lượt kế"), one(prev_led, "**Checkpoint cho lượt kế")
check("checkpoint: write time, run 106, the model of this run, the automation check and the review schedule",
      cp_h.startswith(f"**Checkpoint cho lượt kế (ghi lúc {at.group(1)} ngày 15/12/2026).** Việc ưu tiên: lượt 106 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;")
      and "`$W/tmp/r105.py` cho lượt thêm một phần trang, sửa hai dòng bị lặp chữ và cập nhật dòng rủi ro" in cp_h and "`active` ở đầu lượt 104 và lượt 105 (sau chuỗi" in cp_h
      and "ở đầu lượt 106, không tự tạo lịch mới." in cp_h and "lần thứ 13) ở đầu lượt 107" in cp_h and "lần thứ tư) ở đầu lượt 131" in cp_h and "lượt 105 lấy khóa" not in cp_h
      and "Chưa có API liệt kê nhân viên của tenant cho editor" in cp_h)
# --- section 7, the sheet, section 11 -----------------------------------------------------------------------------------------------------
r60_h, r60_p = one(head_led, "| AD-60 |"), one(prev_led, "| AD-60 |")
check("section 7: the AD-60 row gains part four at its end and stays IN_PROGRESS",
      r60_h.endswith(f"phần bốn ở `e7c2ee0` (lượt {at.group(1)} ngày 15/12/2026: khối việc của sự kiện trong panel thực thi, bốn hành trình Chromium 4 đạt); còn giao diện phần năm, tài liệu và đóng L3 | IN_PROGRESS |")
      and r60_h.startswith(r60_p[:len(r60_p) - len("; còn giao diện phần bốn, năm, tài liệu và đóng L3 | IN_PROGRESS |")]))
risk_h = [r for r in head_led if r.startswith("| MKT-14 ở sandbox (AD-09")]
check("section 11: the MKT-14 risk row names the four page commits", len(risk_h) == 1 and "giao diện phần một, hai, ba và bốn của trang `#/influence` ở `152d649`, `1843293`, `68762f4` và `e7c2ee0`" in risk_h[0])


def fields(rs):
    h = rs.index(one(rs, "### AD-60 · "))
    e = next(i for i in range(h + 1, len(rs)) if rs[i].startswith("## 9."))
    out = {re.match(r"^\| (\d+)\. ", rs[i]).group(1): rs[i] for i in range(h, e) if re.match(r"^\| \d+\. ", rs[i])}
    return out, [rs[i] for i in range(h, e) if not re.match(r"^\| \d+\. ", rs[i])]


fh, around_h = fields(head_led)
fp, around_p = fields(prev_led)
grown = {n: len(fh[n]) - len(fp[n]) for n in fh}
check("sheet: fifteen fields, only 6, 10, 11, 14 and 15 grow, each by a suffix",
      sorted(fh, key=int) == [str(n) for n in range(1, 16)] and [n for n in fh if fh[n] != fp[n]] == ["6", "10", "11", "14", "15"]
      and all(fh[n].startswith(fp[n][:-1].rstrip() + " ") and fh[n].endswith(" |") for n in ("6", "10", "11", "14", "15")), grown)
check("sheet: growth under the caps of review 12 and equal to the closing facts", grown["10"] <= 700 and grown["11"] <= 500 and grown == facts["grown"], (grown, facts["grown"]))
check("sheet: heading and the lines between the fields unchanged", around_h == around_p)
check("sheet field 15 hands over to run 106 with the design question first",
      "Bàn giao từ lượt 105: lượt 106 lấy khóa bằng mã `AD-60` và dựng giao diện phần năm (đo lường kết quả)" in fh["15"] and "quyết câu hỏi thiết kế còn nợ (sửa một số khai đã ghi nhưng chưa đối soát) trước khi vẽ" in fh["15"]
      and "Chưa có API liệt kê nhân viên của tenant cho editor" in fh["15"])
check("sheet field 10 still ends with what is left to do", fh["10"].endswith("Chưa làm: giao diện phần năm, tài liệu module và đóng L3. |"))
# --- archive and lessons -------------------------------------------------------------------------------------------------------------------
added = [r for r in head_arc if r not in set(prev_arc)]
check("archive: three lines added, none removed, the order of the others kept", len(added) == 3 and len(head_arc) == len(prev_arc) + 3 and [r for r in head_arc if r not in set(added)] == prev_arc, len(added))
journal = [r for r in added if r.startswith("| 2026-12-15, 04:32 đến ")]
measures = [r for r in added if not r.startswith("| 2026-12-15, ")]
check("archive: one journal row of six cells and two measure rows", len(journal) == 1 and len(measures) == 2 and all(len(r.strip().strip("|").split("|")) == 6 for r in journal)
      and all(len(r.strip().strip("|").split("|")) == 2 for r in measures) and journal[0].startswith(f"| 2026-12-15, 04:32 đến {at.group(1)} | AD-60 |") and journal[0].endswith("| Lượt 106: giao diện phần năm (đo lường kết quả) của trang `#/influence` |"), [r[:80] for r in added])
ji = next(i for i, r in enumerate(head_arc) if r == journal[0])
check("archive: the journal row sits right under the run table's separator", head_arc[ji - 1] == "|---|---|---|---|---|---|", head_arc[ji - 1])
for m in measures:
    mi = head_arc.index(m)
    check(f"archive: measure row under the measure table ({m[:44]}…)", head_arc[mi - 1] == "|---|---|" or (head_arc[mi - 1].startswith("| ") and head_arc[mi - 2] == "|---|---|"), head_arc[mi - 1][:60])
obs = json.loads((E / "screens-105" / "browser-observations-tasks.json").read_text(encoding="utf-8"))["steps"]
jm = [r for r in measures if "Hành trình Chromium của giao diện phần bốn" in r]
check("archive: the journey measure row carries the timing of the JSON and the verdicts of the logs",
      len(jm) == 1 and f"thêm việc {obs['add_task_to_card_ms']} ms, ghi hoàn thành bị từ chối {obs['stale_finish_to_card_ms']} ms, ghi hoàn thành {obs['finish_to_card_ms']} ms" in jm[0]
      and "một hành trình đỏ trên trang cũ (1 lỗi, 15,18 s)" in jm[0] and "xanh trên trang mới (1 đạt, 13,08 s)" in jm[0] and "cả bốn hành trình của tệp: 4 đạt (52,62 s)" in jm[0] and "hành trình brief: 1 đạt (17,02 s)" in jm[0]
      and f"{len(list((E / 'screens-105').glob('*.png')))} ảnh" in jm[0], jm and jm[0][-330:])
sm = [r for r in measures if "Bộ mặc định trên SQLite" in r]
check("archive: the suite measure row carries the floor and the end time", len(sm) == 1 and f"xong lúc {end_hour} ngày 15/12/2026 | 1234 phép thử thu thập, 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (633,17 s); sàn không đổi số |" in sm[0], sm)
num = lambda rs: [r for r in rs if re.match(r"^\d+\. ", r)]  # noqa: E731
check("lessons: one lesson added, numbered 153, the others unchanged", len(num(head_les)) == 153 and len(num(prev_les)) == 152 and num(head_les)[:-1] == num(prev_les)
      and num(head_les)[-1].startswith("153. Một phép thay có đếm vẫn có thể để lại chữ lặp") and num(head_les)[-1].endswith("Lượt 105."))
scan = (E / "token-scan-105.txt").read_text(encoding="utf-8")
check("token scan of the evidence tree clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60l-run-begin.out']" in scan, scan[-160:])
result = f"RESULT: spotcheck-105: {len(ok)} ok, {len(bad)} failed"
out = "\n".join([result, "ok: " + "; ".join(ok)] + (["failed: " + "; ".join(bad)] if bad else [])) + "\n"
(E / "spotcheck-105.txt").write_text(out, encoding="utf-8", newline="\n")
print(result)
sys.exit(1 if bad else 0)
