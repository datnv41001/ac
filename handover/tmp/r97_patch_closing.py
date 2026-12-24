"""Run 97: patch r97.py after reading the provisional preview and checking its claims by command.
Each replacement must match exactly once.
Usage: r97_patch_closing.py <r97.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
EDITS = [
    # the SQLite red runs: one cause was the product (a missing read route), the others the tests; no run-to-cause mapping is claimed
    ("{SQ_FAILED} trong {SQ_TRIES} lần SQLite đỏ vì phép thử (đếm sự kiện audit trước khi tạo ứng viên; một dấu ngoặc đặt sai chỗ trong phép thử SQL thô; thiếu route đọc một kết quả; hai kết quả cùng ngày đăng làm thứ tự danh sách không xác định).",
     "{SQ_FAILED} trong {SQ_TRIES} lần chạy SQLite đỏ trước khi xanh: trong đó mã còn thiếu route đọc một kết quả (phép thử hành trình bắt, thêm route); những lỗi còn lại ở phía phép thử (đếm sự kiện audit trước khi tạo ứng viên; một dấu ngoặc đặt sai chỗ trong phép thử SQL thô; hai kết quả cùng ngày đăng làm thứ tự danh sách không xác định).", 1),
    # the caps rule of the NEXT review
    ("Giữ quy định review lần thứ {N['review_no']}: tối đa 700", "Giữ quy định review lần thứ {N['next_review_no']}: tối đa 700", 1),
    # the part-five raw-SQL tests read a state code per statement (raw_sqlstate), they do not chain statements
    ("phép thử SQL thô phụ thuộc nhau trong MỘT giao dịch (`raw_sequence`), một `UPDATE` sai vai đọc số dòng (`raw_update`);",
     "phép thử SQL thô mỗi câu một lần đọc mã trạng thái (`raw_sqlstate`), một `UPDATE` sai vai đọc số dòng (`raw_update`);", 1),
    ('"influence_outcomes", "raw_sequence", "raw_update", "AMC_TEST_PG=1"]', '"influence_outcomes", "raw_sqlstate", "raw_update", "AMC_TEST_PG=1"]', 1),
    # the run of the decision of part two: read from the ledger, not from arithmetic
    ("part2_run=values[0] - 3,", "part2_run=PART2_RUN,", 1),
    # the stale rows: only what a command showed
    ("Dòng lỗi thời còn lại của sổ (bản đọc trọn lượt {RUN} của một tác tử chỉ đọc): dòng «Kế tiếp» còn nói AD-58 mở và gói XD-02 còn nháp; dòng Milestone ghi AD-36 đóng lúc 00:11 trong khi mục 7 và mục 9 ghi 00:10; «Blocker | Không» trong khi ba hạng mục BLOCKED-OWNER; dòng AGY-03 và SAA-05 ở mục 11 chưa nhắc AD-58 đã đóng và AD-59 đã mở; dòng «Sàn test» còn ghi «phiếu AD-57, AD-58 ở mục 8» trong khi phiếu đã sang lưu trữ phần E — sửa dần ở các lượt review bằng phép thay có đối chiếu. ",
     "Dòng lỗi thời còn lại của sổ (bản đọc trọn lượt {RUN} của một tác tử chỉ đọc, kiểm lại bằng lệnh ở lượt này): dòng «Milestone» ở mục 0 ghi `AD-36` đóng lúc 00:11 ngày 12/12/2026 trong khi dòng M2 ở mục 9 ghi 00:10; dòng AGY-03 ở mục 11 còn dừng ở «AD-58 mở ở lượt 01:12 ngày 14/12/2026», chưa nhắc AD-58 đã đóng; dòng SAA-05 ở mục 11 còn nói phần ngoài tín hiệu nghiệm thu «cần hạng mục» trong khi AD-59 đã có ở mục 7; các câu đo cũ ở dòng «Sàn test» còn ghi «phiếu AD-57 ở mục 8» và «phiếu AD-58 ở mục 8» trong khi hai phiếu đã sang lưu trữ phần E — sửa dần ở các lượt review bằng phép thay có đối chiếu. ", 1),
    # the owner list: the same list as the «Chờ chủ dự án» sentence of section 0
    ("một câu hỏi của AD-40, đề xuất G-7, G-9 và G-10 (bổ sung ở lượt 97 cho khớp dòng «Chờ chủ dự án» ở mục 0).",
     "một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10 (cùng danh sách với câu «Chờ chủ dự án» của mục 0; bổ sung ở lượt 97).", 1),
]
for old, new, count in EDITS:
    assert text.count(old) == count, (text.count(old), old[:70])
    text = text.replace(old, new)
# the facts behind the two edited texts
anchor = "N = c.fact(run=RUN, prev=values[0],"
assert text.count(anchor) == 1
text = text.replace(anchor, '''knext_row = c.rows[c._line("| Kế tiếp |")]
PART2_RUN = int(re.search(r"Lượt (\\d+) \\(\\d\\d:\\d\\d\\): mã phần hai của `?AD-60", knext_row).group(1))
assert PART2_RUN == RUN - 3, PART2_RUN
assert c.rows[c._line("| Việc kế |")].count("Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), một câu hỏi của AD-40, đề xuất G-7, G-8, G-9 và G-10.") == 1
milestone = c.rows[c._line("| Milestone |")]
assert milestone.count("`AD-36` đóng ở mức L2 ở lượt 00:11 ngày 12/12/2026") == 1
m2 = [r for r in c.rows if r.startswith("**M2 · Năng lực AI") and "`AD-36` đóng ở lượt 00:10 ngày 12/12/2026" in r]
assert len(m2) == 1 and m2[0].count("AD-36 đóng ở lượt 00:10 ngày 12/12/2026") == 1
agy = c.rows[c._line("| AGY-03 ở sandbox")]
assert agy.count("AD-58 mở ở lượt 01:12 ngày 14/12/2026") == 1
assert "cần hạng mục" in c.rows[c._line("| SAA-05 ở sandbox")]
san_row = c.rows[c._line("| Sàn test |")]
assert san_row.count("phiếu AD-57 ở mục 8") == 1 and san_row.count("phiếu AD-58 ở mục 8") == 1
N = c.fact(run=RUN, prev=values[0],''')
assert "raw_sequence" not in text and "{N['review_no']}: tối đa" not in text
path.write_text(text, encoding="utf-8")
print("patched", len(EDITS) + 1, "edits")
