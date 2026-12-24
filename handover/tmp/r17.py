"""Run 17: the second eight-run review with its actions, then AD-36 opened with its brief. Usage: r17.py <repo> <W> [--dry]"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing  # noqa: E402
from run_docs_lib import git, load, num  # noqa: E402

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
LIMIT = 20  # minutes the automation prompt asks a run to stay within
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r17")
app, calls = c.automation("AD-36-automation-check.log")["app"], c.model_calls("AD-36-model-before.txt", "AD-36-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-11T(\d\d:\d\d)", c.log("AD-36-lock.txt")).group(1))["started"]
assert calls["used"] == 0, calls
flat = lambda text: text.replace("\r\n", "\n")
cells = lambda line: [cell.strip() for cell in line.split("|")[1:-1]]
span = lambda cell: (lambda a, b, x, y: (x * 60 + y) - (a * 60 + b))(*map(int, re.search(r"(\d\d):(\d\d) đến (\d\d):(\d\d)", cell).groups()))
comma = lambda value: f"{value:.2f}".replace(".", ",")

# --- the eight runs since the previous review: journal table, Git, evidence files ----------------------------------------------
runs = [cells(line) for line in flat(c.archive).split("\n") if line.startswith("| 2026-12-11,")]
window = [row for row in runs if re.search(r"\d\d:\d\d đến \d\d:\d\d", row[0]) and "ghi thêm" not in row[0]][:8]
durations = [span(row[0]) for row in window]
assert [row[1] for row in window] == ["AD-35", "AD-35", "AD-48", "AD-35", "AD-46", "AD-34", "AD-47", "AD-25"], [row[1] for row in window]
assert sum(durations) == 222, durations
newest, oldest = window[0][0].split(", ")[1], window[-1][0].split(", ")[1]
R_open = dict(newest_open=newest.split(" đến ")[0], oldest_open=oldest.split(" đến ")[0])
history = git(REPO, "rev-list", "--reverse", "ba98a5c..HEAD").splitlines()
names = {line[:7]: git(REPO, "show", "--name-only", "--format=", line).split() for line in history}
numstat = [line.split("\t") for line in git(REPO, "diff", "--numstat", "ba98a5c", "HEAD").splitlines()]
area = lambda name: next((a for a in ("app/", "migrations/", "tests/", "scripts/", "docs/") if name.startswith(a)), "other")
added, removed = Counter(), Counter()
for plus, minus, name in numstat:
    added[area(name)], removed[area(name)] = added[area(name)] + int(plus), removed[area(name)] + int(minus)
closing = ["ad25_close.py", "ad47_close.py", "ad34_close.py", "ad46_close.py", "ad35_close.py", "ad48_close.py", "ad35b_close.py", "ad35c_close.py"]
closing_lines = sum(len((W / "tmp" / name).read_text(encoding="utf-8").splitlines()) for name in closing)
deep = [row for row in window if row[1] in ("AD-35", "AD-48")]
bench = json.loads((W / "evidence" / "AD-35" / "cold" / "comparison.json").read_text(encoding="utf-8"))
cold, default = bench["all_totals"]["cold"], bench["all_totals"]["default"]
long_item, short_item = window[durations.index(max(durations))][1], window[durations.index(min(durations))][1]
R = c.fact(total=sum(durations), mean=round(sum(durations) / len(durations)), longest=max(durations), shortest=min(durations), over=sum(d > LIMIT for d in durations), limit=LIMIT,
           commits=len(history), docs_only=sum(all(name.startswith("docs/") for name in files) for files in names.values()), docs_files=sum(area(n) == "docs/" for _, _, n in numstat),
           app_files=sum(area(n) == "app/" for _, _, n in numstat), closing=len(closing), closing_lines=closing_lines, deep=len(deep), deep_minutes=sum(span(row[0]) for row in deep),
           briefs=len(bench["briefs"]) + len(bench["frozen_briefs"]), state_runs=cold["runs"], state_calls=cold["attempts"], need_edit=cold["needs_edit"],
           cold_same=cold["briefs_with_identical_returns"], cold_one=cold["briefs_with_one_input_version"], default_one=default["briefs_with_one_input_version"],
           default_same=default["briefs_with_identical_returns"], run_in=round(default["tokens_in"] / default["runs"]), run_out=round(default["tokens_out"] / default["runs"]),
           call_s=default["seconds_per_call"]["mean"], cold_call_s=cold["seconds_per_call"]["mean"], run_s=default["seconds_per_run"]["mean"], cold_run_s=cold["seconds_per_run"]["mean"], zero=0,
           newest=newest, oldest=oldest, **R_open,
           **{f"added_{key.rstrip('/')}": value for key, value in added.items()}, **{f"removed_{key.rstrip('/')}": value for key, value in removed.items()})

# --- AD-36: the machine measured again, the package, the ledger counters -----------------------------------------------------
hardware = c.log("AD-36-hardware.txt")
cpu = " ".join(re.sub(r"\((?:R|TM)\)", "", re.search(r"CPU: (.+?) \|", hardware).group(1)).split())
gpu = re.search(r"GPU: (.+?) \|", hardware).group(1)
package = flat(load(REPO / "docs", "AMC-DECISION-PACKAGES.md"))
xd02 = package[package.index("## XD-02 ·"):package.index("## Số đo máy phát triển")]
machine = package[package.index("## Số đo máy phát triển"):]
table = [line for line in xd02.split("\n") if line.startswith("|")]
P = c.fact(fields=len(table) - 2, options=len(re.findall(r"(?<![A-Za-z])([A-F])\. ", next(line for line in table if line.startswith("| Phương án |")))), brief_fields=15, budget=0)
H = c.fact(hardware=hardware, ram=re.search(r"RAM GB: ([\d.]+)", hardware).group(1).replace(".", ","), free=re.search(r"free GB ([\d.]+)", hardware).group(1).replace(".", ","),
           before_time=re.search(r"lúc (\d\d:\d\d)", machine).group(1), free_before=re.search(r"còn (\d+,\d) GB trống", machine).group(1),
           vram=int("".join(re.search(r"(\d) (\d{3}) MiB", machine).groups())), model_mb=round((REPO / "models" / "workforce.gguf").stat().st_size / 1048576))
ledger = flat(c.ledger)
status = Counter(m.group(1) for line in ledger.split("\n") if line.startswith("| AD-") for m in [re.search(r"\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER) \|$", line)] if m)
assert sum(status.values()) == 52, status
I = c.fact(items=sum(status.values()), done=status["DONE"], opened=status["OPEN"] - 1, in_progress=status["IN_PROGRESS"] + 1, blocked=status["BLOCKED-OWNER"])
F = c.fact(floor=[int(x) for x in re.search(r": (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", next(line for line in ledger.split("\n") if line.startswith("| Sàn test |"))).groups()])

# --- the lessons leave the ledger for their own file --------------------------------------------------------------------------
checkpoint = next(line for line in ledger.split("\n") if line.startswith("**Checkpoint cho lượt kế (ghi lúc "))
body = checkpoint[checkpoint.index("Bài học cần giữ:") + len("Bài học cần giữ:"):checkpoint.index("Điều kiện cần kiểm đầu lượt:")].strip().rstrip(".")
parts = re.split(r"; \((\d+)\) ", body)
old_lessons = [parts[0][4:]] + parts[2::2]
assert len(old_lessons) == 29 and [int(x) for x in parts[1::2]] == list(range(2, 30))
lower = sum(text[0].islower() for text in old_lessons)
old_lessons = [text[0].upper() + text[1:] for text in old_lessons]  # items that stood mid-sentence start lower-case in the ledger
kept_tail = checkpoint[checkpoint.index("Điều kiện cần kiểm đầu lượt:"):].rstrip()
c.lesson_rows = ["# AMC · Bài học của vòng tự động", "",
                 "Bài học do chính vòng tự động ghi lại sau khi trả giá bằng thời gian; mỗi bài một dòng, đánh số liên tục. Bài học là ghi chú của người làm, không phải quy tắc: quy tắc ở `AGENTS.md` và ở "
                 f"[sổ điều hành](AMC-AUTO-DEV-LEDGER.md). Bài (1) đến ({len(old_lessons)}) chuyển nguyên văn từ dòng «Checkpoint» của sổ ở lượt 17 ngày 11/12/2026 (chỉ viết hoa chữ cái đầu của {c.fact(capitalised=lower)['capitalised']} bài), chưa rà lại lời; "
                 "bài kế tiếp ghi thẳng vào đây. Sổ giữ một con trỏ tới tệp này.", ""] + [f"{n}. {text}" for n, text in enumerate(old_lessons, 1)]
for text in ("Số trong chữ ghi vào sổ chỉ là biến lấy từ tệp hoặc Git; dụng cụ chốt `run_close.py` từ chối ghi khi thấy một con số không rõ nguồn.",
             "Không viết script chốt mới cho từng lượt: dùng `run_close.py` (thao tác và kiểm tra viết một lần), script của lượt chỉ chứa số liệu và chữ.",
             "Mỗi cam kết ghi ở review phải có việc làm ngay trong cùng lượt: review lúc 19:04 ngày 11/12/2026 cam kết bớt script chốt mà tám lượt sau vẫn có tám script chốt mới.",
             "Sau khi sửa một script bằng nhiều lần sửa, kiểm cú pháp bằng `py_compile` và đọc lại tệp trước khi chạy.",
             "Trước khi viết «N lần liên tiếp» hay «mọi lần», đếm từ log hoặc từ tệp bằng chứng."):
    c.lesson(text)
N, K = c.fact(lessons=len(old_lessons) + len(c.lessons), old=len(old_lessons)), {"ck_len": len(checkpoint)}
c.fact(**K)
new = f"Ba việc làm ngay trong lượt này: dụng cụ chốt dùng chung `$W/tmp/run_close.py` (kiểm mọi con số trong chữ mới); {N['old']} bài học chuyển sang `docs/AMC-AUTO-DEV-LESSONS.md`; dừng đo benchmark trên model 0,5B."

# --- ledger ----------------------------------------------------------------------------------------------------------------
c.tail("| Milestone |", "Kế tiếp review quản trị 8 lượt → `AD-36` (mục 9)", f"Review quản trị sau tám lượt có tiến triển viết ở lượt {at} (lưu trữ phần A). `AD-36` đang làm: hoàn tất gói XD-02 với số đo của AD-25 và AD-35. Sau AD-36: M3 (mục 9)")
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | `AD-36` (IN_PROGRESS, mở lúc {at}): hoàn tất gói XD-02 «model mạnh hơn và phần cứng» trong `docs/AMC-DECISION-PACKAGES.md`: số đo nền của model hiện tại, giá hiện hành có nguồn, chi phí từng phương án. "
         f"Lượt này làm review quản trị sau tám lượt có tiến triển, mở phiếu và ghi số đo nền; việc tra giá chuyển sang lượt kế. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
kept = c.rows[c._line("| Việc kế |")]
kept = kept[kept.index("Kế thừa:"):].rstrip()[:-1].rstrip()
c.replace("| Việc kế |", f"| Việc kế | AD-36 tiếp tục, không gọi mô hình. (1) Tra giá hiện hành có nguồn, ghi ngày tra vào lưu trữ phần C: API theo token (trang giá chính thức), trọng số cục bộ (kích thước, giấy phép, yêu cầu bộ nhớ), phần cứng nếu cần. "
         f"(2) Tính chi phí một lần chạy WF-03 của từng phương án từ token đã đo, giả định ghi rõ. (3) Hoàn tất {P['fields']} trường của XD-02 trong `docs/AMC-DECISION-PACKAGES.md`; dòng «Rủi ro» và «Chi phí» viết lại theo số đo máy mới (còn {H['free']} GB đĩa trống, không phải {H['free_before']} GB); nội dung gói chỉ chuẩn bị, dòng ở mục 10 thuộc chủ dự án. "
         f"(4) Script kiểm mọi số dẫn lại khớp tệp bằng chứng; ghi một câu vào «Chờ chủ dự án». Xong thì M3 (AD-04 rồi AD-05). Việc khả thi khác theo thứ tự bảng mục 7: phần đo của AD-51, AD-37, AD-38. Chờ chủ dự án: AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). {kept} |")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-11, {started} đến {at}: review quản trị sau tám lượt có tiến triển (lần thứ hai; lưu trữ phần A, ngay trên review lần trước), rồi mở `AD-36`. "
         f"Review: tám lượt dùng {R['total']} phút (trung bình {R['mean']}, dài nhất {R['longest']} ở {long_item}, ngắn nhất {R['shortest']} ở {short_item}); {R['over']} trong tám lượt vượt mốc {R['limit']} phút của lời gọi. "
         f"{R['commits']} commit kể từ `ba98a5c`, {R['docs_only']} trong đó chỉ sửa tài liệu; `app/` thêm {R['added_app']} bớt {R['removed_app']} dòng ở {R['app_files']} tệp. Việc review lần trước cam kết (bớt script chốt mới) không được làm: {R['closing']} script chốt mới, {num(R['closing_lines'])} dòng. {new} "
         f"AD-36: mở phiếu {P['brief_fields']} trường ở mục 8; đo lại thông số máy (`$W/logs/AD-36-hardware.txt`: CPU {cpu}, RAM {H['ram']} GB, GPU {gpu}, còn {H['free']} GB đĩa trống); việc tra giá chưa làm. "
         f"Không gọi mô hình ({calls['before']} trước, {calls['after']} sau); không đổi mã; bộ mặc định không chạy lại. Lịch: ứng dụng báo `enabled` {app['enabled']}, trạng thái `{app['status']}` |")
c.replace("| Lịch |", f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {app['checked']}). Ứng dụng báo `enabled` {app['enabled']}, trạng thái `{app['status']}` (hai lượt kiểm gần nhất đều thế). "
         f"Mười bảy lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt này, review kế tiếp sau tám lượt có tiến triển nữa |")
c.swap("| Sàn test |", "lượt 23:01 không đổi mã nên không chạy lại", f"các lượt từ 23:01 đến {at} không đổi mã nên không chạy lại")
c.swap("| Sàn test |", "từ đó đến lượt 23:01 không lượt nào", f"từ đó đến lượt {at} không lượt nào")
c.replace("**Checkpoint cho lượt kế (ghi lúc ", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày 11/12/2026).** Việc ưu tiên: `AD-36` tiếp tục theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-36`. Bắt đầu bằng: đọc dòng «Việc kế», phiếu AD-36 ở mục 8, "
         f"gói XD-02 trong `docs/AMC-DECISION-PACKAGES.md`, review lúc {at} ở phần A của lưu trữ. Việc của lượt: tra giá có nguồn, tính chi phí, hoàn tất {P['fields']} trường của XD-02; không gọi mô hình (ngân sách {P['budget']} lượt). "
         "Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; máy chủ mô hình giữ bộ nhớ đệm prompt và buộc đầu ra theo thứ tự thuộc tính của schema. "
         f"Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md) ({N['lessons']} bài học tính đến lượt này); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. {kept_tail}")
c.counters(17, 17, 0, 5, 1, 17, f"Sau một lần review 8; review gần nhất ở đầu lượt {at} ngày 11/12/2026")
c.tail("| AD-36 |", "Gói 11 trường đủ số đo; một dòng ở mục 10 | OPEN", f"Gói {P['fields']} trường đủ số đo; một dòng ở mục 10. Lượt {at}: mở phiếu ở mục 8; ghi số đo nền và thông số máy; việc tra giá chưa làm | IN_PROGRESS")
c.swap("**M2 · Năng lực AI: đo thật và quyết định model.**", "`AD-51` mở) → `AD-36`.", f"`AD-51` mở) → `AD-36` (đang làm từ lượt {at}).")
c.replace("| Hạng mục của vòng tự động |", f"| Hạng mục của vòng tự động | {I['items']} hạng mục (AD-00 đến AD-51): DONE {I['done']}, OPEN {I['opened']}, IN_PROGRESS {I['in_progress']} (AD-36), BLOCKED {I['blocked']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Kế tiếp |", f"| Kế tiếp | AD-36 (tra giá có nguồn, hoàn tất gói XD-02; không gọi mô hình), rồi M3 (AD-04 → AD-05). Chờ chủ dự án: AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
c.note("Nhật ký lượt (A), quyết định (B)", "Bài học của vòng tự động ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md).")

# --- the brief of AD-36 ------------------------------------------------------------------------------------------------------
c.add_brief([f"### AD-36 · Gói XD-02 «model mạnh hơn và phần cứng» với số đo của AD-25 và AD-35", "",
    "Ưu tiên bậc 4, milestone M2. Dùng số đo của AD-25 (đã đóng) và AD-35 (đã đo đủ tám brief ở hai trạng thái máy chủ; phần còn lại chờ chủ dự án). Rủi ro: giá và thông số tra trên mạng đổi theo thời gian nên phải ghi ngày tra và nguồn; "
    "không chạy được model mạnh hơn trong phạm vi quyền hiện có, nên mọi so sánh chất lượng với model lớn hơn là dự đoán và phải ghi rõ là dự đoán.", "",
    "| Trường | Nội dung |", "|---|---|",
    "| 1. Task ID | AD-36. Khóa lượt lấy với mã `AD-36`. |",
    f"| 2. Background | Gói XD-02 trong `docs/AMC-DECISION-PACKAGES.md` là bản nháp với {P['options']} phương án (A giữ model 0,5B; B model 7B cục bộ; C từ 14B trên máy này; D API; E thuê máy GPU; F kết hợp), đề xuất B, chờ số đo của AD-25 và AD-35. "
    f"Số đo đã có trên {R['briefs']} brief WF-03, mỗi trạng thái máy chủ {R['state_runs']} lần chạy và {R['state_calls']} lượt gọi: {R['need_edit']}/{R['state_runs']} bản đầu phải sửa; trạng thái mặc định cho {R['default_one']}/{R['briefs']} brief một phiên bản đầu vào ở cả ba vai và {R['default_same']}/{R['briefs']} brief trả về y hệt, "
    f"trạng thái tắt bộ nhớ đệm {R['cold_one']}/{R['briefs']} và {R['cold_same']}/{R['briefs']}; mỗi lần chạy khoảng {num(R['run_in'])} token vào và {num(R['run_out'])} token ra; mỗi lượt gọi trung bình {comma(R['call_s'])} giây ở trạng thái mặc định và {comma(R['cold_call_s'])} giây khi tắt bộ nhớ đệm. |",
    "| 3. Business objective | Chủ dự án quyết được có nên đổi model và có cần phần cứng không, dựa trên số đo thật của model hiện tại, chi phí các phương án tính từ giá đã tra có nguồn, và một tiêu chí nghiệm thu đo được; người dùng (chủ doanh nghiệp, agency) nhận tài liệu không phải làm lại. |",
    "| 4. Canonical references | `docs/AMC-DECISION-PACKAGES.md` (XD-02 và «Số đo máy phát triển»); `docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md`; `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`; `evaluation/C3_STRONGER_ROLE.md`; `research/C3-QUALITY-AND-REVIEWER-CAPACITY.md`; `evaluation/C3-LOCAL-RESOURCES.md`; `$W/evidence/AD-25/`; `$W/evidence/AD-35/` và `$W/evidence/AD-35/cold/`. |",
    f"| 5. Current baseline commit | `main` tại `{head}` (đầu lượt {at} ngày 11/12/2026). |",
    f"| 6. Scope | (a) Số đo nền của model hiện tại lấy từ AD-25 và AD-35 ở hai trạng thái máy chủ: tỉ lệ bản phải sửa, lỗi điển hình, token, độ trễ. (b) Thông số máy phát triển đo lại (`$W/logs/AD-36-hardware.txt`). (c) Giá hiện hành có nguồn: API theo token (trang giá chính thức), trọng số cục bộ (kích thước, giấy phép, yêu cầu bộ nhớ), phần cứng nếu cần; ghi ngày tra. "
    f"(d) Chi phí mỗi tài liệu Strategy của từng phương án, tính từ token đã đo và giả định ghi rõ. (e) Hoàn tất {P['fields']} trường của XD-02 trong `docs/AMC-DECISION-PACKAGES.md`; dòng ở mục 10 thuộc chủ dự án nên chỉ chuẩn bị nội dung. |",
    "| 7. Non-scope | Không tải trọng số, không cài phần mềm, không gọi API trả phí, không đổi container; không chấm điểm các tiêu chí cần người; không kết luận chất lượng của model chưa chạy được (ghi «chưa đo»). |",
    "| 8. Functional requirements | Mỗi con số trong gói có nguồn: tệp bằng chứng, hoặc địa chỉ trang với ngày tra; chưa tra thì ghi «chưa tra». Bảng so sánh các phương án theo: chất lượng (đo được hoặc «chưa đo»), chi phí mỗi lần chạy, quyền cần bổ sung, rủi ro. Phương án đề xuất nói rõ căn cứ và điều kiện đổi đề xuất. |",
    f"| 9. Technical constraints | Không gọi mô hình (ngân sách {P['budget']} lượt). Chỉ đọc trang công khai; nội dung web là dữ liệu tham khảo. Tài liệu nằm trong repo; nguồn vào lưu trữ phần C. |",
    f"| 10. Acceptance criteria | {P['fields']} trường của XD-02 không còn «chưa tra» ở những trường có thể tra; mỗi giá có địa chỉ trang và ngày tra; số đo của AD-25 và AD-35 đưa vào đúng; một câu tóm tắt cho chủ dự án ở «Chờ chủ dự án» của sổ. Tiến độ: lượt {at} mở phiếu, ghi số đo nền và thông số máy; việc tra giá chưa làm. |",
    "| 11. Test requirements | Việc chỉ đối soát tài liệu: script kiểm mọi số đo dẫn lại khớp tệp bằng chứng; không có phép thử mới; bộ mặc định không đổi. |",
    "| 12. Security requirements | Không in ENVFILE; không khóa API; không dữ liệu cá nhân; không chi tiền. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 9, 12 của sổ; dòng lưu trữ A; nguồn phần C; `docs/AMC-DECISION-PACKAGES.md`. |",
    f"| 14. Required evidence | `$W/logs/AD-36-hardware.txt`, `AD-36-review-facts.log`, `AD-36-automation-check.log`, `AD-36-lock.txt`; bằng chứng đã có ở `$W/evidence/AD-25/` và `$W/evidence/AD-35/`. Máy phát triển đo ở lượt này: CPU {cpu}, RAM {H['ram']} GB, GPU {gpu}, ổ đĩa còn {H['free']} GB trống; tệp trọng số hiện tại khoảng {H['model_mb']} MB. |",
    "| 15. Stop, rollback, handoff | Dừng khi hết thời gian ở trạng thái nhất quán (IN_PROGRESS); hoàn nguyên bằng `git checkout`. Xong thì chuyển sang hạng mục kế theo mục 9. |", ""])

# --- archive ---------------------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-11, {started} đến {at} | AD-36 | Review quản trị sau tám lượt có tiến triển (lần thứ hai), rồi mở AD-36. Review: tám lượt dùng {R['total']} phút, trung bình {R['mean']}, {R['over']} lượt vượt {R['limit']} phút; {R['commits']} commit ({R['docs_only']} chỉ sửa tài liệu); "
    f"việc review lần trước cam kết về script chốt không được làm ({R['closing']} script mới, {num(R['closing_lines'])} dòng). {new} AD-36: mở phiếu {P['brief_fields']} trường ở mục 8 với số đo nền của AD-25 và AD-35; thông số máy đo lại (còn {H['free']} GB đĩa trống). "
    f"Không gọi mô hình ({calls['before']} trước, {calls['after']} sau), không đổi mã. | commit của lượt này | Bộ mặc định không chạy lại vì không đổi mã: sàn vẫn {F['floor'][0]} phép thử thu thập, {F['floor'][1]} đạt, {F['floor'][2]} bỏ qua trên cây `b10ce4e` | "
    f"AD-36: tra giá hiện hành có nguồn, tính chi phí, hoàn tất {P['fields']} trường của XD-02; sau đó M3 (AD-04, AD-05) |")
c.decision(f"| 2026-12-11 | Dùng chung một dụng cụ chốt (`$W/tmp/run_close.py`): thao tác và phép tự kiểm viết một lần; script của mỗi lượt chỉ chứa số liệu và chữ; mọi con số trong chữ mới phải là số lấy từ tệp hoặc Git, nếu không dụng cụ từ chối ghi | "
    f"Review lần thứ hai thấy cam kết ở mục 8, điểm (b) của review lúc 19:04 không được làm: tám lượt sau đó có {R['closing']} script chốt mới, {R['closing_lines']} dòng, và gần như mọi lỗi của lượt sinh ở khâu chốt | "
    "Giữ cách cũ (script mới mỗi lượt); hoặc chỉ có thư viện hàm như review lần trước đề nghị (đã theo, không đủ: phần kiểm vẫn phải viết lại mỗi lượt) | Dụng cụ chung sai thì sai lặp lại ở mọi lượt: phải xem trước và đọc lại bản xem trước; dụng cụ nằm ngoài repo nên phải vào thư mục sao lưu | Vòng tự động, trong thẩm quyền |")
c.decision(f"| 2026-12-11 | Bài học của vòng tự động chuyển khỏi dòng «Checkpoint» của sổ sang `docs/AMC-AUTO-DEV-LESSONS.md`; sổ chỉ giữ con trỏ | Dòng Checkpoint dài {num(K['ck_len'])} ký tự với {N['old']} bài học và phải đọc lại mỗi lượt; thêm bài học nữa thì không đọc hết | "
    f"Xóa bài học cũ (mất lịch sử); giữ nguyên và chỉ thêm (dòng càng dài) | Bài (1) đến ({N['old']}) chuyển nguyên văn, chưa rà lại lời; tệp mới nằm trong repo nên vào commit | Vòng tự động, trong thẩm quyền |")
c.decision(f"| 2026-12-11 | Dừng đo benchmark trên model 0,5B; sau AD-36 làm M3 (AD-04 rồi AD-05), kế đến các hạng mục dặm cuối của M1 theo thứ tự bảng mục 7 | "
    f"{R['deep']} lượt (AD-35, AD-48) dùng {R['deep_minutes']} phút đo một model chỉ để trình diễn; kết quả đã đủ cho ba câu hỏi đặt ra (cổng AD-46, độ ổn định, nguyên nhân); phần còn lại của AD-35 chờ chủ dự án | "
    "Đo tiếp các brief còn lại trên model 0,5B (thêm số đo cho một model không dùng ngoài lab) | Chưa có số đo chất lượng của model ứng viên; quyết định XD-02 phải dựa trên giá, yêu cầu phần cứng và lý lẽ, còn chất lượng để «chưa đo» | Vòng tự động, trong thẩm quyền |")
c.source(f"| 2026-12-11 | Thông số máy phát triển đo lại cho gói XD-02 | Máy phát triển đọc bằng lệnh hệ thống ở lượt này (`$W/logs/AD-36-hardware.txt`); so với bảng «Số đo máy phát triển» trong `docs/AMC-DECISION-PACKAGES.md` (đo lúc {H['before_time']}) | "
    f"Cao cho CPU, RAM, tên GPU; bộ nhớ adapter thì WMI chỉ báo được tới 4 GB nên không dùng; chỗ trống của đĩa đổi theo thời gian | Còn {H['free']} GB đĩa trống (bảng trong repo ghi {H['free_before']} GB lúc {H['before_time']}); RAM {H['ram']} GB; GPU {gpu} ({num(H['vram'])} MiB theo bảng trong repo) | "
    "AD-36: dòng «Rủi ro» và «Chi phí» của XD-02 viết lại theo số mới khi hoàn tất gói |")
c.measure(f"| Tám lượt có tiến triển sau review lúc 19:04 ngày 11/12/2026 (bảng lượt phần A; Git từ `ba98a5c` đến `{head}`) | {R['total']} phút, trung bình {R['mean']}, dài nhất {R['longest']}, ngắn nhất {R['shortest']}; {R['over']} trong tám lượt vượt {R['limit']} phút. "
    f"{R['commits']} commit, trong đó {R['docs_only']} chỉ sửa tài liệu ({R['docs_files']} tệp `docs/` đổi). Dòng thêm và bớt: `app/` {R['added_app']} và {R['removed_app']} ({R['app_files']} tệp); `tests/` {R['added_tests']} và {R['removed_tests']}; `scripts/` {R['added_scripts']} và {R['removed_scripts']}; "
    f"`migrations/` {R['added_migrations']} và {R['removed_migrations']}; `docs/` {R['added_docs']} và {R['removed_docs']}. Script chốt mới ở `$W/tmp`: {R['closing']} tệp, {num(R['closing_lines'])} dòng. |")
c.review([f"**Review quản trị sau tám lượt có tiến triển (lần thứ hai) · viết lúc {at} ngày 11/12/2026 ở đầu lượt AD-36 · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**", "",
    f"Phạm vi: tám lượt định kỳ có tiến triển gần nhất trong bảng lượt, từ lượt mở lúc {R['oldest_open']} đến lượt mở lúc {R['newest_open']}. Số lấy bằng script từ bảng lượt, từ Git (`ba98a5c` đến `{head}`) và từ tệp bằng chứng; script ở `$W/tmp/r17.py`, kết quả ghi ở dòng đo phần D.", "",
    f"1. **Giá trị đã tạo.** (a) Một sửa lỗi sản phẩm có phép thử: bản dựng Strategy lấy đúng thứ tự trường của gợi ý (AD-46), `app/` thêm {R['added_app']} bớt {R['removed_app']} dòng ở {R['app_files']} tệp. "
    f"(b) Dụng cụ đo dùng lại được: hành trình đo ghi trạng thái máy chủ của từng lượt gọi, dựng lại thân yêu cầu, so sánh hai phiên. (c) Số đo thật của model trình diễn 0,5B: trên {R['briefs']} brief WF-03, mỗi trạng thái máy chủ {R['state_runs']} lần chạy và {R['state_calls']} lượt gọi, {R['need_edit']}/{R['state_runs']} bản đầu phải sửa; "
    f"trạng thái mặc định cho {R['default_same']}/{R['briefs']} brief trả về y hệt, trạng thái tắt bộ nhớ đệm prompt {R['cold_same']}/{R['briefs']}; mỗi lần chạy khoảng {num(R['run_in'])} token vào và {num(R['run_out'])} token ra. "
    "(d) Hai nguyên nhân đo được của «cùng một yêu cầu, khác đầu ra»: bộ nhớ đệm prompt của máy chủ và thứ tự thuộc tính của schema trong thân yêu cầu; trạng thái tham chiếu là tắt bộ nhớ đệm. "
    f"(e) Phát hiện AD-49: mười trong hai mươi lăm brief holdout WF-03 bị từ chối ở đầu vào. Chưa có: năng lực AI có bằng chứng (số vai đạt nhờ AI vẫn bằng {R['zero']}); giá trị cho người dùng thật; quyết định model (XD-02).", "",
    f"2. **Thời gian.** Tám lượt dùng {R['total']} phút theo giờ ghi ở bảng lượt; trung bình {R['mean']}, dài nhất {R['longest']} ({long_item}), ngắn nhất {R['shortest']} ({short_item}); {R['over']} trong tám lượt vượt mốc {R['limit']} phút của lời gọi. "
    f"{R['commits']} commit kể từ `ba98a5c`, trong đó {R['docs_only']} chỉ sửa tài liệu. Dòng thêm và bớt: `app/` {R['added_app']} và {R['removed_app']}; `tests/` {R['added_tests']} và {R['removed_tests']}; `scripts/` {R['added_scripts']} và {R['removed_scripts']}; `docs/` {R['added_docs']} và {R['removed_docs']} ở {R['docs_files']} tệp.", "",
    f"3. **Vấn đề lặp lại.** (a) Việc cam kết ở mục 8, điểm (b) của review lúc 19:04 (bớt script ghi sổ mới) không được làm: tám lượt sau đó có {R['closing']} script chốt mới, {num(R['closing_lines'])} dòng, và gần như mọi lỗi của lượt sinh ở đó (chỗ giữ chưa điền, khoảng trắng đôi, câu dính nhau, ngoặc chưa đóng). "
    "(b) Kết luận viết trước khi script kiểm: nói sai rằng máy chủ không có `/props` (đã sửa ở dòng lượt kế); ghi «cả ba brief» trong khi chỉ một brief khớp và «ba lượt liên tiếp» trong khi là hai (hai lỗi sau bắt được khi đọc bản xem trước). "
    "(c) Sửa nhiều lần trong một lô: một lần để lại tên chưa định nghĩa, một lần để lại ngoặc chưa đóng. (d) Một câu trả lời của mô hình bị mất do lỗi script (lượt 22:15).", "",
    f"4. **Quá phức tạp.** Có, ở dòng Checkpoint của sổ: {num(K['ck_len'])} ký tự với {N['old']} bài học, đọc lại mỗi lượt. Đã làm trong lượt này: bài học chuyển sang `docs/AMC-AUTO-DEV-LESSONS.md`, sổ chỉ giữ con trỏ.", "",
    f"5. **Đào quá sâu một trường hợp.** Có: {R['deep']} lượt (AD-35 và AD-48) dùng {R['deep_minutes']} phút đo benchmark trên model 0,5B chỉ để trình diễn. Kết quả đã đủ cho ba câu hỏi đặt ra (cổng AD-46, độ ổn định, nguyên nhân). "
    "Dừng đo model này từ lượt này; lần đo kế tiếp chỉ khi có model ứng viên thật, sau quyết định XD-02.", "",
    "6. **Chức năng quan trọng đang bị bỏ.** (a) Văn phong bản cho khách vẫn như báo cáo nội bộ. (b) Vòng khách duyệt hoặc từ chối bản bàn giao (AD-42). (c) Phép thử âm ở cấp SQL cho chính sách khối kế hoạch (AD-04, AD-05). "
    "(d) Hạng mục dặm cuối của M1: AD-39, AD-40, AD-41 (kiểm `tests/check_*` với lược đồ 27), AD-44 với AD-45. (e) Gói XD-02 chưa có giá (mở ở lượt này).", "",
    f"7. **Test chỉ chứng minh fixture.** (a) Benchmark WF-03 đi bằng đường fixture với tài khoản thử: chứng minh đường đi của dữ liệu trên model 0,5B, không chứng minh năng lực AI. (b) Các phép thử `browser_*` nằm ngoài bộ mặc định. "
    f"(c) {F['floor'][2]} phép thử của bộ mặc định bỏ qua trên SQLite. (d) Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi {R['app_files']} tệp `app/` của AD-46 (ghi ở dòng «Sàn test» của sổ; gắn với AD-44).", "",
    f"8. **Đơn giản hóa được.** (a) Dụng cụ chốt dùng chung, thay script mới mỗi lượt (làm ở lượt này). (b) Tách bài học khỏi sổ (làm ở lượt này). (c) Gộp AD-44 và AD-45 thành một câu hỏi về hợp đồng nâng cấp, như review lần trước đề nghị (chưa làm). "
    f"(d) Lượt này cũng vượt mốc {R['limit']} phút: review, dựng dụng cụ chung và chuyển bài học làm chung một lượt; lần sau chỉ phải viết chữ.", "",
    "9. **Có cần chuyển trọng tâm.** Không đổi hướng: giữ thứ tự chủ dự án đã duyệt (M1, M2, M3). Sau AD-36, phần làm được của M2 tạm đủ; trong lúc chờ chủ dự án quyết AD-35, AD-49, AD-50, AD-51 và XD-02 thì làm M3 (AD-04 rồi AD-05), kế đến các hạng mục dặm cuối của M1 theo thứ tự bảng mục 7.", "",
    "10. **Đổi cách làm từ lượt này.** (1) Không viết script chốt mới: dùng `$W/tmp/run_close.py`, lượt này là lượt đầu. (2) Mọi con số trong chữ mới lấy từ tệp hoặc Git; dụng cụ từ chối ghi khi gặp số không rõ nguồn. "
    "(3) Mỗi cam kết ở review phải có việc làm trong cùng lượt; lần này có ba việc: dụng cụ chốt, tệp bài học, dừng đo model trình diễn. (4) Sau nhiều lần sửa trong một lô: kiểm cú pháp rồi đọc lại tệp trước khi chạy.", ""])

print(c.write())
