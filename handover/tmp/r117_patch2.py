"""Run 117: three counted changes to the closing script after reading the rows of the second rehearsal.
1. the remarks sentence of «Lượt trước» starts in lower case after a semicolon;
2. the red runs of the clone with the NEW page are split by side (test side / page side), read from tmp/r117-journey-clone.json:
   keys new_page_red_runs, new_page_red_test_side, new_page_red_page_side (the three must add up);
3. the lesson says the same split.
Usage: r117_patch2.py <path of tmp/r117.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8").replace("\r\n", "\n")
before = len(text)


def swap(old, new, count=1):
    global text
    found = text.count(old)
    assert found == count, (found, count, old[:90])
    text = text.replace(old, new)


swap("REMARKS = (f\"Bản đọc trọn nêu chỗ cũ", "REMARKS = (f\"bản đọc trọn nêu chỗ cũ")
swap("c.fact(test_side_red_attempts_with_new_page=TESTRED)\n",
     "TESTRED_T = int(CLONEJ.get(\"new_page_red_test_side\", 0))  # of them, faults of the TEST file\n"
     "TESTRED_P = int(CLONEJ.get(\"new_page_red_page_side\", 0))  # of them, faults of the PAGE (how a date is written)\n"
     "assert TESTRED == TESTRED_T + TESTRED_P, (TESTRED, TESTRED_T, TESTRED_P)\n"
     "c.fact(test_side_red_attempts_with_new_page=TESTRED, test_side_red_test_file=TESTRED_T, test_side_red_page=TESTRED_P)\n")
SPLIT = "{TESTRED} lần chạy đỏ nữa trước lần xanh cả tệp ({TESTRED_T} ở phía phép thử: số tiền gõ tay, nhãn tra không phải chuỗi con của nhãn, thứ tự danh sách do máy chủ quyết; {TESTRED_P} ở phía trang: cách ghi ngày)"
swap("                + (f\"; với trang mới trên bản sao {TESTRED} lần chạy đỏ nữa vì lỗi phía phép thử (số tiền gõ tay, nhãn tra không phải chuỗi con của nhãn, định dạng ngày của trình duyệt, thứ tự danh sách do máy chủ quyết) trước lần xanh cả tệp\" if TESTRED else \"\")\n",
     "                + (f\"; với trang mới trên bản sao " + SPLIT + "\" if TESTRED else \"\")\n")
swap("với trang mới trên bản sao {TESTRED} lần chạy đỏ vì lỗi phía phép thử rồi một lần xanh cả tệp, hai hành trình đạt dưới khóa ({J['passed']} đạt, {J_S} s)",
     "với trang mới trên bản sao {TESTRED} lần chạy đỏ nữa ({TESTRED_T} ở phía phép thử, {TESTRED_P} ở phía trang) trước lần xanh cả tệp, hai hành trình đạt dưới khóa ({J['passed']} đạt, {J_S} s)")
swap("với trang mới trên bản sao {TESTRED} lần chạy đỏ vì lỗi phía phép thử rồi một lần xanh cả tệp; hai hành trình đạt dưới khóa ({J_S} s); ",
     "với trang mới trên bản sao {TESTRED} lần chạy đỏ nữa ({TESTRED_T} ở phía phép thử, {TESTRED_P} ở phía trang) trước lần xanh cả tệp; hai hành trình đạt dưới khóa ({J_S} s); ")
swap("         f\"{words(TESTRED) if TESTRED else 'không có'} lần chạy đỏ khác trên bản sao đều ở phía phép thử (số tiền gõ tay thay vì tính, nhãn tra không phải chuỗi con của nhãn, định dạng ngày của trình duyệt, thứ tự danh sách do máy chủ quyết): phép thử mới cũng phải được kiểm như mã. Lượt {RUN}.\")\n",
     "         f\"{words(TESTRED) if TESTRED else 'không có'} lần chạy đỏ khác trên bản sao chia hai phía: {words(TESTRED_T)} ở phía phép thử (số tiền gõ tay thay vì tính, nhãn tra không phải chuỗi con của nhãn, thứ tự danh sách do máy chủ quyết) và {words(TESTRED_P)} ở phía trang (cách ghi ngày): phép thử mới và trang mới phải được kiểm như nhau. Lượt {RUN}.\")\n")
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print(f"r117.py patched: {before} -> {len(text)} characters; three changes; compiles")
