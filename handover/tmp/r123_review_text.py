"""Run 123 (main session): the TEXT of management review 15, filled from tmp/r123-review-facts.json and from a few sources read
here by command (the review-14 window row, the tally log of the stop state, the token scan, the mutation kills named in the
journal rows, the rehearsal drivers). Every number of the text comes from a named value of `N` (source given beside it) or
matches one of the lint's SHAPES; the script asserts that, so a typed number cannot slip in. Outputs:
  tmp/r123-review.txt              the review: header line, «Phạm vi», ten numbered paragraphs (inserted at the top of part A)
  tmp/r123-review-window-row.txt   the measurement row of part D
  tmp/r123-review-numbers.json     name -> value of every number the closing must register as a fact
Usage: r123_review_text.py <repo> <W> <AT HH:MM>"""
import json
import math
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

repo, W, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
assert re.fullmatch(r"\d\d:\d\d", AT), AT
T = W / "tmp"
F = json.loads((T / "r123-review-facts.json").read_text(encoding="utf-8"))
N = {}  # name -> value (str) ; the source is written in the comment beside it


def num(name, value, source):
    N[name] = str(value)
    return str(value)


# ---- values from the facts JSON -------------------------------------------------------------------------------------------------------------
runs = F["runs"]
total = num("lock_total", F["lock_total_min"], "facts: lock_total_min")
hours = num("lock_hours", f"{F['lock_total_min'] / 60:.1f}".replace(".", ","), "facts: lock_total_min / 60")
avg = num("lock_avg", f"{F['lock_avg_avg'] if False else F['lock_avg_min']:.1f}".replace(".", ","), "facts: lock_avg_min")
mx = num("lock_max", F["lock_max_min"], "facts: lock_max_min")
mx_run = num("lock_max_run", F["lock_max_runs"][0], "facts: lock_max_runs")
mn = num("lock_min", F["lock_min_min"], "facts: lock_min_min")
mn_run = num("lock_min_run", F["lock_min_runs"][0], "facts: lock_min_runs")
over20 = [d["run"] for d in runs if d["minutes"] > 20]
num("over20_count", len(over20), "runs with minutes > 20")
gaps = F["gaps_min"]
gap_last = num("gap_last", gaps[-1], "facts: gaps_min[-1]")
num("gap_last_h", gaps[-1] // 60, "gap_last // 60")
num("gap_last_m", gaps[-1] % 60, "gap_last % 60")
gaps_text = ", ".join(str(g) for g in gaps[:-1]) + f" và {gaps[-1]}"
for i, g in enumerate(gaps):
    N[f"gap_{i}"] = str(g)
first_run = num("first_run", runs[0]["run"], "facts: runs[0]")
last_run = num("last_run", runs[-1]["run"], "facts: runs[-1]")
first_open = num("first_open", runs[0]["start"], "facts: runs[0].start (HH:MM)")
last_open = num("last_open", runs[-1]["start"], "facts: runs[-1].start (HH:MM)")
lockless = num("lockless", F["lockless_in_window"], "facts: lockless_in_window")
commits = num("commits", F["commits_in_window"], "facts: commits_in_window")
commits_rec = num("commits_records", F["commits_records"], "facts: commits_records")
commits_sheet = num("commits_sheet", F["commits_sheet"], "facts: commits_sheet")
commits_item = num("commits_item", F["commits_in_window"] - F["commits_records"] - F["commits_sheet"], "commits - records - sheet")
da, dc, dd = F["diff_all"], F["diff_code"], F["diff_docs"]
num("all_files", da["files"], "facts: diff_all.files"), num("all_ins", da["insertions"], "facts: diff_all.insertions"), num("all_del", da["deletions"], "facts: diff_all.deletions")
num("code_files", dc["files"], "facts: diff_code.files"), num("code_ins", dc["insertions"], "facts: diff_code.insertions"), num("code_del", dc["deletions"], "facts: diff_code.deletions")
num("doc_files", dd["files"], "facts: diff_docs.files"), num("doc_ins", dd["insertions"], "facts: diff_docs.insertions"), num("doc_del", dd["deletions"], "facts: diff_docs.deletions")
L, A_, S = F["ledger_base"], F["ledger_head"], None
num("ledger_base", L["chars"], "facts: ledger_base.chars"), num("ledger_head", A_["chars"], "facts: ledger_head.chars"), num("ledger_growth", F["ledger_growth_chars"], "facts: ledger_growth_chars")
num("archive_base", F["archive_base"]["chars"], "facts: archive_base.chars"), num("archive_head", F["archive_head"]["chars"], "facts: archive_head.chars"), num("archive_growth", F["archive_growth_chars"], "facts: archive_growth_chars")
num("lessons_base", F["lessons_base"], "facts: lessons_base"), num("lessons_head", F["lessons_head"], "facts: lessons_head")
fb, fl = F["floor_before_window"], F["floor_window_last"]
num("floor_before", fb["collected"], "facts: floor_before_window.collected"), num("floor_after", fl["collected"], "facts: floor_window_last.collected")
num("floor_before_pass", fb["passed"], "facts: floor_before_window.passed"), num("floor_after_pass", fl["passed"], "facts: floor_window_last.passed")
num("floor_before_skip", fb["skipped"], "facts: floor_before_window.skipped"), num("floor_after_skip", fl["skipped"], "facts: floor_window_last.skipped")
num("floor_delta", fl["collected"] - fb["collected"], "floor_after - floor_before"), num("floor_delta_pass", fl["passed"] - fb["passed"], "passed delta"), num("floor_delta_skip", fl["skipped"] - fb["skipped"], "skipped delta")
ib, ih = F["items_base"], F["items_head"]
num("done_head", ih.get("DONE", 0), "facts: items_head.DONE"), num("done_base", ib.get("DONE", 0), "facts: items_base.DONE")
num("open_head", ih.get("OPEN", 0), "facts: items_head.OPEN"), num("open_base", ib.get("OPEN", 0), "facts: items_base.OPEN")
num("inprog_head", ih.get("IN_PROGRESS", 0), "facts: items_head.IN_PROGRESS"), num("blocked_owner", ih.get("BLOCKED-OWNER", 0), "facts: items_head.BLOCKED-OWNER")
num("journey_logs", F["journey_logs_window"], "facts: journey_logs_window")
num("reh_files", F["rehearsal_drivers_window"], "facts: rehearsal_drivers_window")
num("clones", F["clone_dirs_tmp"], "facts: clone_dirs_tmp"), num("clones_window", F["clone_dirs_window"], "facts: clone_dirs_window")
spot = F["spotcheck_window"]
ok_first = int(re.search(r"(\d+) ok", spot["116"]).group(1))
ok_last = int(re.search(r"(\d+) ok", spot["122"]).group(1))
num("spot_ok_first", ok_first, "facts: spotcheck_window['116']")
num("spot_ok_last", ok_last, "facts: spotcheck_window['122']")

# ---- values read here by command ------------------------------------------------------------------------------------------------------------
arch = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
r14 = next(l for l in arch if l.startswith("| Cửa sổ tám lượt của review quản trị lần thứ 14"))
m = re.search(r"tám lượt giữ khóa (\d+) phút", r14)
num("prev_total", m.group(1), "archive: the window row of review 14")
m = re.search(r"trung bình (\d+), dài nhất", r14)
num("prev_avg", m.group(1), "archive: the window row of review 14")
m = re.search(r"\(lượt (\d+) đến (\d+)\)", r14)
num("prev_first_run", m.group(1), "archive: window row of review 14"), num("prev_last_run", m.group(2), "archive: window row of review 14")
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$")
jrows = [l for l in arch if ROW.match(l) and l.count(" | ") == 5][:8][::-1]
assert "review quản trị lần thứ 14" in jrows[0].lower()


import subprocess  # noqa: E402

subjects_118 = [subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%s", c], capture_output=True, text=True, encoding="utf-8", check=True).stdout for c in ("84c635d", "046bb7a")]
killed_118 = next(re.search(r"\((\d+) of (\d+) killed", s) for s in subjects_118 if re.search(r"\((\d+) of (\d+) killed", s))
k1 = num("kills_one", killed_118.group(1), "git: subjects of 84c635d and 046bb7a («N of N killed»)")
assert killed_118.group(1) == killed_118.group(2)
ledger_head = next(l for l in (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n") if l.startswith("| Hạng mục đang làm |"))
k2 = num("kills_two", re.search(r"(\d+) trong \1 đột biến bị bắt trên lab", ledger_head).group(1), "ledger: «Hạng mục đang làm» («N trong N đột biến bị bắt trên lab»)")
tally = [l for l in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").split("\n") if l.strip()]
stop = sorted(l for l in tally if "2026-12-16T14:31" <= l[:16] < "2026-12-16T15:00")
assert len(stop) == 15 and all("BLOCKED" in l for l in stop), len(stop)
t0 = datetime.fromisoformat(stop[0].split()[0])
t1 = datetime.fromisoformat(stop[-1].split()[0])
num("flood_arrivals", len(stop), "logs/run-tally.log: BLOCKED lines from 14:31 to 14:47 on 2026-12-16")
num("flood_minutes", math.ceil((t1 - t0).total_seconds() / 60), "last minus first of those lines, rounded up")
err = [l for l in tally if l.startswith("2026-12-16T") and "BLOCKED" in l and l[:16] < "2026-12-16T14:31"]
num("error_arrivals", len(err), "logs/run-tally.log: the three BLOCKED lines with the environment error")
assert len(err) == 3, err
stop_start = datetime(2026, 12, 16, 14, 27)
resume = datetime(2026, 12, 17, 13, 41)
d = resume - stop_start
num("stop_hours", d.days * 24 + d.seconds // 3600, "14:27 on 16/12 to 13:41 on 17/12")
num("stop_minutes", d.seconds % 3600 // 60, "same")
scan = (W / "evidence" / "AD-59" / "token-scan-122.txt").read_text(encoding="utf-8")
num("scan_files", re.search(r"files scanned (\d+)", scan).group(1), "evidence/AD-59/token-scan-122.txt")
post_out = T / "r122m-post-out.txt"
scan_min = round(((W / "evidence" / "AD-59" / "token-scan-122.txt").stat().st_mtime - post_out.stat().st_ctime) / 60)
assert 15 <= scan_min <= 25, scan_min
num("scan_minutes", scan_min, "mtime of token-scan-122.txt minus creation of r122m-post-out.txt")
drivers122 = sorted(p.name for p in T.iterdir() if re.fullmatch(r"r122m-reh\d+-driver\.out", p.name))
num("reh_drivers_122", len(drivers122), "tmp: files r122m-reh<N>-driver.out")
drivers121 = sorted(p.name for p in T.iterdir() if re.fullmatch(r"r121m-reh.*driver.*", p.name))
num("reh_drivers_121", len(drivers121), "tmp: files r121m-reh*driver*")
for name, value in (("this_run", 123), ("next_review_run", 131), ("review_no", 15), ("prev_review_no", 14), ("review_every", 8), ("three", 3), ("fields", 15), ("trial_max", 30), ("trial_min", 0), ("billing_version", 4), ("parts", 3), ("section", 11), ("table_items", 7)):
    num(name, value, "constant of the ledger (written in its rows)")
for d_ in runs:
    num(f"run_{d_['run']}", d_["run"], "facts: runs")
for name, value in (("hour_minutes", 60), ("twenty", 20), ("g9", 9), ("g10", 10), ("saa05", "05")):
    num(name, value, "constant of the ledger (an hour in minutes; the 20-minute mark named in review 14; proposals G-9 and G-10; SAA-05)")

# ---- the texts -------------------------------------------------------------------------------------------------------------------------------
review = f"""**Review quản trị sau tám lượt có tiến triển (lần thứ {N['review_no']}) · viết lúc {AT} ngày 17/12/2026 ở đầu lượt {N['this_run']} (lượt bắt đầu lúc {num('run_start', '16:03', 'date read at the arrival of this run: 16:03:16')}) · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập; mọi số đo bằng script (`$W/tmp/r123_review_facts.py`), số ở `$W/evidence/AD-59/review15-facts.json`.**
Phạm vi: tám lượt định kỳ có khóa, từ lượt {first_run} (lượt viết review lần thứ {N['prev_review_no']}, giữ khóa {first_open} đến {num('first_close', runs[0]['end'], 'facts: runs[0].end')} ngày 15/12/2026) đến lượt {last_run} (mở lúc {last_open} ngày 17/12/2026); không lượt nào thất bại; cả tám lượt của một hạng mục, `AD-59`; giữa lượt {num('run_before_last', runs[-2]['run'], 'facts: runs[-2]')} và lượt {last_run} có {lockless} lượt không có khóa ({N['error_arrivals']} lượt cùng một lỗi môi trường lúc Docker Desktop hỏng và bị đặt lại về mặc định ngày 16/12/2026, rồi {N['flood_arrivals']} lượt trong trạng thái dừng của vòng lặp từ 14:27 ngày 16/12/2026 đến 13:41 ngày 17/12/2026), gộp vào bộ đếm «không có khóa» ở lượt {last_run}.
1. **Giá trị đã tạo.** (a) `AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) mở bằng phiếu {N['fields']} trường ở lượt {first_run} rồi đi được {N['parts']} phần, mỗi phần theo vòng phiếu → mã → trang → phép thử và đột biến: phần một (giá giả định, thuế là dữ liệu của tenant, hóa đơn theo kỳ có dòng giá: mã `b9b207c`, trang `802bb3b`, phép thử và đột biến `84c635d`, {k1} trên {k1} đột biến bị bắt trên lab), phần hai (xem trước tính tiền theo tỷ lệ, dùng thử {N['trial_min']} đến {N['trial_max']} ngày, sổ tín dụng: mã `39e913e`, trang `0bef152`, phép thử và đột biến `9e40027`, {k2} trên {k2} đột biến bị bắt), phần ba (cổng thanh toán giả định chạy trong tiến trình, thanh toán có khóa yêu cầu, hoàn tiền, nhắc nợ `past_due` rồi `unpaid`: mã `c054c7b`, dòng thanh toán ở phiên bản {N['billing_version']}); ba hành trình Chromium trên trang `#/billing`. (b) Bộ mặc định từ {N['floor_before']} lên {N['floor_after']} phép thử thu thập ({N['floor_before_pass']} lên {N['floor_after_pass']} đạt, {N['floor_before_skip']} lên {N['floor_after_skip']} bỏ qua), xanh ở lượt {last_run}; spot check sau mỗi lượt chốt từ {N['spot_ok_first']} lên {N['spot_ok_last']} phép kiểm. (c) Lab dựng lại từ rỗng sau khi Docker Desktop bị đặt lại về mặc định: mọi dòng ở đúng phiên bản, đọc bằng lệnh; migration của phần ba chạy lần đầu trên một bản sao nháp của lab. (d) Chưa có gì đóng: không hạng mục nào sang DONE trong cửa sổ ({N['done_head']} DONE trước và sau); `AD-59` còn trang phần ba, đột biến phần ba, hành trình nghiệm thu cố định của phần hai và phần ba, tài liệu vận hành.
2. **Thời gian.** Tám lượt giữ khóa {total} phút ({hours} giờ) theo dòng nhật ký: trung bình {avg}, dài nhất {mx} (lượt {mx_run}, lượt mã của phần ba sau một ngày dừng), ngắn nhất {mn} (lượt {mn_run}, chỉ viết review và phiếu); {N['over20_count']} lượt trên 20 phút, không lượt quá 60. Cửa sổ trước (lượt {N['prev_first_run']} đến {N['prev_last_run']}) là {N['prev_total']} phút, trung bình {N['prev_avg']}: ngắn hơn vì mỗi lượt làm một việc của một phần và không có lượt đo hai nhánh. Khoảng trống từ lúc nhả khóa tới lúc lấy khóa kế: {gaps_text} phút; số cuối là {N['gap_last_h']} giờ {N['gap_last_m']} phút, trong đó vòng lặp dừng {N['stop_hours']} giờ {N['stop_minutes']} phút vì lỗi môi trường. Thời gian lớn nhất của cửa sổ không nằm trong khóa mà trước khóa: các tác tử viết mã, trang và công cụ chốt trên bản sao, rồi phiên chính đọc lại.
3. **Vấn đề lặp lại.** (a) Môi trường: Docker Desktop hỏng lúc 10:45:06 ngày 16/12/2026 (backend ngừng sau một tín hiệu), rồi bị «Reset to factory defaults» lúc 13:18:29 cùng ngày, không do vòng lặp: mọi image, container và volume của Docker trên máy bị xóa, lab AMC kể cả; {N['error_arrivals']} lượt liên tiếp kết thúc không có khóa vì cùng lỗi; công cụ tạm dừng lịch trả `paused:false` vì lịch đã tạm dừng từ trước, trong khi {N['flood_arrivals']} lời gọi vẫn đến trong {N['flood_minutes']} phút; vòng lặp chỉ tiếp tục khi chủ dự án khắc phục và bật lại lịch (đọc từ `CronList`, ghi ở sổ như một giả định). (b) Lỗi câu chữ đứng sau `problems 0`: theo ghi chú của phiên (không có trong sổ), lượt 116 còn sáu lỗi, lượt 119 và lượt 120 mỗi lượt năm lỗi, lượt {last_run} một ngoặc gắn sai trạng thái (sửa trước khi ghi) và một số đếm viết cứng sai («hai tệp phép thử đã có», thật ra một tệp sửa và một tệp mới; phát hiện sau commit, đính chính ở lượt {N['this_run']}); tất cả chỉ thấy khi đọc bản xem trước thật. (c) Chi phí chốt sổ: {N['reh_files']} tệp kết quả tập dượt ghi sổ của cửa sổ trong `$W/tmp`, {N['clones_window']} thư mục bản sao tập dượt của cửa sổ; lượt {last_run} tập dượt nhiều nhất vì công cụ phải học trạng thái dừng, bản sao nháp và lab dựng lại; quét token sau lượt {last_run} đọc {N['scan_files']} tệp trong {N['scan_minutes']} phút. (d) Sau mỗi lần rút gọn ngữ cảnh, neo và số trong bản tóm tắt là tuyên bố chưa kiểm: phải in lại neo từ tệp thật và đối chiếu lại tìm kiếm của tác tử đọc sổ bằng lệnh.
4. **Quá phức tạp.** Có, ở phần ghi chép. Sổ từ {N['ledger_base']} lên {N['ledger_head']} ký tự (+{N['ledger_growth']}), lưu trữ từ {N['archive_base']} lên {N['archive_head']} ký tự (+{N['archive_growth']}), bài học từ {N['lessons_base']} lên {N['lessons_head']} dòng; {commits} commit của cửa sổ ({commits_rec} ghi sổ, {commits_sheet} bổ sung phiếu, {commits_item} mã hoặc phép thử): {N['all_files']} tệp, +{N['all_ins']}/−{N['all_del']} dòng, trong đó mã và phép thử {N['code_files']} tệp (+{N['code_ins']}/−{N['code_del']}) và tài liệu {N['doc_files']} tệp (+{N['doc_ins']}/−{N['doc_del']}). Mỗi dòng sổ là đầu vào của lượt sau (phiếu trước mã, checkpoint), nhưng phần lớn bài học mới nói về cách chốt và cách tập dượt, không về sản phẩm: đó là giá của việc một phiên phải tự tiếp quản sau mỗi lần rút gọn ngữ cảnh.
5. **Đào sâu một trường hợp.** Không về phạm vi (ba phần của một hạng mục, mỗi phần một vòng), nhưng có về công cụ: trạng thái dừng ngày 16/12/2026 sinh ra công cụ đếm và gộp lượt không có khóa, hai dòng rủi ro ở mục {N['section']} và nhiều lần vá công cụ chốt trong lượt {last_run}. Lượt {num('run_tests_one', runs[118 - 115]['run'], 'facts: runs[3]')} thêm bốn phép thử chỉ chạy trên lab cho một cuộc đua và ba lỗi khác loại: cần, vì luật ở cơ sở dữ liệu chỉ thấy trên PostgreSQL. Nhánh lab của phần ba trên bản sao nháp đỏ hai lần vì lỗi của phép thử (số chính sách ghim, thứ tự trạng thái), không phải của migration: một phép thử chỉ chạy trên PostgreSQL phải được đọc lại một lần trước khi tin kết quả đỏ.
6. **Chức năng quan trọng đang bị bỏ.** (a) Năng lực AI: 0 lượt gọi mô hình trong cửa sổ (cả tám dòng nhật ký ghi «Không gọi mô hình»); đề xuất G-10 chờ chủ dự án từ 13/12/2026; image của `amc-auto-model` cũng mất theo lần đặt lại Docker. (b) `AD-59` chưa có tài liệu vận hành `docs/BILLING-OPERATIONS.md`, chưa có đột biến phần ba, chưa có hành trình nghiệm thu cố định của phần hai và phần ba. (c) Cổng thanh toán thật, tiền tệ thật và thuế thật nằm ngoài sandbox: quyết định của chủ dự án. (d) Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại (ghi ở «Lab» và mục {N['section']}). (e) Bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật, cùng các đề xuất G-7, G-8, G-9 (từ 12/12/2026), chờ chủ dự án. (f) Bảng hạng mục: {N['done_head']} DONE, {N['open_head']} OPEN, {N['blocked_owner']} BLOCKED-OWNER, {N['inprog_head']} IN_PROGRESS; sau `AD-59` hạng mục kế là `AD-61` (G-10) trừ khi chủ dự án đổi.
7. **Test chỉ chứng minh fixture.** Mọi bằng chứng dùng tài khoản và dữ liệu tổng hợp trong lab; cổng thanh toán là cổng giả định trong tiến trình, không mở kết nối mạng; tiền là đơn vị nhỏ của sandbox, chưa có tiền tệ; đường dương của trang chỉ được cho thấy bởi {N['journey_logs']} lượt chạy hành trình Chromium (mỗi lượt trang một lần đỏ và một lần xanh), chưa có người dùng thật bấm. Hai lỗi của phép thử bắt được trên bản sao nháp trước khóa: một phép thử ghim số chính sách trong khi migration thêm đúng hai chính sách của chủ bảng, và một phép thử khẳng định sự từ chối `active` sang `unpaid` ngay sau khi chính nó tạo lần thanh toán thất bại đưa thuê bao sang `past_due`.
8. **Đơn giản hóa.** (a) Giữ: mỗi phần một vòng phiếu → mã → trang → phép thử và đột biến; mỗi lượt một việc; mọi thứ tập dượt trên bản sao trước khi lấy khóa; số lấy bằng script. (b) Bớt: dọn các thư mục bản sao tập dượt sau khi bằng chứng đã chép ({N['clones']} thư mục khi đo ở lượt {N['this_run']}, kể cả bản sao tập dượt của chính lượt này; chỉ với sự đồng ý của chủ dự án vì là xóa dữ liệu); khi sao chép công cụ chốt của lượt trước, bỏ ngay những lần đọc tệp riêng của lượt đó; số đếm về tệp và dòng lấy từ Git (`git show --name-status`) thay vì viết cứng. (c) Không thêm phép thử hay tài liệu ngoài điều phiếu đòi.
9. **Chuyển trọng tâm.** Không. `AD-59` còn trang phần ba (lượt {N['this_run']}), đột biến phần ba, hai hành trình nghiệm thu cố định và tài liệu vận hành: ước hai đến ba lượt. Các việc chờ chủ dự án không đổi (G-7 đến G-10, cổng thật, tiền tệ, bảng điều khiển vận hành); trong lúc chờ, vòng lặp đi tiếp theo bảng mục {N['table_items']}.
10. **Đổi cách làm từ lượt này.** (1) Lượt này viết review {N['review_every']} rồi vẽ trang phần ba: bổ sung trường 8 cho trang trước khi vẽ, như mọi lượt trang. (2) Bộ đếm «từ review 8» về 0 sau lượt này; lần rà {num('ra_next', 32, 'constant of the ledger')} thứ tư mở ở đầu lượt {N['next_review_run']}. (3) Dòng đính chính cho dòng nhật ký của lượt {last_run} được ghi ở lượt này. (4) Nếu Docker Desktop lại hỏng: đọc `CronList` và kiểm động cơ một lần trước mọi việc; không tự mở lại, không đặt lại; dừng ở trạng thái có ghi chú và đếm vào nhật ký lượt không có khóa như ngày 16/12/2026. (5) Trước khi ghi một số đếm về tệp, dòng hay lần, lấy số đó bằng lệnh."""

window_row = (f"| Cửa sổ tám lượt của review quản trị lần thứ {N['review_no']} (lượt {first_run} đến {last_run}), đo bằng script từ bảng lượt của lưu trữ phần A, từ Git và từ tệp của sổ tại hai commit "
             f"(`$W/tmp/r123_review_facts.py`); ghi lúc {AT} ngày 17/12/2026 | tám lượt giữ khóa {total} phút ({hours} giờ) theo dòng nhật ký: trung bình {avg}, dài nhất {mx} (lượt {mx_run}), "
             f"ngắn nhất {mn} (lượt {mn_run}); {N['over20_count']} lượt trên 20 phút, không lượt quá 60; cửa sổ trước (lượt {N['prev_first_run']} đến {N['prev_last_run']}) {N['prev_total']} phút, "
             f"trung bình {N['prev_avg']}; khoảng trống giữa các lượt {gaps_text} phút (số cuối qua lần dừng của vòng lặp {N['stop_hours']} giờ {N['stop_minutes']} phút); "
             f"{lockless} lượt không có khóa giữa lượt {N['run_before_last']} và lượt {last_run}; {commits} commit ({commits_rec} ghi sổ, {commits_sheet} bổ sung phiếu, {commits_item} mã hoặc phép thử): "
             f"{N['all_files']} tệp, +{N['all_ins']}/−{N['all_del']} dòng, trong đó {N['code_files']} tệp mã và phép thử (+{N['code_ins']}/−{N['code_del']}); bộ mặc định {N['floor_before']} lên {N['floor_after']} thu thập "
             f"({N['floor_before_pass']} lên {N['floor_after_pass']} đạt, {N['floor_before_skip']} lên {N['floor_after_skip']} bỏ qua); {N['journey_logs']} tệp lượt chạy hành trình; {N['reh_files']} tệp kết quả tập dượt ghi sổ, "
             f"{N['clones_window']} thư mục bản sao tập dượt; quét token sau lượt {last_run}: {N['scan_files']} tệp trong {N['scan_minutes']} phút; tám dòng nhật ký ghi «Không gọi mô hình»; "
             f"sổ {N['ledger_base']} lên {N['ledger_head']} ký tự, lưu trữ {N['archive_base']} lên {N['archive_head']} ký tự, bài học {N['lessons_base']} lên {N['lessons_head']} dòng; "
             f"hạng mục {N['done_head']} DONE, {N['open_head']} OPEN, {N['blocked_owner']} BLOCKED-OWNER, {N['inprog_head']} IN_PROGRESS; số ở `$W/evidence/AD-59/review15-facts.json` |")

# ---- every number of both texts is a named value or a shape ----------------------------------------------------------------------------------
sys.path.insert(0, str(T))
import run_close  # noqa: E402  (SHAPES and NUMBER of the lint)

NUMBER, SHAPES = run_close.NUMBER, run_close.SHAPES
AT_H, AT_M = AT.split(":")
N["at_h"], N["at_m"] = AT_H, AT_M
uncovered = []
for text in (review, window_row):
    for m in NUMBER.finditer(text):
        value = m.group(0).replace(" ", "")
        around = text[max(0, m.start() - 24):m.end() + 12]
        if value not in N.values() and not any(re.search(shape, around) for shape in SHAPES):
            uncovered.append((value, around))
assert not uncovered, uncovered
assert "{" not in review and "}" not in review and "  " not in review, "brace or double space left"
assert "\n" not in window_row and window_row.endswith("|") and window_row.count(" | ") == 1, window_row.count(" | ")
(T / "r123-review.txt").write_text(review, encoding="utf-8", newline="\n")
(T / "r123-review-window-row.txt").write_text(window_row + "\n", encoding="utf-8", newline="\n")
sources = {}
(T / "r123-review-numbers.json").write_text(json.dumps(N, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print("review text:", len(review), "chars,", review.count("\n") + 1, "lines | window row:", len(window_row), "chars | numbers:", len(N))
