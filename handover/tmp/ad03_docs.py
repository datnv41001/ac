"""Record the sixth scheduled run (AD-03 closed) in the ledger and the archive. Numbers come from files and Git.

Usage: ad03_docs.py <W> <AT>
Run after the code commit: HEAD is the code commit, HEAD~1 the previous ledger commit.
"""

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

W, AT = Path(sys.argv[1]), sys.argv[2]
REPO = W / "main"
CODE_FILES = sorted(["HANDOFF.md", "docs/AMC-ROADMAP.md", "docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md",
                     "scripts/provenance_chain.py", "tests/test_provenance_chain.py"])
WORDS = {4: "bốn", 5: "năm", 6: "sáu", 7: "bảy", 8: "tám"}


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True, encoding="utf-8").stdout


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def stamp(path):
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%H:%M")


def num(value):
    return f"{int(value):,}".replace(",", " ")


def seconds(value):
    return value.replace(".", ",")


def load(name):
    with open(REPO / "docs" / name, newline="") as handle:
        return handle.read()


def save(name, text):
    for line in text.split("\n"):
        assert not line.startswith("|") or line.rstrip("\r").endswith("|"), line[:80]
    with open(REPO / "docs" / name, "w", newline="") as handle:
        handle.write(text)


def eol_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def row_index(rows, prefix):
    found = [i for i, line in enumerate(rows) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def replace_row(rows, prefix, new):
    rows[row_index(rows, prefix)] = new


def cells_of(line):
    return line.rstrip("\r").strip().strip("|").split("|")


# --- facts ------------------------------------------------------------------------------------
code, previous = git("rev-parse", "HEAD").strip(), git("rev-parse", "HEAD~1").strip()
code8, previous8 = code[:8], previous[:8]
assert sorted(git("show", "--name-only", "--format=", "HEAD").split()) == CODE_FILES, "the code commit holds other files"
assert (W / "backup" / "HEAD.txt").read_text().strip() == previous, "the backup pointer is not the commit before this run"
chain_path = W / "evidence" / "AD-03" / "chain-receipt.json"
chain = json.loads(chain_path.read_text(encoding="utf-8"))
counts = chain["counts"]
assert counts["mismatch"] == 0 and f"counts: {counts}" in log("AD-03-chain-2.log")
measured = stamp(chain_path)
verified, missing = counts["verified"], counts["missing"]
replaced = next(link for link in chain["links"] if link["id"] == "delivered_text_traced_to_model")["left"]["model_fields_replaced_by_editor"]
default = log("AD-03-default-pytest.log")
match = re.search(r"(\d+) passed, (\d+) skipped, (\d+) subtests passed in ([\d.]+)s", default)
assert match and "pytest exit=0" in default, default[-300:]
passed, skipped, subtests, secs = match.groups()
assert "FAILED" not in default and " ERROR" not in default and int(skipped) == 334, (skipped,)
collected = int(passed) + int(skipped)
duration = f"{int(float(secs) // 60)}:{int(float(secs) % 60):02d}"
unit_line = [line for line in log("AD-03-unit.log").split("\n") if " passed in " in line][-1]
unit = re.search(r"\d+ passed in [\d.]+s", unit_line).group(0)
unit_count = int(unit.split(" ")[0])
assert unit_count == int(passed) - 602, (unit_count, passed)  # the new tests all run in the default suite
assert "All checks passed!" in log("AD-03-ruff.log")
auto = log("AD-03-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
checked = stamp(W / "logs" / "AD-03-automation-check.log")
evidence_doc = (REPO / "docs" / "AMC-STRATEGY-PROVENANCE-EVIDENCE.md").read_text(encoding="utf-8")
level_line = evidence_doc.split("\n")[2]
assert f"{verified} đã kiểm, {missing} thiếu, 0 lệch" in evidence_doc, "evidence doc counts differ from the receipt"
assert level_line.startswith("Mức bằng chứng: L3") and "Không phải nghiệm thu nghiệp vụ" in level_line, level_line
assert "PASS_DEV" not in evidence_doc.replace("chưa PASS_DEV", ""), "the evidence doc must not claim PASS_DEV"
for name in ("docs/AMC-ROADMAP.md", "HANDOFF.md"):
    text = (REPO / name).read_text(encoding="utf-8")
    assert "11/12/2026 ·" in text and "chưa PASS_DEV" in text and "AMC-STRATEGY-PROVENANCE-EVIDENCE.md" in text

# --- ledger -----------------------------------------------------------------------------------
ledger = load("AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)
tally, folded_path = W / "logs" / "run-tally.log", W / "logs" / "run-tally.folded"
folded = int(folded_path.read_text().strip()) if folded_path.exists() else 0
tally_lines = [line for line in tally.read_text().split("\n") if line.strip()] if tally.exists() else []
unfolded = [line for line in tally_lines[folded:] if " BUSY " in line or " BLOCKED " in line]
busy_total, productive = 1 + len(unfolded), 6
busy_times = ", ".join(line[11:19] for line in unfolded)

replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | Không có hạng mục `IN_PROGRESS`. AD-03 đóng ở lượt 14:07 (DONE, L3 trong lab): công cụ `scripts/provenance_chain.py` kiểm chuỗi từ bản người nhận "
    f"về kế hoạch đã duyệt trên dữ liệu thật, {verified} mắt xích khớp, {missing} mắt xích thiếu, 0 lệch; tài liệu `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`. "
    "Ba hạng mục của M1 (AD-01, AD-02, AD-03) đã xong ở L3; milestone chưa chốt |")
replace_row(rows, "| Việc kế |",
    "| Việc kế | Chốt milestone M1 ở lượt kế: viết báo cáo tám câu hỏi (mục 9) vào lưu trữ phần A chỉ bằng bằng chứng; đối chiếu điều lệ 49 module, 37 vai trò, 24 workflow, "
    "18 nhóm nghiệp vụ (phần F), 10 hành trình (phần G), tiêu chí năng lực AI (phần H) của Master Instructions; ghi việc còn thiếu thành hạng mục mới ở mục 7. Rồi mở AD-25 "
    "(lập phiếu 15 trường, ghi ngân sách mô hình vào phiếu trước khi gọi). Kế thừa, làm khi chốt M1 hoặc ở AD-04, AD-05: phép thử âm ở cấp SQL cho chính sách "
    "`review_plan_context`; phép thử quyền đọc kế hoạch của người nhận; chạy bộ PostgreSQL đầy đủ và `tests/check_*` với lược đồ 27 |")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 14:07 đến {AT}: AD-03, công cụ kiểm chuỗi truy nguồn chạy trên bằng chứng và lab thật ({verified} khớp, {missing} thiếu, 0 lệch), "
    f"{unit_count} phép thử bộ mặc định cho phần đánh giá, tài liệu bằng chứng, một dòng mốc ở Roadmap và Handoff; đóng AD-03. Commit `{code8}`, cộng commit ghi sổ của lượt. "
    "Không gọi mô hình |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc {checked}: lời gọi vẫn trùng khít với bản sao). Ba lượt định kỳ đầu có tiến triển đã điền đủ ba cột và kết luận ở lưu trữ "
    f"phần F; {WORDS[productive]} lượt có tiến triển tính đến lượt này; {WORDS.get(busy_total, busy_total)} lượt không có khóa; review 8 lượt khi bộ đếm đạt 8 |")
replace_row(rows, "| Sàn test |",
    f"| Sàn test | Mặc định, đo trên cây mã đúng bằng commit `{code8}` (sau lần đo chỉ có tài liệu thay đổi): {num(collected)} phép thử thu thập, {num(passed)} đạt, {num(skipped)} bỏ qua, "
    f"0 lỗi, 0 xfail, {num(subtests)} subtest đạt ({seconds(secs)} s). Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`; phép thử hành trình như `tests/browser_strategy_qa_share.py` "
    f"phải chạy đích danh với lab (AD-38). So với sàn cũ (602 đạt, 334 bỏ qua): thêm {unit_count} phép thử của `tests/test_provenance_chain.py`, phép thử thuần không cần lab nên "
    "không bị bỏ qua. Từ lược đồ 27 ứng dụng chỉ khởi động trên đúng lược đồ đó; bộ PostgreSQL đầy đủ (907 đạt, 2 bỏ qua) đo trên cây `6ebd0e9` trước lược đồ 27 và chưa chạy lại. "
    "Phân loại phép thử bỏ qua ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", f"| Lượt đã lấy khóa, tính dồn | {productive} | Không |")
replace_row(rows, "| Trong đó có tiến triển |", f"| Trong đó có tiến triển | {productive} | Không |")
replace_row(rows, "| Lượt BUSY hoặc BLOCKED: không có khóa |", f"| Lượt BUSY hoặc BLOCKED: không có khóa | {busy_total} | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", f"| Lượt có tiến triển từ review 8 gần nhất | {productive} | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", f"| Lượt có tiến triển từ lần rà 32 gần nhất | {productive} | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc 14:05 ngày 11/12/2026).**",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: chốt milestone M1 theo đoạn «Báo cáo khi đóng một milestone» và đoạn «Khi đóng một milestone» ở mục 9; "
    "đọc phần F, G, H của `docs/AMC-MASTER-INSTRUCTIONS.md` trước khi đối chiếu. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, "
    "cơ sở dữ liệu ở lược đồ 27. Giữ bài học của lượt 13:13: ghi fingerprint trước khi chạy phép thử có adapter; một migration cần đủ bốn chỗ; lấy khóa bằng đúng mã hạng mục; "
    "chính sách có truy vấn con phải gọi đủ tên bảng. Bài học của lượt 14:07: chạy bộ mặc định một lần trên cây cuối cùng, sau khi mọi tệp mã đã xong; dừng bộ test chạy nền thì "
    "phải dừng cả tiến trình con rồi kiểm danh sách tiến trình; số đếm trong sổ lấy từ bảng bằng script, không gõ tay. "
    "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Việc chốt M1 không cần mô hình; AD-25 cần ghi ngân sách mô hình vào phiếu trước khi gọi mô hình.")

at = row_index(rows, "| AD-03 |")
cells = cells_of(rows[at])
assert len(cells) == 4 and cells[-1].strip() == "OPEN", cells
cells[-1] = " DONE "
rows[at] = "|" + "|".join(cells) + "|"
start = row_index(rows, "### AD-03 · Ghi bằng chứng truy nguồn vào tài liệu")
end = row_index(rows, "### Chưa có phiếu đang mở")
brief = rows[start:end]
rows[start:end] = []
replace_row(rows, "AD-02 đã đóng ở lượt định kỳ 13:13 ngày 11/12/2026; phiếu của nó ở lưu trữ phần E.",
    "AD-02 và AD-03 đã đóng; phiếu của chúng ở lưu trữ phần E. Lượt kế chốt milestone M1 rồi lập phiếu 15 trường cho AD-25 trước khi gọi mô hình.")

replace_row(rows, "- AD-03: Ghi bằng chứng để reviewer đi từ bản người nhận nhìn thấy",
    f"- AD-03: Ghi bằng chứng để reviewer đi từ bản người nhận nhìn thấy, qua bản đã QA, lượt tạo, về kế hoạch đã duyệt; nêu rõ mắt xích đã kiểm và còn thiếu. Đạt ở lượt định kỳ "
    f"14:07 ngày 11/12/2026, mức L3 trong lab: công cụ `scripts/provenance_chain.py` kiểm chuỗi trên bằng chứng của lần chạy 13:44 và cơ sở dữ liệu lab, {verified} mắt xích khớp, "
    f"{missing} mắt xích thiếu, 0 lệch (biên nhận `$W/evidence/AD-03/chain-receipt.json`); tài liệu `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md` nêu mắt xích còn thiếu và thách "
    f"thức phản biện; `tests/test_provenance_chain.py` thuộc bộ mặc định. Chi tiết ở lưu trữ phần E.")
replace_row(rows, "Đã có bằng chứng: plan v1 → brief → manifest → phiếu xếp việc → run",
    "Đã có bằng chứng: plan v1 → brief → manifest → phiếu xếp việc → run (`tests/browser_strategy_provenance.py`); worker pool thực thi run trên mô hình ghim, ba checkpoint, tài liệu "
    "`submitted` (`tests/browser_strategy_model_return.py`); sửa bản, ký độc lập, duyệt QA, bản cho khách, chia sẻ, trang nhận của khách mang khối kế hoạch v1 "
    "(`tests/browser_strategy_qa_share.py`; `$W/evidence/AD-02/run6d-2026-12-11T1344`); chuỗi từ bản người nhận về kế hoạch được kiểm bằng công cụ "
    f"(`scripts/provenance_chain.py`, {verified} mắt xích khớp; `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`). Chưa có: báo cáo chốt milestone, đối chiếu điều lệ, đo độ ổn định (AD-25).")
at = row_index(rows, "| Bản cho khách của hành trình là đề xuất tất định của Studio") + 1
rows[at:at] = [
    f"| Run giữ trạng thái `awaiting_qa` sau khi tài liệu của nó được duyệt và chia sẻ (đo lúc {measured} trên lần chạy 13:44) | Người lần chuỗi qua trạng thái run sẽ tưởng tài liệu vẫn chờ QA | "
    "Vòng tự động (hạng mục mới khi rà M1, hoặc AD-25) | Mở |",
    "| Theo mã, khối `provenance` của màn bàn giao nội bộ (`GET …/content-handoff`) không có kế hoạch đã duyệt, biên nhận xếp việc và bản người nhận; reviewer phải dùng công cụ kiểm chuỗi "
    "hoặc tra trực tiếp | Tốn thời gian lần chuỗi trong sản phẩm; dễ bỏ sót | Vòng tự động (hạng mục mới khi rà M1) | Mở |",
    "| Người nhận bản chia sẻ chỉ thấy sáu trường công khai của kế hoạch, không mở được nội dung kế hoạch. Kết luận từ đọc mã (`app/knowledge_store.py` chỉ nhận bốn vai trò nội bộ "
    "của tenant), chưa có phép thử quyền | Khách muốn xem căn cứ mục tiêu và thời hạn thì phải hỏi agency; nếu đây không phải chủ ý thì phát hiện muộn | Chủ dự án xác nhận có phải "
    "chủ ý không; vòng tự động viết phép thử quyền khi rà M1 | Mở |",
]
status, codes = Counter(), []
for line in rows:
    found = re.match(r"^\| (AD-[0-9A-Z]+) \|", line)
    if found:
        codes.append(found.group(1))
        status[cells_of(line)[-1].strip()] += 1
assert len(codes) == len(set(codes)) == 39 and set(status) == {"DONE", "OPEN"}, (len(codes), status)
replace_row(rows, "| Hạng mục của vòng tự động |",
    f"| Hạng mục của vòng tự động | {len(codes)} hạng mục ({codes[0]} đến {codes[-1]}): DONE {status['DONE']}, OPEN {status['OPEN']}, IN_PROGRESS 0, BLOCKED 0 |")
replace_row(rows, "| Kiểm thử |",
    f"| Kiểm thử | Mặc định {num(collected)} phép thử: {num(passed)} đạt, {num(skipped)} bỏ qua, 0 lỗi, 0 xfail. Cả {num(skipped)} phép bỏ qua cần PostgreSQL. "
    "Phân loại ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md). Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |")
at = row_index(rows, "| Chi phí AI |")
assert rows[at].endswith(" |") and "AD-03" not in rows[at]
rows[at] = rows[at][:-2].rstrip() + ". Lượt AD-03 lúc 14:07: không gọi mô hình; công cụ chỉ đọc cơ sở dữ liệu lab. |"
replace_row(rows, "| Kế tiếp |",
    "| Kế tiếp | Chốt milestone M1: báo cáo tám câu hỏi ở lưu trữ phần A, đối chiếu điều lệ và các phần F, G, H của Master Instructions, ghi hạng mục mới; rồi mở AD-25 (lập phiếu, "
    "ghi ngân sách mô hình trước khi gọi). Kế thừa: phép thử âm cấp SQL cho `review_plan_context`; phép thử quyền đọc kế hoạch của người nhận; chạy lại bộ PostgreSQL đầy đủ với lược đồ 27 |")
save("AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load("AMC-AUTO-DEV-ARCHIVE.md")
eol = eol_of(archive)
rows = archive.split(eol)
header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 14:07 đến {AT} (khi ghi sổ) | AD-03 | Lượt định kỳ thứ sáu làm việc tới nơi; AD-03 đóng ở L3; ba hạng mục của M1 (AD-01, AD-02, AD-03) đã xong ở L3, milestone chưa chốt. "
    "Lập phiếu AD-03 trước khi viết mã. Làm: `scripts/provenance_chain.py`, công cụ chỉ đọc đi từ bản người nhận qua bản đã QA, lượt tạo về kế hoạch đã duyệt, đối chiếu từng mắt xích bằng id "
    f"và digest thật, trả mã 1 khi có mắt xích lệch; chạy trên bằng chứng lần 13:44 và lab (đo lúc {measured}): {verified} khớp, {missing} thiếu, 0 lệch. Ba mắt xích thiếu: văn bản tới tay khách "
    f"không lần về mô hình (bi tập đã thay {replaced} trường); run giữ `awaiting_qa` sau khi tài liệu được duyệt và chia sẻ; khách không mở được kế hoạch. Viết "
    "`docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md` (chuỗi, mắt xích, mức L3, thách thức phản biện) và một dòng mốc 11/12/2026 ở `docs/AMC-ROADMAP.md` (nơi bước này còn ghi «đề xuất, chưa "
    "chạy») và `HANDOFF.md` (còn ghi là bước tiếp theo đề xuất). Không gọi mô hình; không đổi `app/` hay `migrations/` (commit mã có năm tệp: công cụ, phép thử, ba tài liệu). Sửa dòng tóm "
    f"tắt số hạng mục ở mục 12 cho khớp bảng mục 7 ({len(codes)} hạng mục, {codes[0]} đến {codes[-1]}; dòng tóm tắt ghi 38 từ lượt đầu). "
    + (f"Lượt định kỳ đến lúc {busy_times} gặp khóa của lượt này: BUSY, đã cộng vào bộ đếm. " if unfolded else "")
    + f"Khi ghi sổ kiểm lại: `backup\\HEAD.txt` bằng commit trước lượt (`{previous8}`), lời gọi trùng khít với bản sao (lúc {checked}). "
    + f"| `{code8}`, cộng commit ghi sổ của dòng này | "
    + f'Câu lệnh `"$PY" -m ruff check app tests migrations scripts`: sạch (log `$W/logs/AD-03-ruff.log`). '
    + f'Công cụ trên dữ liệu thật (`"$PY" -X utf8 scripts/provenance_chain.py --evidence <thư mục lần 13:44> --out <biên nhận>`): `{verified} đã kiểm, {missing} thiếu, 0 lệch`, '
    + f"mã thoát 0 (log `$W/logs/AD-03-chain-2.log`, biên nhận `$W/evidence/AD-03/chain-receipt.json`). `tests/test_provenance_chain.py`: `{unit}`. "
    + f'Câu lệnh `env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider`: {num(passed)} passed, {num(skipped)} skipped, {num(subtests)} subtests passed in {secs}s '
    + f"({duration}); log `$W/logs/AD-03-default-pytest.log` | Chốt M1, rồi AD-25 |")]

