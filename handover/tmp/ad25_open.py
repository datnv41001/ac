"""Open the ninth scheduled run: write the management review to archive part A, reset the review counter and open AD-25.

Usage: ad25_open.py <repo> <AT> [--dry]
Run when the tree is clean at 2400eae and no model call has been made in this run.
"""

import re
import subprocess
import sys
from pathlib import Path

DRY = "--dry" in sys.argv[3:]
REPO = Path(sys.argv[1])
AT = sys.argv[2]
BEFORE = "2400eae"
WORDS = {4: "bốn", 5: "năm", 6: "sáu", 8: "tám"}


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True, encoding="utf-8").stdout


def load(name):
    with open(REPO / name, newline="") as handle:
        return handle.read()


def head_text(name):
    return git("show", f"HEAD:{name}")


def save(name, text):
    old = set(head_text(name).splitlines())
    for line in text.splitlines():
        assert not line.startswith("|") or line.endswith("|"), line[:80]
        # A lower-case placeholder left on a new or changed line means a literal lost its f prefix.
        if line not in old:
            assert not re.search(r"\{[a-z_]+\}", line), line[:120]
    if not DRY:
        with open(REPO / name, "w", newline="") as handle:
            handle.write(text)


def eol_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def row_index(rows, prefix):
    found = [i for i, line in enumerate(rows) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def replace_row(rows, prefix, new):
    rows[row_index(rows, prefix)] = new


def num(value):
    return f"{int(value):,}".replace(",", " ")


# --- facts ------------------------------------------------------------------------------------
assert git("rev-parse", "HEAD").strip().startswith(BEFORE) and not git("status", "--short").strip()
archive = load("docs/AMC-AUTO-DEV-ARCHIVE.md")
rows_a = re.findall(r"^\| (\d{4}-\d\d-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d)([^\n]*?)\| (AD-[0-9A-Z]+|M1) \|", archive, flags=re.M)
lock_runs = [(h1, m1, h2, m2, rest, item) for _, h1, m1, h2, m2, rest, item in rows_a if item != "AD-33" and not (item == "AD-00")]
assert len(lock_runs) == 8, [item for *_, item in lock_runs]
minutes, idle = [], 0
for h1, m1, h2, m2, rest, _ in lock_runs:
    spent = (int(h2) - int(h1)) * 60 + int(m2) - int(m1)
    found = re.search(r"trong đó (\d\d):(\d\d) đến (\d\d):(\d\d) phiên đứng yên", rest)
    stall = (int(found.group(3)) - int(found.group(1))) * 60 + int(found.group(4)) - int(found.group(2)) if found else 0
    idle += stall
    minutes.append(spent - stall)
total = sum(minutes)
assert len(minutes) == 8 and idle == 127 and total == 259, (minutes, idle, total)
average = total // len(minutes)
over = sum(1 for value in minutes if value > 20)
commits = len(git("log", "--oneline", "86e2d924..HEAD").splitlines())


def stat(*paths):
    line = git("diff", "--shortstat", "86e2d924", "HEAD", "--", *paths).strip()
    found = re.search(r"(\d+) files? changed, (\d+) insertions?\(\+\)(?:, (\d+) deletions?\(-\))?", line)
    return found.group(1), found.group(2), found.group(3) or "0"


code_files, code_add, code_del = stat("app", "migrations", "catalog")
test_files, test_add, _ = stat("tests", "scripts")
doc_files, doc_add, _ = stat("docs", "HANDOFF.md")
assert (code_files, test_files, doc_files, commits) == ("8", "13", "10", 32), (code_files, test_files, doc_files, commits)

# --- ledger -----------------------------------------------------------------------------------
ledger = load("docs/AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)

replace_row(rows, "| Milestone |",
    "| Milestone | M1 đã chốt ở L3 trong lab (báo cáo tám câu ở lưu trữ phần A). Hiện tại M2 · năng lực AI: `AD-25` → `AD-34` → `AD-35` → `AD-36` (mục 9) |")
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-25` (IN_PROGRESS, mở lúc {AT}): đo độ ổn định của WF-03 trên cùng một nội dung brief, năm lần chạy, giữ mọi lần trả về đầu. Review quản trị sau 8 lượt đã ghi ở lưu trữ phần A ở đầu lượt này |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |",
    "| Lượt có tiến triển từ review 8 gần nhất | 0 | Sau một lần review 8; review làm ở đầu lượt 18:57 ngày 11/12/2026 |")
i = row_index(rows, "| AD-25 |")
cells = rows[i].rstrip("\r").strip("|").split("|")
assert len(cells) == 4 and cells[3].strip() == "OPEN"
cells[3] = " IN_PROGRESS "
rows[i] = "|" + "|".join(cells) + "|"

# Two notes written one run apart said the same thing; one note now carries both.
first = row_index(rows, "**Ghi chú khi rà điều lệ cho M1 (11/12/2026).**")
second = row_index(rows, "**Ghi chú khi chốt M1 (11/12/2026).**")
assert second == first + 2
del rows[first:second]
i = row_index(rows, "**Ghi chú khi chốt M1 (11/12/2026).**")
rows[i] = ("**Ghi chú khi rà điều lệ và khi chốt M1 (11/12/2026; hai đoạn ghi cách nhau một lượt được gộp ở review 8).** AD-04 đưa chính sách chèn "
           "`review_plan_context` của PostgreSQL vào ma trận phép thử âm ở cấp SQL (khối sai digest, thiếu trường, thừa khóa); AD-05 viết phép thử đó. "
           "AD-39, AD-40, AD-42 là việc còn thiếu của luồng truy nguồn và bàn giao; AD-41 là nợ kiểm tra nâng cấp; AD-43 và AD-44 sinh ra từ lần chạy bộ "
           "PostgreSQL đầy đủ đầu tiên sau lược đồ 27; AD-45 sinh ra khi tìm cách sửa AD-44.")

brief = [
    "### AD-25 · Đo độ ổn định của WF-03 trên cùng một nội dung brief",
    "",
    "Ưu tiên bậc 4, milestone M2. Cần AD-01 (đã xong). Rủi ro: mẫu nhỏ (năm lần) nên chỉ mô tả được, không ngoại suy; đo bằng model trình diễn nên không nói gì về model mạnh hơn.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-25. Khóa lượt lấy với mã `AD-25`. |",
    "| 2. Background | AD-01 và AD-02 cho thấy lần trả về của model trình diễn luôn cần sửa (một lỗi lặp trường, sáu câu bằng chứng chờ chuyên gia); mỗi lượt chỉ chạy một lần, trên một kế hoạch tổng hợp mới. Chưa có số đo độ ổn định. Sản phẩm gắn một brief với đúng một run: gửi lại yêu cầu cho cùng brief trả về run hiện hữu (`app/workforce.py`, hàm `queue`), nên mỗi lần chạy cần một bản sao của brief. |",
    "| 3. Business objective | Chủ dự án và người phụ trách Strategy biết trước khi tin đầu ra của WF-03: chạy lại cùng một nội dung brief thì bao nhiêu lần xong, tốn bao nhiêu token và thời gian, bao nhiêu bản phải sửa. Là số đo đầu vào cho AD-34, AD-35 và gói XD-02. |",
    "| 4. Canonical references | Mục 9 (AD-25); `tests/browser_strategy_model_return.py`; `tests/browser_strategy_qa_share.py`; [ADR-005](ADR-005-AI-WORKFORCE.md); `docs/evaluation/c3-product-v2/RESULTS.md` (kết quả 0/8 đã có); lưu trữ phần E (AD-01, AD-02). |",
    f"| 5. Current baseline commit | `main` tại `{git('rev-parse', 'HEAD').strip()}` (đầu lượt 18:57 ngày 11/12/2026). |",
    "| 6. Scope | Thêm phép thử hành trình `tests/browser_strategy_stability.py`: chạy WF-03 nhiều lần trên cùng nội dung brief (kế hoạch Hà Nội v1 của fixture), giữ mọi lần trả về đầu kể cả lỗi; ghi token, độ trễ từng lần gọi và cả run, băm thông điệp gửi vào mô hình, tín hiệu rà soát của sản phẩm (lỗi chất lượng, câu bằng chứng chưa giải quyết). Thêm hàm tóm tắt không đụng cơ sở dữ liệu ở `scripts/strategy_stability.py` và phép thử của nó trong bộ mặc định. Chạy năm lần (tiêu chí tối thiểu là ba). |",
    "| 7. Non-scope | Không sửa prompt, adapter, manifest, nguồn đóng băng; không đổi model; không sửa đầu ra; không QA, không chia sẻ; không kết luận về chất lượng nghề nghiệp; không đụng AD-34 đến AD-36. |",
    "| 8. Functional requirements | Mỗi lần chạy: run gắn với đúng kế hoạch đã duyệt (digest kế hoạch và manifest như AD-01); tệp `run-<số>.json` lưu trước mọi xác luận. Tóm tắt tính từ các tệp đó: tỉ lệ hoàn thành, token, độ trễ, tỉ lệ bản phải sửa theo rà soát của sản phẩm, số trường đồng nhất giữa các lần. Phép thử hành trình là dụng cụ đo: xanh nghĩa là phép đo lành lạnh, kết quả đo nằm ở tệp tóm tắt. |",
    "| 9. Technical constraints | Chỉ mô hình ghim qua loopback, một slot, phí nhà cung cấp 0. Ngân sách mô hình: 5 run × 3 lần gọi = 15 lần gọi; trần 18 lần gọi (6 run) để chịu một lần hao vì công cụ. Không chạy lại để lấy kết quả đẹp hơn. Đối chiếu bằng số khối `prompt eval time` trong nhật ký container mô hình trước và sau. Theo các lượt trước: khoảng 2 300 token vào, 300 token ra mỗi run. |",
    "| 10. Acceptance criteria | Ít nhất ba lượt chạy trên cùng nội dung brief có bằng chứng; băm thông điệp cho thấy các lần giống nhau ở mức nào; có số đo tỉ lệ hoàn thành, token, độ trễ, tỉ lệ bản phải sửa; mọi lần lỗi được giữ; không kết luận ổn định từ một lần chạy. |",
    "| 11. Test requirements | `ruff`; phép thử của hàm tóm tắt trong bộ mặc định (SQLite); phép thử hành trình chạy đích danh với lab và mô hình; bộ mặc định trên cây cuối: 0 lỗi, số đạt không dưới sàn. |",
    "| 12. Security requirements | Chỉ dữ liệu tổng hợp; LOGIN pool như AD-01; bằng chứng chỉ có id, digest, số đo và nội dung mô hình của fixture; không ghi bí mật. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ; một dòng lưu trữ phần A; quyết định ở phần B nếu có. Không sửa Roadmap và Handoff trong hạng mục này. |",
    "| 14. Required evidence | `$W/evidence/AD-25/run-<số>.json`, `summary.json`; log `$W/logs/AD-25-*.log`; số khối mô hình trước và sau ở `$W/logs/AD-25-model-before.txt` và `AD-25-model-after.txt`. |",
    "| 15. Stop, rollback, handoff | Dừng khi mô hình không trả lời, khi cần quyền mới, hoặc khi hết trần 18 lần gọi. Hoàn nguyên bằng `git checkout`. Kết quả đưa vào AD-34, AD-35 và gói XD-02. |",
    "",
]
at = row_index(rows, "### Chưa có phiếu đang mở")
rows[at:at] = brief
replace_row(rows, "Không có phiếu đang mở. AD-02, AD-03, AD-43, phiếu của lượt 14:39 và phiếu chốt M1 đã đóng;",
    "Không có phiếu nào khác đang mở ngoài phiếu AD-25 ở trên. AD-02, AD-03, AD-43, phiếu của lượt 14:39 và phiếu chốt M1 đã đóng; phiếu của chúng ở lưu trữ phần E.")
i = row_index(rows, "**M1 · Luồng Mộc, bước truy nguồn và bàn giao tài liệu Strategy Hà Nội.**")
rows[i] = ("**M1 · Luồng Mộc, bước truy nguồn và bàn giao tài liệu Strategy Hà Nội (đã chốt ở L3 lúc 18:50 ngày 11/12/2026).** `AD-01` → `AD-02` → `AD-03`. "
           "Fixture Hà Nội và Mộc chỉ là một hành trình kiểm chứng đại diện; cái cần chứng minh là năng lực tổng quát. Việc hiện tại là M2 ở dưới.")
replace_row(rows, "Đã có bằng chứng: plan v1 → brief → manifest → phiếu xếp việc → run",
    "Đã có bằng chứng: plan v1 → brief → manifest → phiếu xếp việc → run (`tests/browser_strategy_provenance.py`); worker pool thực thi run trên mô hình ghim, ba "
    "checkpoint, tài liệu `submitted` (`tests/browser_strategy_model_return.py`); sửa bản, ký độc lập, duyệt QA, bản cho khách, chia sẻ, trang nhận của khách mang khối "
    "kế hoạch v1 (`tests/browser_strategy_qa_share.py`; `$W/evidence/AD-02/run6d-2026-12-11T1344`); chuỗi từ bản người nhận về kế hoạch được kiểm bằng công cụ "
    "(`scripts/provenance_chain.py`, 13 mắt xích khớp; `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`); báo cáo chốt milestone và đối chiếu điều lệ (lưu trữ phần A). "
    "Chưa có: đo độ ổn định (AD-25, đang làm).")
save("docs/AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
eol = eol_of(archive)
rows = archive.split(eol)
review = [
    f"**Review quản trị sau {WORDS[8]} lượt có tiến triển · viết lúc {AT} ngày 11/12/2026 ở đầu lượt AD-25 · do chính phiên làm việc tự viết, tự kiểm, chưa có "
    "người phản biện độc lập.**",
    "",
    f"1. **Giá trị đã tạo.** (a) Một hành trình có đầu ra dùng được trong lab: tài liệu Strategy từ kế hoạch đã duyệt tới trang người nhận thử nghiệm, kiểm lại được "
    "bằng một câu lệnh (AD-01, AD-02, AD-03; L3). (b) Một hồi quy chia sẻ trên PostgreSQL được lộ ra và sửa (AD-43). (c) Nền vận hành của lịch: khóa lượt, sao lưu kèm "
    "diễn tập phục hồi, bộ đếm, gói quyết định, kiểm kê phép thử bỏ qua (AD-00, AD-33). Chưa tạo được: năng lực AI có bằng chứng (AI-qualified runtime 0; cả sáu trường do "
    "mô hình viết đều bị thay bằng đề xuất tất định trước khi QA) và giá trị cho người dùng thật.",
    "",
    f"2. **Thời gian.** Tám lượt định kỳ có tiến triển dùng {num(total)} phút tính theo giờ ghi ở bảng trên (đã trừ {num(idle)} phút phiên đứng yên của lượt 15:53); "
    f"trung bình {num(average)} phút một lượt, dài nhất {num(max(minutes))}, ngắn nhất {num(min(minutes))}; {num(over)} lượt vượt mốc 20 phút của lời gọi. Ba dòng trước "
    f"lịch (AD-00 và hai dòng AD-33) là làm việc cùng chủ dự án. Từ `86e2d924` tới `{BEFORE}` có {num(commits)} commit: mã sản phẩm {num(code_files)} tệp, thêm "
    f"{num(code_add)} dòng, bớt {num(code_del)}; phép thử và công cụ {num(test_files)} tệp, thêm {num(test_add)} dòng; tài liệu {num(doc_files)} tệp, thêm {num(doc_add)} dòng. "
    "Tỉ lệ này nói lên điều ở mục 3 và 4.",
    "",
    "3. **Vấn đề lặp lại.** Bốn lỗi đã có bài học viết xuống rồi tái diễn: script ghi sổ phải viết lại nhiều bản (lượt 14:39 và 15:53); chép tay giờ và mã băm sai "
    "(các lượt 12:19 đến 14:06); quên ghi fingerprint trước khi chạy phép thử cần adapter (13:13); kết thúc lượt khi còn việc chạy nền (bài học lượt 14:07, vi phạm ở "
    "lượt 15:53, để lại một lượt BLOCKED). Bài học chỉ bằng chữ thì không ngăn được.",
    "",
    "4. **Quá phức tạp.** Có, ở phần ghi sổ: mỗi lượt một script 300 đến 440 dòng cho bốn tài liệu, và đó là nơi phát sinh hầu hết lỗi của lượt. Giao thức sổ là phần "
    "chủ dự án đã duyệt nên giữ nguyên; phần công cụ tôi tự tạo thì gọn lại (mục 8b).",
    "",
    "5. **Đào sâu một trường hợp.** Có, AD-44: một phần của hai lượt cho ba phép thử chạy mã của revision lịch sử, chưa ra kết quả, lần thử đã hoàn nguyên. Ba phép "
    "thử đó và AD-45 thực chất là một câu hỏi phải trả lời trước khi phát hành: sản phẩm có phải giữ khả năng nâng cấp lần lượt (bản cũ và bản mới chạy song song) hay "
    "không. Ngừng đào trong M2; quay lại một lần, có giới hạn, khi làm AD-45.",
    "",
    "6. **Chức năng quan trọng đang bị bỏ.** (a) Văn phong bản cho khách vẫn như báo cáo nội bộ, trên hành trình duy nhất đang chạy được (rủi ro mở từ 13:44). "
    "(b) Vòng khách duyệt hoặc từ chối bản bàn giao (AD-42). (c) Phép thử âm ở cấp SQL cho chính sách khối kế hoạch (AD-04, AD-05). (d) Đo năng lực AI (M2, bắt đầu "
    "ở lượt này).",
    "",
    "7. **Test chỉ chứng minh fixture.** Hành trình trình duyệt điều khiển ký, QA và chia sẻ bằng tài khoản thử, và thay cả sáu trường của mô hình bằng đề xuất tất "
    "định trước khi QA: nó chứng minh đường đi của dữ liệu, không chứng minh năng lực AI. 335 phép thử của bộ mặc định bỏ qua trên SQLite. Trong cả ngày, mã sản phẩm "
    f"đổi {num(code_add)} dòng; phần lớn thời gian đi cho nền vận hành và phép thử hành trình.",
    "",
    "8. **Đơn giản hóa được.** (a) Gộp AD-44 và AD-45 thành một quyết định về hợp đồng nâng cấp, thay vì tìm cách làm xanh ba phép thử của hợp đồng cũ. (b) Dừng viết "
    "một script ghi sổ mới cho mỗi lượt: dùng chung một thư viện nhỏ (thay dòng theo tiền tố, bộ đếm, dòng nhật ký, phép tự kiểm) và mỗi lượt chỉ viết phần chữ. "
    "(c) Dọn sổ: hai đoạn ghi chú trùng nhau ở mục 7 và hai câu đã lỗi thời ở mục 9, làm trong lượt này.",
    "",
    "9. **Có cần chuyển trọng tâm.** Có, và đã nằm trong kế hoạch: từ đường ống và truy nguồn (M1) sang đo năng lực AI (M2). Giữ nguyên thứ tự chủ dự án đã duyệt. "
    "Thêm một yêu cầu cho M2: mọi kết luận về năng lực là số đo trên lần trả về đầu, giữ cả lần lỗi.",
    "",
    "10. **Đổi cách làm từ lượt này.** (1) Script ghi sổ tự kiểm chỗ giữ còn sót trên từng dòng mới hoặc dòng đã đổi so với HEAD. (2) Việc chạy dưới năm phút chạy "
    "ở tiền cảnh trong một lần gọi công cụ; việc dài hơn chia nhỏ; không kết thúc lượt khi còn việc nợ. (3) Con số và mã bám chỉ do script lấy từ tệp hoặc Git. "
    "(4) Sau mỗi lượt có gọi mô hình, đối chiếu số khối `prompt eval time` trước và sau với ngân sách trong phiếu.",
    "",
]
i = row_index(rows, "**Báo cáo đóng milestone M1 · chốt lúc")
rows[i:i] = review
save("docs/AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))
print("dry run complete" if DRY else "written", "| minutes", minutes, "| total", total, "| over 20:", over, "| commits", commits)
