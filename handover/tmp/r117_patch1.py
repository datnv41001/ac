"""Run 117: six counted changes to the closing script of the records agent, found by reading its rehearsal preview in the main
session. Every replacement asserts its number of occurrences; a refused patch leaves the file unchanged (exit not 0).
1. the checkpoint's «Việc ưu tiên» sentence does not repeat the passage that follows it (the rehearsal committed it twice);
2. «Lượt trước» says who wrote the page when no code agent exists (the main session, on a scratch clone);
3. «Lượt trước» names the remarks of this run's full read (repaired, and only reported);
4. the risk row, the journal row and the journey measurement name the red runs on the clone that came from the TEST side;
5. the lesson tells how the clock fault was found (by reading, before any red run) and what the seven red runs were;
6. the picture count of the journey: all the pictures of the folder, with the share of the new journey.
Usage: r117_patch1.py <path of tmp/r117.py>"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8").replace("\r\n", "\n")  # the replacements are written with LF and the file gets its own line ends back
before = len(text)


def swap(old, new, count=1):
    global text
    found = text.count(old)
    assert found == count, (found, count, old[:80])
    text = text.replace(old, new)


# 1. the doubled passage of the checkpoint
pattern = re.compile(r'\+ \(RUNNING_NOTE if RUNNING else ""\)\n[ \t]*\+ f"; bảng điều khiển `/operator/\*`.*?lưu trữ phần E\)\."\),\n', re.S)
assert len(pattern.findall(text)) == 1, len(pattern.findall(text))
text = pattern.sub('+ (RUNNING_NOTE if RUNNING else "")),\n', text)

# 2. who wrote the page
swap("    AGENTS_TEXT += f\"trang phần một do một tác tử viết trên bản sao, không phải trong repo thật ({CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ); \"\n",
     "    AGENTS_TEXT += f\"trang phần một do một tác tử viết trên bản sao, không phải trong repo thật ({CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ); \"\n"
     "else:\n"
     "    AGENTS_TEXT += \"trang phần một và hành trình Chromium của lượt này do phiên chính viết trên bản sao, không phải trong repo thật; \"\n")

# 3. the remarks of this run's full read
swap("c.replace(\"| Lượt trước |\", (\n",
     "REMARKS = (f\"Bản đọc trọn nêu chỗ cũ hoặc mâu thuẫn và chỗ diễn đạt; kiểm bằng lệnh: {c.fact(remarks_repaired=3)['remarks_repaired']} đúng và sửa ở lượt này (câu «Chưa có người chấm.» đứng hai lần ở dòng «Chất lượng đầu ra» của mục 12; cụm «không tự tạo lịch mới» đứng hai lần trong khối checkpoint; câu «Việc kế» thiếu «phần ba», viết lại ở bàn giao của lượt này); \"\n"
     "           \"chỉ báo, chưa sửa: dòng «Milestone» vẫn ghi «M2 · năng lực AI đang làm» trong khi phần còn lại của M2 chờ chủ dự án; dòng rủi ro của hành trình `browser_billing` ghi người quyết là AD-08 (đã đóng); dòng mục 10 «Thanh toán: PSP, hóa đơn, thuế» đã cũ (mục 10 được bảo vệ). \")\n"
     "c.replace(\"| Lượt trước |\", (\n")
swap("+ AGENTS_TEXT + f\"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |\"))", "+ AGENTS_TEXT + REMARKS + f\"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |\"))")

# 4. the red runs of the clone that came from the test side
swap("assert set(CLONEJ) >= {\"red\", \"green\"} and CLONEJ[\"red\"] >= 1 and CLONEJ[\"green\"] >= 1, CLONEJ\n",
     "assert set(CLONEJ) >= {\"red\", \"green\"} and CLONEJ[\"red\"] >= 1 and CLONEJ[\"green\"] >= 1, CLONEJ\n"
     "TESTRED = int(CLONEJ.get(\"test_side_red_attempts_with_new_page\", 0))  # red runs with the NEW page on the clone, caused by the test file\n"
     "c.fact(test_side_red_attempts_with_new_page=TESTRED)\n")
swap("                f\"xanh {CLONEJ['green']} lần; chưa sửa gốc\")",
     "                f\"xanh {CLONEJ['green']} lần\"\n"
     "                + (f\"; với trang mới trên bản sao {TESTRED} lần chạy đỏ nữa vì lỗi phía phép thử (số tiền gõ tay, nhãn tra không phải chuỗi con của nhãn, định dạng ngày của trình duyệt, thứ tự danh sách do máy chủ quyết) trước lần xanh cả tệp\" if TESTRED else \"\")\n"
     "                + \"; chưa sửa gốc\")")
swap("đỏ trên trang cũ ({RED[0]} lỗi), hai hành trình đạt ({J['passed']} đạt, {J_S} s)",
     "đỏ trên trang cũ ({RED[0]} lỗi), với trang mới trên bản sao {TESTRED} lần chạy đỏ vì lỗi phía phép thử rồi một lần xanh cả tệp, hai hành trình đạt dưới khóa ({J['passed']} đạt, {J_S} s)")
swap("đỏ trên trang cũ ({RED[0]} lỗi, {RED_S} s); hai hành trình đạt ({J_S} s); ",
     "đỏ trên trang cũ ({RED[0]} lỗi, {RED_S} s); với trang mới trên bản sao {TESTRED} lần chạy đỏ vì lỗi phía phép thử rồi một lần xanh cả tệp; hai hành trình đạt dưới khóa ({J_S} s); ")

# 6. the pictures
swap("PICS = c.fact(pictures=len(list(SCREENS.glob(\"*.png\"))))[\"pictures\"]\n",
     "PICS_ALL = len(list(SCREENS.glob(\"*.png\")))\nPICS_NEW = len(list(SCREENS.glob(\"invoices-*.png\")))\nPICS = c.fact(pictures=PICS_ALL, pictures_new=PICS_NEW)[\"pictures\"]\n")
swap("{PICS} ảnh ở `$W/evidence/AD-59/screens-117/`;", "{PICS} ảnh ở `$W/evidence/AD-59/screens-117/` ({PICS_NEW} của hành trình mới);", count=2)

# 5. the lesson
swap("         f\"hành trình đặt đồng hồ phải vá mọi module đọc nó, nếu không trang hiện ngày thật cạnh ngày giả. Lượt {RUN}.\")\n",
     "         f\"hành trình đặt đồng hồ phải vá mọi module đọc nó, nếu không các đường của module đó đọc ngày thật trong khi trang đọc ngày giả. Phát hiện khi đọc mã trước khi viết hành trình, nên fixture vá cả hai ngay và không có lần chạy đỏ nào cho lỗi này; \"\n"
     "         f\"{words(TESTRED) if TESTRED else 'không có'} lần chạy đỏ khác trên bản sao đều ở phía phép thử (số tiền gõ tay thay vì tính, nhãn tra không phải chuỗi con của nhãn, định dạng ngày của trình duyệt, thứ tự danh sách do máy chủ quyết): phép thử mới cũng phải được kiểm như mã. Lượt {RUN}.\")\n")

compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print(f"r117.py patched: {before} -> {len(text)} characters; six changes; compiles; eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'}")
