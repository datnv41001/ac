"""Run 109, read-only: spot check the committed records of this run against HEAD~1, HEAD~2, the logs and the evidence files.
Prints every failed check with the facts behind it; never prints the run token. Writes «RESULT: spotcheck-109: N ok, M failed».
Usage: r109_spotcheck.py <repo> <W> [<name of the result file in the evidence folder> [<commit holding the records before this run>]]"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LED, ARC, LES = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
E = W / "evidence" / "AD-60"
PREFIX, RUN, CODE, PREV = "AD-60p", 109, "aa8953a", "e7340ee"
ok, bad = [], []
OUT_NAME = sys.argv[3] if len(sys.argv) > 3 else f"spotcheck-{RUN}.txt"  # a seeded clone writes under another name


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


PREV_COMMIT = sys.argv[4] if len(sys.argv) > 4 else "HEAD~1"  # a seeded clone passes the commit before the records commit
head_led, prev_led = rows(git("show", f"HEAD:{LED}")), rows(git("show", f"{PREV_COMMIT}:{LED}"))
head_arc, prev_arc = rows(git("show", f"HEAD:{ARC}")), rows(git("show", f"{PREV_COMMIT}:{ARC}"))
head_les, prev_les = rows(git("show", f"HEAD:{LES}")), rows(git("show", f"{PREV_COMMIT}:{LES}"))
# --- Git, lock, backup, guard -------------------------------------------------------------------------------------------------------------
check("head subject", git("log", "-1", "--format=%s").startswith("AD-60 run 109 records"))
check("HEAD~1 is the item commit, HEAD~2 the records of run 108", (git("rev-parse", "--short", "HEAD~1").strip(), git("rev-parse", "--short", "HEAD~2").strip()) == (CODE, PREV))
check("records commit touches the three record files only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == sorted([LED, ARC, LES]), git("show", "--name-only", "--format=", "HEAD"))
check("item commit holds the eight files of the facts", sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(json.loads((E / "closing-facts-109.json").read_text(encoding="utf-8"))["files"]))
check("tree clean", not git("status", "--porcelain").strip())
check("no lock file", not (W / "lab" / "RUN.lock").exists())
release = (W / "logs" / f"{PREFIX}-release.log").read_text(encoding="utf-8")
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release)
check("release log: own token, run-end, exit 0, no lock after", bool(rel) and "mã thoát 0; công cụ trả: run lock released" in release and "run-status sau đó: run lock: none" in release, release[-400:])
check("backup HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
guard = (E / "guard-109.log").read_text(encoding="utf-8")
check("guard log holds the counters of this run and a clean diff scan", "counters [109, 107, 2, 27, 2, 10] | items 62 | DONE 24" in guard and "token and secret scan of the diff: clean" in guard
      and "protected ledger sections identical to HEAD: 6" in guard, guard[-300:])
# --- section 0 --------------------------------------------------------------------------------------------------------------------------------
labels_ = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
           "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
before = [int(one(prev_led, f"| {n} |").split("|")[2]) for n in labels_]
after = [int(one(head_led, f"| {n} |").split("|")[2]) for n in labels_]
check("counters equal the previous ones plus 1, 1, 0, 0, 1, 1", before == [108, 106, 2, 27, 1, 9] and after == [109, 107, 2, 27, 2, 10], (before, after))
for n in labels_:
    check(f"note cell unchanged: {n}", one(prev_led, f"| {n} |").split("|")[3:] == one(head_led, f"| {n} |").split("|")[3:])
facts = json.loads((E / "closing-facts-109.json").read_text(encoding="utf-8"))
check("closing facts agree with the counters, the item and the code", facts["counters_after"] == after and facts["run"] == RUN and facts["code"] == CODE and facts["item"] == "AD-60")
suite = (W / "logs" / f"{PREFIX}-default.log").read_text(encoding="utf-8").split("\n")
verdict = [line for line in suite if re.search(r"\d+ passed", line) and " in " in line][-1]
sv = {w: int(re.search(rf"(\d+) {w}", verdict).group(1)) for w in ("passed", "skipped")}
collected = sv["passed"] + sv["skipped"]
check("suite log: clean tree of the item commit, exit 0, no failure, 43 subtests",
      suite[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in suite and "failed" not in verdict and "error" not in verdict
      and "43 subtests passed" in verdict and suite[-1] == "" and suite[-2].startswith("suite end "), (suite[0][:90], verdict))
end_hour = re.search(r"^suite end (\d\d:\d\d):\d\d$", suite[-2]).group(1)
secs = re.search(r" in ([\d.]+)s", verdict).group(1).replace(".", ",")
# the expected floor: the numbers of the previous floor row plus what the two test files gained (two functions, two items each)
floor_p = one(prev_led, "| Sàn test |")
old = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", floor_p)
OLD = [int(x) for x in old.group(3, 4, 5, 6)]
two_files = (W / "logs" / f"{PREFIX}-sqlite-final.log").read_text(encoding="utf-8")
tf = re.search(r"(\d+) passed, (\d+) skipped in [\d.]+s", two_files)
EXPECTED = [OLD[0] + 4, OLD[1] + 2, OLD[2] + 2, OLD[3]]
check("floor expected from the previous floor and the two test files (26 passed, 28 skipped there)", OLD == [1234, 759, 475, 43] and (int(tf.group(1)), int(tf.group(2))) == (26, 28)
      and EXPECTED == [1238, 761, 477, 43] and facts["floor"] == EXPECTED and facts["old_floor"] == OLD and facts["floor_growth"] == [2, 2] and [collected, sv["passed"], sv["skipped"]] == EXPECTED[:3], (OLD, tf.groups(), facts["floor"]))
check("suite log carries the measured numbers of the facts", facts["default"]["passed"] == sv["passed"] and facts["default"]["skipped"] == sv["skipped"] and facts["suite_at"] == end_hour)
floor_h = one(head_led, "| Sàn test |")
opening = "Mặc định (SQLite): chạy lại ở lượt "
old_tail = floor_p[floor_p.index(opening) + len(opening):]
check("floor row: the earlier head is kept whole behind the «Trước đó» link", floor_h.endswith("Trước đó, lượt " + old_tail) and floor_h.count("Trước đó, lượt 05:56 ngày 15/12/2026 trên cây sạch `0a26104`") == 1, floor_h[:520])
new_head = re.match(r"^\| Sàn test \| Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)\. So với sàn trước đó \(\d+ đạt, \d+ bỏ qua\): thêm (\d+) đạt và (\d+) bỏ qua, đều do hai phép thử mới; sàn mới (\d+), (\d+), (\d+), (\d+)\. Trước đó, lượt ", floor_h)
check("floor head names the real end time of the suite, the item commit, the measured seconds and the new floor",
      bool(new_head) and new_head.group(1) == end_hour and new_head.group(3) == CODE and new_head.group(9) == secs
      and [int(x) for x in new_head.group(5, 6, 7, 8, 10, 11, 12, 13, 14, 15)] == EXPECTED + [2, 2] + EXPECTED
      and "lối rút lại của AD-60" in new_head.group(4) and "`migrations/influence/007_withdrawal.sql`" in new_head.group(4) and "fingerprint runtime `eb3b1a83c3c1`" in new_head.group(4),
      new_head and new_head.groups())
kt_h, kt_p = one(head_led, "| Kiểm thử |"), one(prev_led, "| Kiểm thử |")
kept = "lượt 05:56 ngày 15/12/2026, cây `0a26104`, sàn không đổi số; "
check("«Kiểm thử»: new nearest-floor pointer with the measured numbers, the rest of the row unchanged",
      kt_h.startswith(f"| Kiểm thử | Mặc định {EXPECTED[0]} phép thử trên SQLite: {EXPECTED[1]} đạt, {EXPECTED[2]} bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lần đạt sàn gần nhất: lượt {end_hour} ngày 15/12/2026, cây `{CODE}`, sàn mới sau khi thêm lối rút lại; {kept}")
      and kt_h.count(kept) == 1 and kt_p.count(kept) == 1 and kt_h[kt_h.index(kept):] == kt_p[kt_p.index(kept):], kt_h[:360])
lock = (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")
started = re.search(r"^started=2026-12-15T07:58:(\d\d)$", lock, re.M)
prev_rel = re.search(r"nhả khóa lúc 07:30:(\d\d)", (W / "logs" / "AD-60o-release.log").read_text(encoding="utf-8"))
check("lock copy holds the item and the start of this run", bool(started) and "item=AD-60" in lock and len(lock.strip().split("\n")) == 3)
gap = (7 * 3600 + 58 * 60 + int(started.group(1)) - (7 * 3600 + 30 * 60 + int(prev_rel.group(1)))) // 60
lich_h, lich_p = one(head_led, "| Lịch |"), one(prev_led, "| Lịch |")
auto = W / "logs" / f"{PREFIX}-automation.log"
checked = datetime.datetime.fromtimestamp(auto.stat().st_mtime).strftime("%d/%m/%Y lúc %H:%M")
active = f"ở đầu lượt 108 và lượt 109 (lượt 109 mở lúc 07:58, {gap} phút sau khi lượt 108 nhả khóa lúc 07:30:{prev_rel.group(1)}), lượt thứ hai mươi mốt liên tiếp"
check("«Lịch»: automation check time, active runs and the gap measured from the lock copy and the release log of run 108",
      f"(lần kiểm gần nhất {checked})" in lich_h and active in lich_h and "Một trăm chín lượt định kỳ có khóa tính đến lượt này; trong đó một trăm bảy lượt có tiến triển" in lich_h, (checked, active))
repaired = "hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt 21:27 ngày 14/12/2026)"
check("«Lịch»: the label of run 98 is its write time (21:27) and the lock time (18:51) is gone", repaired in lich_h and "18:51 ngày 14/12/2026" not in lich_h
      and "hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt 18:51 ngày 14/12/2026)" in lich_p)
arc_text = "\n".join(head_arc)
check("archive: run 98 is written from 18:51 to 21:27 (the journal row the repair follows)", len(re.findall(r"^\| 2026-12-14, 18:51 đến 21:27 \| AD-60 \| ", arc_text, re.M)) == 1)
cut = "review 8 gần nhất ở đầu lượt"
check("«Lịch»: review and ra-32 schedule unchanged", lich_h[lich_h.index(cut):] == lich_p[lich_p.index(cut):])
prev_h = one(head_led, "| Lượt trước |")
atm = re.search(r"đến (\d\d:\d\d): `AD-60` \(IN_PROGRESS\)", prev_h)
at = atm.group(1)
check("«Lượt trước»: run 109 with the withdrawal code, the lab catch, the floor numbers and the twenty-first active run",
      prev_h.startswith("| Lượt trước | Lượt định kỳ 2026-12-15, 07:58 đến ") and "Mã lối rút lại của một kết quả đã khai (`aa8953a`): migration v7 của dòng influence, route `PUT …/outcomes/<id>/withdraw`, hai phép thử mới đỏ trên mã cũ rồi xanh trên SQLite và PostgreSQL lab (54 đạt), 8/8 đột biến bị bắt; fingerprint runtime `eb3b1a83c3c1` (216 trong tệp khóa). " in prev_h
      and f"Bộ mặc định trên cây `aa8953a`: {EXPECTED[0]} thu thập ({EXPECTED[1]} đạt, {EXPECTED[2]} bỏ qua, 0 lỗi), sàn mới; ruff đạt. " in prev_h
      and "Sửa nhãn giờ của lượt 98 ở dòng «Lịch» (18:51 thành 21:27: giờ ghi, không phải giờ mở khóa; bản đọc trọn sổ chỉ ra). " in prev_h
      and f"Sổ đọc trọn bởi một tác tử chỉ đọc ({facts['lines']} dòng bọc), tác tử trả lời khi khóa mới {facts['agent_age'] if 'agent_age' in facts else facts['facts']['agent_age']} phút. " in prev_h
      and prev_h.endswith("lượt thứ hai mươi mốt liên tiếp |"), prev_h[-200:])
hd_h, hd_p = one(head_led, "| Hạng mục đang làm |"), one(prev_led, "| Hạng mục đang làm |")
HD_OLD, HD_NEW = "; còn mã của lối rút lại, nút «Rút lại» của trang và đóng ở mức L3 trong lab. Quyết định thiết kế", "; mã lối rút lại (migration v7, route `PUT …/outcomes/<id>/withdraw`) ở `aa8953a` từ lượt {AT} ngày 15/12/2026; còn nút «Rút lại» của trang, cập nhật tài liệu module và đóng ở mức L3 trong lab. Quyết định thiết kế"
check("«Hạng mục đang làm»: the withdrawal code named, what is left named, run 110 draws the button and updates the module document",
      hd_h.count(HD_NEW.replace("{AT}", at)) == 1 and hd_h[:hd_h.index(HD_NEW.replace("{AT}", at))] == hd_p[:hd_p.index(HD_OLD)]
      and "Việc kế: lượt 110 lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang `#/influence`, thêm bước vào hành trình đo lường, cập nhật tài liệu module cho lối rút lại; câu hỏi số khai sai" in hd_h, hd_h[:80])
vk_h = one(head_led, "| Việc kế |")
check("«Việc kế»: run 110 draws the button and updates the module document; the model of this run named; the code of the withdrawal path named",
      "Việc kế: lượt 110 lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang cùng cập nhật tài liệu module (tài liệu module ở `6af8fca`, chưa nói lối rút lại; mã của năm phần: phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`, mã lối rút lại ở `aa8953a`; giao diện phần một ở `152d649`" in vk_h
      and "`$W/tmp/r109.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định), `$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 (" in vk_h)
ke_h, ke_p = one(head_led, "| Kế tiếp |"), one(prev_led, "| Kế tiếp |")
entry = ke_h[ke_h.index("; Lượt 109 ("):]
check("«Kế tiếp»: one entry added at the end, the rest unchanged", ke_h.endswith(entry) and ke_h[:ke_h.index("; Lượt 109 (")] == ke_p[:-2] and ke_p.endswith(" |")
      and entry.startswith(f"; Lượt 109 ({at}): mã lối rút lại của AD-60 (`aa8953a`): migration v7, route rút lại, hai phép thử đỏ trên mã cũ rồi xanh trên SQLite và PostgreSQL lab, 8/8 đột biến, bộ mặc định {EXPECTED[0]} thu thập ({EXPECTED[1]} đạt, {EXPECTED[2]} bỏ qua), sàn mới, fingerprint `eb3b1a83c3c1` |"), entry[:160])
cp_h, cp_p = one(head_led, "**Checkpoint cho lượt kế"), one(prev_led, "**Checkpoint cho lượt kế")
check("checkpoint: write time, run 110 draws the button and updates the module document, the model of this run, the automation check and the review dates",
      cp_h.startswith(f"**Checkpoint cho lượt kế (ghi lúc {at} ngày 15/12/2026).** Việc ưu tiên: lượt 110 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `6af8fca` (bản của lượt 108, chưa nói lối rút lại: lượt 110 cập nhật); mã phần một")
      and "mã lối rút lại ở `aa8953a` (migration v7), `influence_versions=[1, 2, 3, 4, 5, 6, 7]`; giao diện phần một" in cp_h
      and "trên kết quả đang `declared` (route `PUT …/outcomes/<id>/withdraw`: lý do 1 đến 240 ký tự, gửi kèm phiên bản đang thấy; đọc lại sau khi rút), thêm bước vào hành trình đo lường và cập nhật tài liệu module cho lối rút lại" in cp_h
      and "mẫu `$W/tmp/r109.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới" in cp_h
      and "(3) sau nút «Rút lại» và bản cập nhật của tài liệu module (mã lối rút lại ở `aa8953a` từ lượt 109; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): cập nhật dòng MKT-14 và đóng" in cp_h
      and "`active` ở đầu lượt 108 và lượt 109 (sau chuỗi" in cp_h and "ở đầu lượt 110, không tự tạo lịch mới." in cp_h
      and "Lần review 8 kế (lần thứ 14) ở đầu lượt 115" in cp_h and "ở đầu lượt 131" in cp_h and "{RUN}" not in cp_h and "cập nhật ở lượt này" not in cp_h, cp_h[:200])
# --- section 7, the sheet, section 11 -----------------------------------------------------------------------------------------------------
r60_h, r60_p = one(head_led, "| AD-60 |"), one(prev_led, "| AD-60 |")
R_OLD, R_NEW = "; còn mã lối rút lại và nút «Rút lại», dòng MKT-14 và đóng L3 | IN_PROGRESS |", "; mã lối rút lại ở `aa8953a` (lượt {AT} ngày 15/12/2026: SQLite 26 đạt 28 bỏ qua, PostgreSQL lab 54 đạt, 8/8 đột biến, migration v7); còn nút «Rút lại» của trang, cập nhật tài liệu module, dòng MKT-14 và đóng L3 | IN_PROGRESS |"
check("section 7: the AD-60 row names the withdrawal code at its end and stays IN_PROGRESS",
      r60_h.endswith(R_NEW.replace("{AT}", at)) and r60_h[:len(r60_h) - len(R_NEW.replace("{AT}", at))] == r60_p[:len(r60_p) - len(R_OLD)])
risk = lambda rs: [r for r in rs if r.startswith("| MKT-14 ở sandbox (AD-09")]  # noqa: E731
check("section 11: the MKT-14 risk row is unchanged in this run", len(risk(head_led)) == 1 and risk(head_led) == risk(prev_led))


def fields(rs):
    h = rs.index(one(rs, "### AD-60 · "))
    e = next(i for i in range(h + 1, len(rs)) if rs[i].startswith("## 9."))
    out = {re.match(r"^\| (\d+)\. ", rs[i]).group(1): rs[i] for i in range(h, e) if re.match(r"^\| \d+\. ", rs[i])}
    return out, [rs[i] for i in range(h, e) if not re.match(r"^\| \d+\. ", rs[i])]


fh, around_h = fields(head_led)
fp, around_p = fields(prev_led)
grown = {n: len(fh[n]) - len(fp[n]) for n in fh}
check("sheet: fifteen fields, only 10, 11, 14 and 15 grow, each by a suffix",
      sorted(fh, key=int) == [str(n) for n in range(1, 16)] and [n for n in fh if fh[n] != fp[n]] == ["10", "11", "14", "15"]
      and all(fh[n].startswith(fp[n][:-1].rstrip() + " ") and fh[n].endswith(" |") for n in ("10", "11", "14", "15")), grown)
check("sheet: growth under the caps of review 12 (700 and 500) and equal to the closing facts", grown["10"] <= 700 and grown["11"] <= 500 and grown == facts["growth"], (grown, facts["growth"]))
check("sheet: heading and the lines between the fields unchanged", around_h == around_p)
s10 = fh["10"][len(fp["10"]) - 2:].lstrip()
check("sheet field 10: progress of this run with what is left at its end", s10.startswith(f"Tiến độ lượt {at} ngày 15/12/2026 (`aa8953a`): lối rút lại đạt trên SQLite và PostgreSQL lab (")
      and "Lab bắt một lỗi của migration ở lần chạy đầu (trigger thiếu `NEW.`, 500 thay vì 409); sửa, gỡ bản nháp khỏi lab, ghi fingerprint lần hai, lab chạy lại đạt. " in s10
      and s10.endswith("Chưa làm: nút «Rút lại» của trang, bước hành trình, tài liệu module, dòng MKT-14 ở hai tệp trạng thái và đóng L3. |"), s10[:120])
s11 = fh["11"][len(fp["11"]) - 2:].lstrip()
check("sheet field 11: two new test functions, red on the old code, the final SQLite and lab numbers, the mutations, the suite, the fingerprint",
      s11.startswith("Lượt 109: 2 hàm phép thử mới (tệp 24 hàm; tên ở dòng số đo của lưu trữ), đỏ trên mã cũ (`AD-60p-red.log`); SQLite lần cuối 26 đạt, 28 bỏ qua; lab lần đầu 2 lỗi (lỗi của migration), lần sau 54 đạt; đột biến 8/8; ")
      and f"bộ mặc định {EXPECTED[0]} thu thập ({EXPECTED[1]} đạt, {EXPECTED[2]} bỏ qua); fingerprint `eb3b1a83c3c1`. |" in s11, s11)
s14 = fh["14"][len(fp["14"]) - 2:].lstrip()
check("sheet field 14: evidence of this run", s14 == "Thêm lượt 109: `$W/logs/AD-60p-*` (không kể tệp chứa token); công cụ `$W/tmp/r109.py`, `r109_mutate.py`, `r109_widths.py`. |", s14)
s15 = fh["15"][len(fp["15"]) - 2:].lstrip()
check("sheet field 15: hands over the withdrawal code and asks run 110 for the button, the journey step and the module document; the carried limits are right",
      s15.startswith("Bàn giao từ lượt 109: mã lối rút lại ở `aa8953a` (`influence_versions=[1, 2, 3, 4, 5, 6, 7]`, route `PUT …/outcomes/<id>/withdraw` với `reason` 1 đến 240 ký tự và `expected_version`). Lượt 110 lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang `#/influence` trên kết quả đang `declared` (")
      and "thêm bước vào hành trình đo lường, cập nhật tài liệu module cho lối rút lại (tài liệu ở `6af8fca` chưa nói: số route, số migration, trạng thái `withdrawn`, bảng node id); sau đó cập nhật dòng MKT-14 ở hai tệp trạng thái và đóng ở mức L3 trong lab. " in s15
      and s15.endswith("Giới hạn mang theo không đổi: trang chưa có nút «Rút lại» (mới có route); chưa có API liệt kê nhân viên của tenant cho editor. |"), s15[-200:])
# what is claimed left is in none of the page, the journey, the module document, the status lines (measured again here, on HEAD)
page = (repo / "app" / "static" / "influence-desk.js").read_text(encoding="utf-8")
journey = (repo / "tests" / "browser_influence_execution.py").read_text(encoding="utf-8")
doc = (repo / "docs" / "INFLUENCE-OPERATIONS.md").read_text(encoding="utf-8")
check("«Chưa làm» holds on HEAD: no withdraw on the page script, in the journey or in the module document; the module document still says 29 routes and [1..6]",
      not re.search(r"/withdraw|Rút lại", page) and not re.search(r"/withdraw|Rút lại", journey) and "withdraw" not in doc and "(29 route," in doc and "[1, 2, 3, 4, 5, 6]" in doc
      and facts["left"] == {"route_in_module": 1, "tests_in_file": 2, "page_withdraw": 0, "page_promise": 1, "journey_withdraw": 0, "module_doc_withdraw": 0, "mkt14_lines": 3, "mkt14_withdraw": 0})
# --- archive and lessons -------------------------------------------------------------------------------------------------------------------
added = [r for r in head_arc if r not in set(prev_arc)]
check("archive: six lines added, none removed, the order of the others kept", len(added) == 6 and len(head_arc) == len(prev_arc) + 6 and [r for r in head_arc if r not in set(added)] == prev_arc, [r[:70] for r in added])
journal = [r for r in added if r.startswith("| 2026-12-15, 07:58 đến ")]
fp_rows = [r for r in added if re.match(r"\| 21[56] \| ", r)]
measures = [r for r in added if r not in journal + fp_rows]
check("archive: one journal row of six cells, two fingerprint rows of five, three measure rows of two",
      len(journal) == 1 and len(fp_rows) == 2 and len(measures) == 3 and all(len(r.strip().strip("|").split("|")) == 6 for r in journal)
      and all(len(r.strip().strip("|").split("|")) == 5 for r in fp_rows) and all(len(r.strip().strip("|").split("|")) == 2 for r in measures)
      and journal[0].endswith("| Lượt 110: nút «Rút lại» của trang, bước hành trình, cập nhật tài liệu module |"), [r[:80] for r in added])
ji = next(i for i, r in enumerate(head_arc) if r == journal[0])
check("archive: the journal row sits under the run table", head_arc[ji - 1] == "|---|---|---|---|---|---|" and head_arc[ji - 2].startswith("| Lượt | Hạng mục | Kết quả |"), (head_arc[ji - 2][:60], head_arc[ji - 1][:40]))
check("archive: the journal row tells the migration, the route, the lab catch, the reinstall and the second fingerprint, the suites and the six notes of the read",
      "migration `007_withdrawal.sql` của dòng influence lên phiên bản 7" in journal[0] and "route `PUT …/outcomes/<id>/withdraw` với `reason` 1 đến 240 ký tự và `expected_version`" in journal[0]
      and "trigger `influence_outcome_reconcile` đọc ba cột mới không có `NEW.`, nên 500 thay vì 409" in journal[0] and "`$W/tmp/r109_reinstall.py`" in journal[0]
      and f"ghi fingerprint lần hai (`{facts['fingerprint']}`, {facts['fingerprint_count']} trong tệp khóa; bản nháp `{facts['fingerprint_draft']}`" in journal[0]
      and f"Bộ mặc định trên cây sạch `{CODE}`: {EXPECTED[0]} thu thập, {EXPECTED[1]} đạt, {EXPECTED[2]} bỏ qua, 0 lỗi, 43 subtest đạt ({secs} s); sàn mới (2 đạt và 2 bỏ qua thêm, do hai phép thử mới). " in journal[0]
      and "Sáu nhận xét của bản đọc kiểm bằng lệnh: một đúng và đã sửa" in journal[0] and "ba không phải lỗi" in journal[0] and "hai đã biết từ trước" in journal[0])
fi = next(i for i, r in enumerate(head_arc) if r == fp_rows[0])
check("archive: the two fingerprint rows sit under the separator of the fingerprint table, newest first, above the row of 214",
      head_arc[fi - 1] == "|---|---|---|---|---|" and head_arc[fi - 2].startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |")
      and fp_rows[0].startswith(f"| {facts['fingerprint_count']} | trước `{CODE}` (") and f"`{facts['fingerprint_full']}`" in fp_rows[0]
      and fp_rows[1].startswith(f"| {facts['fingerprint_count'] - 1} | bản nháp của lối rút lại trước khi vào lab (`{facts['fingerprint_draft']}`;") and head_arc[fi + 2] in prev_arc,
      (head_arc[fi - 1] == "|---|---|---|---|---|", head_arc[fi - 2][:40], fp_rows[0][:28], f"`{facts['fingerprint_full']}`" in fp_rows[0], fp_rows[1][:70], head_arc[fi + 2][:20], head_arc[fi + 2] in prev_arc))
SEPS = [i for i, r in enumerate(head_arc) if r == "|---|---|"]
NEAREST = {i: max(s for s in SEPS if s < i) for i in range(len(head_arc)) if any(s < i for s in SEPS)}
for m in measures:
    mi = head_arc.index(m)
    check(f"archive: measure row under the measure table ({m[:44]}…)", all(head_arc[j].startswith("| ") for j in range(NEAREST[mi] + 1, mi)) and head_arc[NEAREST[mi] - 1].count("|") == 3 and head_arc[NEAREST[mi] - 1].endswith("|"),
      (NEAREST[mi], head_arc[NEAREST[mi]][:12], head_arc[NEAREST[mi] - 1][:40], [head_arc[j][:14] for j in range(NEAREST[mi] + 1, mi)]))
jm = [r for r in measures if "Hai phép thử mới của lối rút lại" in r]
check("archive: the measure row of the two new tests names them and carries the verdicts of the logs",
      len(jm) == 1 and "`tests/test_influence_execution.py::test_a_declared_outcome_is_withdrawn_once_with_a_reason_counts_in_no_total_and_is_declared_again`, `::test_rival_writes_reach_the_refusal_of_the_withdrawal_and_the_database_keeps_its_rules`" in jm[0]
      and "trên mã cũ: 2 lỗi (chưa có route;" in jm[0] and "lần cuối trên SQLite: 26 đạt, 28 bỏ qua" in jm[0] and "lần sau: 54 đạt" in jm[0] and "8/8 bị bắt |" in jm[0], jm and jm[0][-200:])
sm = [r for r in measures if "Bộ mặc định trên SQLite" in r]
check("archive: the suite measure row carries the floor and the end time", len(sm) == 1 and f"xong lúc {end_hour} ngày 15/12/2026 | {EXPECTED[0]} phép thử thu thập, {EXPECTED[1]} đạt, {EXPECTED[2]} bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt ({secs} s)" in sm[0], sm)
mm = [r for r in measures if "hai lần ghi fingerprint" in r]
check("archive: the migration measure row carries the versions, the fingerprint count and the widths", len(mm) == 1 and f"phiên bản dòng influence `[1, 2, 3, 4, 5, 6, 7]`; {facts['fingerprint_count']} fingerprint trong tệp khóa; {facts['draft_rows']} dòng thử của bản nháp gỡ khỏi lab; 15 cột varchar" in mm[0], mm)
num = lambda rs: [r for r in rs if re.match(r"^\d+\. ", r)]  # noqa: E731
check("lessons: one lesson added, numbered 157, the others unchanged", len(num(head_les)) == len(num(prev_les)) + 1 and num(head_les)[-1][:5] == f"{len(num(head_les))}. " and num(head_les)[:-1] == num(prev_les)
      and num(head_les)[-1].startswith(f"{len(num(head_les))}. SQLite không đọc tệp migration (mirror trong model độc lập với tệp ấy), nên một lỗi PL/pgSQL của migration chỉ hiện ở nhánh lab")
      and "trigger đọc ba cột mới không có `NEW.` (500 thay vì 409)" in num(head_les)[-1] and num(head_les)[-1].endswith("(lượt 109)."),
      (len(num(head_les)), len(num(prev_les)), num(head_les)[-1][:4], num(head_les)[:-1] == num(prev_les), num(head_les)[-1].startswith("157. SQLite không đọc tệp migration (mirror trong model độc lập với tệp ấy), nên một lỗi PL/pgSQL của migration chỉ hiện ở nhánh lab"), "trigger đọc ba cột mới không có `NEW.` (500 thay vì 409)" in num(head_les)[-1], num(head_les)[-1].endswith("(lượt 109).")))
scan = (E / "token-scan-109.txt").read_text(encoding="utf-8")
check("token scan of the evidence tree clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-60p-run-begin.out']" in scan, scan[-160:])
result = f"RESULT: spotcheck-{RUN}: {len(ok)} ok, {len(bad)} failed"
out = "\n".join([result, "ok: " + "; ".join(ok)] + (["failed: " + "; ".join(bad)] if bad else [])) + "\n"
(E / OUT_NAME).write_text(out, encoding="utf-8", newline="\n")
print(result)
sys.exit(1 if bad else 0)
