"""Run 103: repairs of the closing script found by reading it before the first dry run (an import, two typos, a stutter in the
checkpoint line, the sentence shared by two rows, a character class, numbers that must be facts).
Every substitution is counted. Usage: r103_patch1.py <r103.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new, count=1):
    global text
    assert text.count(old) == count, (text.count(old), old[:70])
    text = text.replace(old, new)


sub("from run_close import Closing, git", "from run_close import Closing, NUMBER, git")
sub("{SECS.split('|')[1] if '|' in SECS else B['seconds'].replace('.', ',')} s)", "{B['seconds'].replace('.', ',')} s)")
sub("bản duy hộ", "bản duyệt")
sub("all định", "tất định", 2)
sub("shel con", "shell con")
sub('c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + CP[len("**Checkpoint cho lượt kế (ghi lúc 00:00 ngày 00/00/0000).** "):a0] + MIDDLE + REST',
    'c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST')
sub('    "| 4. Canonical references | `app/delivery.py` (`event_list`, `append`, `next_entry_stamp`), `app/delivery_models.py` (`ReviewEntry`), `tests/test_review_lifecycle.py`; cách làm đã dùng ở lượt 79 cho báo giá (dấu giờ sau dòng mới nhất của phạm vi). |",',
    '    f"| 4. Canonical references | `app/delivery.py` (`event_list`, `append`, `next_entry_stamp`), `app/delivery_models.py` (`ReviewEntry`), `tests/test_review_lifecycle.py`; cách làm đã dùng ở lượt {T[\'lesson_run\']} cho báo giá (dấu giờ sau dòng mới nhất của phạm vi). |",')
sub('    "Ưu tiên bậc 5 (lỗi chức năng), xếp trước giao diện phần bốn của AD-60 theo checkpoint của lượt 102. Phụ thuộc:',
    '    f"Ưu tiên bậc {T[\'rank\']} (lỗi chức năng), xếp trước giao diện phần bốn của AD-60 theo checkpoint của lượt 102. Phụ thuộc:')
sub("T = c.fact(fields=15, seed=54054, lesson_run=79, first_met=\"01:19\", variants=2, flake_fixed=1)",
    "T = c.fact(fields=15, seed=54054, lesson_run=79, first_met=\"01:19\", variants=2, rank=5, python=\"3.12.16\", zero=0)")
sub("Phiếu 15 trường của {ITEM} mở ở mục 8 sau khi mã đã commit trong cùng lượt (sai trình tự «phiếu trước mã», ghi ở phiếu)",
    "Phiếu {T['fields']} trường của {ITEM} mở ở mục 8 sau khi mã đã commit trong cùng lượt (sai trình tự «phiếu trước mã», ghi ở phiếu)")
sub("Phiếu 15 trường của {ITEM} mở ở mục 8 sau khi mã đã commit trong cùng lượt (ghi ở trường 15). ",
    "Phiếu {T['fields']} trường của {ITEM} mở ở mục 8 sau khi mã đã commit trong cùng lượt (ghi ở trường 15). ")
sub("(đang IN_PROGRESS; mã ở `{CODE}`, phiếu 15 trường ở mục 8, quyết định ở lưu trữ phần B)", "(đang IN_PROGRESS; mã ở `{CODE}`, phiếu {T['fields']} trường ở mục 8, quyết định ở lưu trữ phần B)")
sub(" | cpython-3.12.16 | `{FPFULL}` |", " | cpython-{T['python']} | `{FPFULL}` |")
sub("\\([^();]+\\); sàn và lý do", "\\([^()]+\\); sàn và lý do")
start = text.index('DL = "| Hạng mục đang làm |"')
end_marker = "c.swap(VK, NEXT_OLD, NEXT_NEW)\n"
end = text.index(end_marker) + len(end_marker)
NEW_BLOCK = '''DL = "| Hạng mục đang làm |"
DESIGN = "Quyết định thiết kế ở lưu trữ phần B. Việc kế:"
assert c.rows[c._line(DL)].count(DESIGN) == 1, c.rows[c._line(DL)][-500:]
c.swap(DL, DESIGN, f"Quyết định thiết kế ở lưu trữ phần B. `{ITEM}` (thứ tự lịch sử duyệt khi đồng hồ thô) cũng đang làm (IN_PROGRESS): mã ở `{CODE}`, phiếu {T['fields']} trường ở mục 8, còn đóng ở mức L3. Việc kế:")
NEXT_OLD = f"Việc kế: lượt {RUN} lấy khóa bằng mã `{ITEM}` để sửa gốc rủi ro đồng hồ thô (phép thử `{FLAKED}[sqlite]`), rồi lượt {N['after_next'] - 1} dựng giao diện phần bốn"
NEXT_NEW = f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và đóng hạng mục (chạy lại phép thử hồi quy trên SQLite và PostgreSQL lab, rà từng tiêu chí ở trường 10, viết «Thách thức dành cho người phản biện», chuyển phiếu sang lưu trữ phần E), rồi lượt {N['after_next']} dựng giao diện phần bốn"
for prefix in (DL, "| Việc kế |"):
    assert c.rows[c._line(prefix)].count(NEXT_OLD) == 1, c.rows[c._line(prefix)][-500:]
    c.swap(prefix, NEXT_OLD, NEXT_NEW)
'''
assert text[start:end].count("c.swap(DL, NEXT_OLD, NEXT_NEW)") == 1 and text[start:end].count("c.swap(VK, NEXT_OLD, NEXT_NEW)") == 1
text = text[:start] + NEW_BLOCK + text[end:]
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("closing script of run 103 patched")