header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [
    "| 2026-12-11 | AD-03 đóng bằng một công cụ kiểm chuỗi chỉ đọc và một tài liệu bằng chứng, không thêm endpoint mới | Tiêu chí chỉ đòi ghi bằng chứng để reviewer lần được chuỗi "
    "và nêu mắt xích đã kiểm, còn thiếu; một công cụ chạy lại được trên artifact thật thỏa tiêu chí đó mà không đổi sản phẩm; endpoint mới là việc riêng, ghi ở mục 11 | Thêm "
    "`GET …/deliverables/{id}/trace` ngay trong lượt này | Công cụ dùng quyền đọc của danh tính migration trong lab; ba mắt xích thiếu vẫn còn trong sản phẩm; mắt xích «khách mở "
    "được kế hoạch» kết luận từ đọc mã, chưa có phép thử quyền | Vòng tự động, lượt AD-03; chủ dự án có thể bác |",
]
header = row_index(rows, "| Bộ test | Kết quả |")
assert rows[header + 1] == "|---|---|"
rows[header + 2:header + 2] = [
    f"| Mặc định (SQLite) trên cây mã của commit `{code8}` (sau lần đo chỉ có tài liệu thay đổi) | {num(passed)} đạt, {num(skipped)} bỏ qua, {num(subtests)} subtest đạt; {seconds(secs)} s; "
    f"{num(collected)} phép thử thu thập. Log ở `$W/logs/AD-03-default-pytest.log` |",
    f"| `scripts/provenance_chain.py` trên bằng chứng `$W/evidence/AD-02/run6d-2026-12-11T1344` và cơ sở dữ liệu lab | {verified} mắt xích khớp, {missing} thiếu, 0 lệch; mã thoát 0. "
    "Lần chạy đầu trả mã 1 vì công cụ so sai một mắt xích (id run với id tài liệu), đã sửa trong công cụ. Biên nhận `$W/evidence/AD-03/chain-receipt.json`, log "
    "`$W/logs/AD-03-chain-1.log`, `AD-03-chain-2.log` |",
]
part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
brief_text = brief[:]
replace_row(brief_text, "| 6. Scope |",
    "| 6. Scope | Đã xong: (1) công cụ `scripts/provenance_chain.py` đọc thư mục bằng chứng và cơ sở dữ liệu lab (chỉ đọc), kiểm từng mắt xích bằng id và digest thật, ghi biên nhận "
    "với ba trạng thái; (2) phép thử bộ mặc định cho phần đánh giá thuần; (3) tài liệu `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md` với chuỗi, mắt xích đã kiểm, mắt xích còn thiếu, "
    "mức bằng chứng, thách thức phản biện; thêm một dòng mốc ở ROADMAP và HANDOFF. |")
