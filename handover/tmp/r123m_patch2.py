"""Run 123, main session: patch 2 after reading the rehearsal preview (attempt 14 + quick dry) —
(1) r123.py: the pictures and the step timings are those of the UNDER-LOCK journey run (the journey test writes them through
    AMC_BILLING_SCREENSHOTS, the precedent of run 120); the count of part three alone; the ledger line count (427, not 426);
    three wording places of «Lượt trước»;
(2) r123_journey.sh: AMC_BILLING_SCREENSHOTS points to $WS/evidence/AD-59/screens-123 (created by the script);
(3) r123_review_text.py: the clone directories of the window are 51; the 52nd was run 123's own clone, so «(52 kể cả trước
    cửa sổ)» was wrong — the sentence names the window alone, and the clean-up proposal names its measuring run.
Originals: tmp/r123m-original-1712/ (patch 1 state: tmp/r123m-original-1725/). Applied once (marker tmp/r123m-patch2.marker).
Usage: r123m_patch2.py <W tmp>"""
import shutil
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r123m-patch2.marker"
assert not MARK.exists(), "patch 2 was already applied"
KEEP = T / "r123m-original-1725"
KEEP.mkdir(exist_ok=True)
for name in ("r123.py", "r123_journey.sh", "r123_review_text.py"):
    shutil.copyfile(T / name, KEEP / name)


def patch(name, pairs):
    p = T / name
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        assert s.count(old) == 1, (name, s.count(old), old[:80])
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8", newline="\n")
    print("patched", name, len(pairs), "place(s)")


