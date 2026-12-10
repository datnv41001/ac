# AMC-SALES-QUALIFIED-READING-01

1. **Task ID** · AMC-SALES-QUALIFIED-READING-01.
2. **Bối cảnh** · Reviewer dùng ngay 10/24 lời đáp của parent. Bốn ca thiếu số đo đã có nguồn và mười hai ca tạo việc Sales từ câu nhắc lại. Hai ca gặp cả hai lỗi.
3. **Mục tiêu** · Khách nhận ngay số đo cùng điều kiện áp dụng. Catalog và Sales chỉ nhận việc còn mở.
4. **Căn cứ** · SALES-ADVICE/1, yêu cầu PO về MT M7, [hồ sơ vòng trước](MEASURE-RECAP.md) và receipt reviewer SHA-256 `0d7bc1c01e05e4cdfda726fa0323c581ff40652009b99d7f56b088c8f942df52`.
5. **Baseline** · datnv41001/ac, research/amc-sales-measure-recap, `39488f07e3fc4b2b13ef5947b0fcbfe8b16bcab5`.
6. **Phạm vi** · Chiều cao toàn sản phẩm có cấu hình tháo chân và tư thế mặt đo. Nhắc lại trường đã hỏi, có thể kèm yêu cầu mới.
7. **Ngoài phạm vi** · Thử lại bộ kín, release, model, thay đổi contract.
8. **Yêu cầu** · Dẫn đúng giá trị, đơn vị, nguồn và toàn bộ qualifier. Kiểm từng phần cần trả lời và từng hành động nội bộ.
9. **Kỹ thuật** · CLI Sales hiện có, Python 3.12.14 stdlib, deterministic.
10. **Nghiệm thu** · Có nguồn phù hợp thì trả ngay. Phiếu trái cấu hình, đã thu hồi, phủ định hoặc xung đột tiếp tục cần xác minh.
11. **Phép kiểm** · RED/GREEN, ca mới với nguồn khác MT, kiểm riêng MT trên câu hỏi mới, đối chứng về phạm vi, hướng đặt và ý định, hồi quy Sales.
12. **An toàn** · Dữ liệu tổng hợp, worker dev cục bộ bỏ credential, chặn socket và tiến trình con.
13. **Tài liệu** · Cập nhật handoff, roadmap và first return đại diện.
14. **Bằng chứng** · Commit/tree, đầu vào, stdout/stderr, parent/candidate, hai nhóm kết quả tách riêng, manifest SHA-256.
15. **Dừng và bàn giao** · Bảo toàn các first return trước đây; rollback về parent. Independent Reviewer kiểm lời khách và phần việc giao nhân viên trên ca riêng.

## Số đo MT và 18 ca DEV mới

Đã lấy đúng một dòng MT, revision M7, bảng đo 3 mục H từ bằng chứng reviewer đã khóa. Với câu hỏi mới về BT-64 bản thấp đặt ngang sau khi tháo cả bốn chân, parent trả HOLD. Candidate trả ANSWER, dẫn MT và ghi nguyên 383 mm cùng hai điều kiện. [First return trên câu hỏi mới](QUALIFIED-READING-MT.json). Đây là ca đích danh của PO, tính riêng khỏi DEV.

Trong 18 ca DEV về bàn soi gốm GS-72, mỗi tình huống có ba cách nhắc và hai trạng thái mã vách. Parent đạt 0/18 và candidate đạt 18/18 khi kiểm đồng thời lời khách, nguồn và việc nội bộ.

| Câu nhắc kết thúc bằng SKU hoặc đi kèm câu hỏi có SKU ở cuối | Kết quả DEV |
|---|---|
| Chỉ nhắc lại thông tin vừa hỏi | 6/6 giữ phần đã có nguồn. Khi mã vách tranh chấp, chỉ giao Catalog đối chiếu hai phiếu. |
| Hỏi thêm chiều cao, có phiếu đúng cấu hình | 6/6 trả ngay 276 mm với điều kiện tháo chân và mặt bàn đặt nằm ngang. |
| Hỏi thêm chiều cao, thiếu phiếu đúng biến thể | 6/6 giữ phần trả được và giao đúng cấu hình cần đo. |

170/170 unittest Sales đạt, gồm 12 test mới. Đối chứng kiểm cách hỏi đảo vị trí tư thế và cấu hình, SKU lạ, nguồn hết hiệu lực, tư thế khác, lời phủ định, phiếu mâu thuẫn và yêu cầu giá bán thực sự đi kèm. Ba đầu ra DEV công khai gốc giữ nguyên byte. Lệnh tập trung là `python -I -S -B -X utf8 research/sales_advice/test_qualified_reading.py`. CLI là `python -I -S -B -X utf8 research/sales_advice/advice.py`, nhận JSON qua stdin. Bộ pytest toàn ứng dụng chưa chạy vì môi trường Python stdlib thiếu pytest.

Reviewer cần thử thêm cách nhắc và cách mô tả tư thế trên sản phẩm khác. Bằng chứng hiện tại chỉ bao phủ các cách diễn đạt đã thử. R2 giữ NO-GO tại `96edee28`; R1 giữ 12/12 NOT_RUN.