replace_row(brief_text, "| 14. Required evidence |",
    f"| 14. Required evidence | `$W/evidence/AD-03/chain-receipt.json` (biên nhận của công cụ, {verified}/{missing}/0); log `$W/logs/AD-03-chain-1.log`, `AD-03-chain-2.log`, "
    "`AD-03-default-pytest.log`, `AD-03-ruff.log`; `close-receipt.txt`. |")
rows[part_f:part_f] = [
    brief_text[0],
    "",
    f"Đóng ở lượt định kỳ 14:07 ngày 11/12/2026. Mức đạt: L3 trong phòng lab; không phải nghiệm thu nghiệp vụ. Commit `{code8}`.",
    "",
    *brief_text[1:],
    "",
    "**Thách thức dành cho người phản biện.** (1) Toàn bộ bằng chứng do một mô hình, một phiên tạo và tự kiểm; chưa có reviewer độc lập. (2) Công cụ dùng quyền đọc của danh tính "
    "migration trong lab, không phải quyền của một reviewer thật. (3) Chữ ký từng nhóm được kiểm bằng sự có mặt trong quyết định QA; digest tài sản của từng chữ ký chưa được kiểm "
    "lại ở đây. (4) Ba mắt xích thiếu: hai mắt xích đầu (văn bản tới tay khách không lần về mô hình; run giữ `awaiting_qa`) đo từ dữ liệu thật của lần chạy 13:44; mắt xích «khách mở "
    "được kế hoạch» dựa trên đọc mã (`app/knowledge_store.py` chỉ nhận bốn vai trò nội bộ của tenant), chưa có phép thử quyền. Với cả ba, công cụ hiện không thể ghi trạng thái đã "
    "kiểm. (5) Chuỗi chỉ được đo trên một lần chạy của fixture Hà Nội; chưa có ngành khác, chưa có người dùng thật. (6) Dòng mốc ở ROADMAP và HANDOFF ghi «đã chạy trong lab tới L3, "
    "chưa PASS_DEV»; nếu ai đọc thành PASS_DEV là đọc sai. (7) Bộ PostgreSQL đầy đủ và các kiểm tra nâng cấp chưa chạy lại với lược đồ 27. (8) Lần chạy đầu của công cụ trả mã 1 vì "
    "công cụ so sai một mắt xích; biên nhận cuối cùng đến từ lần chạy sau khi sửa.",
    "",
]
save("AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))
folded_path.write_text(f"{folded + len(unfolded)}\n")
print("ledger and archive written | code", code, "| previous", previous)
print("chain", counts, "| default", passed, skipped, subtests, secs, "| collected", collected, "| unit:", unit, "| busy folded now:", len(unfolded), "| total busy:", busy_total)