patch("r123.py", [
    ('    PICS_PART = len(list(SCREENS.glob("part3-*.png"))) or len(list(SCREENS.glob("*-*.png")))\n',
     '    PICS_PART = len(list(SCREENS.glob("payments-*.png"))) or len(list(SCREENS.glob("part3-*.png")))  # part three alone: the other journeys write their own prefixes into the same folder\n'),
    ('''    f"{READN} lần đọc ({', '.join(READS)}); {PICS_PART} ảnh ở `$W/evidence/AD-59/screens-123/`" + (f" (tổng {PICS_ALL} ảnh của {JOURNEYS} hành trình ở lần chạy này)" if PICS_ALL >= PICS_PART else "") + (f". Chromium {BROWSER}." if BROWSER else "") + " "''',
     '''    f"{READN} lần đọc ({', '.join(READS)}); {PICS_PART} ảnh của ba mục phần ba ở `$W/evidence/AD-59/screens-123/`" + (f" (tổng {PICS_ALL} ảnh của {JOURNEYS} hành trình ở lần chạy dưới khóa)" if PICS_ALL > PICS_PART else "") + (f". Chromium {BROWSER}." if BROWSER else "") + " "'''),
    ('''          f"; {PICS_PART} ảnh ở `$W/evidence/AD-59/screens-123/`" + (f" (tổng {PICS_ALL})" if PICS_ALL >= PICS_PART else "") + " |")''',
     '''          f"; {PICS_PART} ảnh của ba mục phần ba ở `$W/evidence/AD-59/screens-123/`" + (f" (tổng {PICS_ALL} ảnh của {JOURNEYS} hành trình)" if PICS_ALL > PICS_PART else "") + " |")'''),
    ("ledger_lines_prev=len(PREV_LED) - 1)", "ledger_lines_prev=len(PREV_LED) - (1 if PREV_LED[-1] == \"\" else 0))  # wc -l: a trailing newline ends the last line"),
    ('''          + f"Ba tác tử con của cùng một phiên làm việc (không phải người phản biện độc lập), đều chạy xong trước khi lấy khóa: tác tử chỉ đọc đọc trọn sổ ({DUP['ledger_lines_prev']} dòng; {AG['reader']['ag_reader_tokens']} token và {AG['reader']['ag_reader_tools']} lần dùng công cụ); "
          f"tác tử trang: một tác tử viết trên bản sao trang phần ba, không phải trong repo thật ({AG['page']['ag_page_tokens']} token và {AG['page']['ag_page_tools']} lần dùng công cụ); "
          f"tác tử công cụ: một tác tử viết trên bản sao script chốt của lượt ({AG['records']['ag_records_tokens']} token và {AG['records']['ag_records_tools']} lần dùng công cụ); "
          f"phiên chính đọc lại diff và hành trình, đọc script chốt từng dòng theo đúng thứ tự pha khóa, vá và tập dượt trên bản sao tạm với tệp hạng mục thật trước khi lấy khóa. "''',
     '''          + f"Ba tác tử con của cùng một phiên làm việc (không phải người phản biện độc lập), đều chạy xong trước khi lấy khóa: sổ đọc trọn bởi một tác tử chỉ đọc ({DUP['ledger_lines_prev']} dòng; {AG['reader']['ag_reader_tokens']} token và {AG['reader']['ag_reader_tools']} lần dùng công cụ); "
          f"trang phần ba và script chốt của lượt mỗi thứ do một tác tử viết trên bản sao, không phải trong repo thật (trang: {AG['page']['ag_page_tokens']} token và {AG['page']['ag_page_tools']} lần dùng công cụ; "
          f"công cụ chốt: {AG['records']['ag_records_tokens']} token và {AG['records']['ag_records_tools']} lần dùng công cụ); "
          f"phiên chính đọc lại diff và hành trình, đọc script chốt từng dòng theo đúng thứ tự pha khóa, vá và tập dượt trên bản sao tạm với tệp hạng mục thật trước khi lấy khóa. "'''),
    ('''còn dòng nhật ký của lượt đó ở lưu trữ ghi «hai tệp phép thử đã có» mới sai số và đã đính chính; ''',
     '''còn dòng nhật ký của lượt đó ở lưu trữ ghi «hai tệp phép thử đã có» là chỗ sai số (đã đính chính); '''),
    ('''          f"ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |")''',
     '''          f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |")'''),
])
patch("r123_journey.sh", [
    ('''date "+JOURNEY start %H:%M:%S (attempt $N)"
env -u AMC_TEST_PG "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short tests/browser_billing.py > "$T/r123-journey-$N-body.log" 2>&1''',
     '''date "+JOURNEY start %H:%M:%S (attempt $N)"
# the journeys write their screenshots and observation files under the lock (precedent of run 120): the numbers of the closing
# are measured on this run, not on the page agent's run on the clone. Every journey writes its own prefix into the same folder.
SCREENS="$WS/evidence/AD-59/screens-123"; mkdir -p "$SCREENS"
echo "screenshots folder $SCREENS held $(ls -A "$SCREENS" | wc -l | tr -d ' ') file(s) before this attempt"
AMC_BILLING_SCREENSHOTS="$(cygpath -m "$SCREENS")" env -u AMC_TEST_PG "$PY" -X utf8 -m pytest -q -p no:cacheprovider --tb=short tests/browser_billing.py > "$T/r123-journey-$N-body.log" 2>&1'''),
    ('''# The red run on the old page was produced by the page agent on the clone BEFORE the lock.''',
     '''# The red run on the old page was produced by the page agent on the clone BEFORE the lock (its log is copied to
# logs/AD-59i-journey-red.log before the lock, byte for byte). AMC_BILLING_SCREENSHOTS = $WS/evidence/AD-59/screens-123.'''),
])
patch("r123_review_text.py", [
    ('''{N['clones_window']} thư mục bản sao tập dượt ({N['clones']} kể cả trước cửa sổ); ''',
     '''{N['clones_window']} thư mục bản sao tập dượt của cửa sổ; '''),
    ('''({N['clones']} thư mục; chỉ với sự đồng ý của chủ dự án vì là xóa dữ liệu)''',
     '''({N['clones']} thư mục khi đo ở lượt {N['this_run']}, kể cả bản sao tập dượt của chính lượt này; chỉ với sự đồng ý của chủ dự án vì là xóa dữ liệu)'''),
])
MARK.write_text("patch 2 applied\n", encoding="utf-8")
print("patch 2 applied")
