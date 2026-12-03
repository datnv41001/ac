# AMC-SALES-MARK-EXPLANATION-01

1. **Task ID** · AMC-SALES-MARK-EXPLANATION-01.
2. **Bối cảnh** · Reviewer TR-46 đánh giá 24/32 lời khách và 20/20 phiếu Catalog dùng ngay. Tám lời khách thiếu lý do. Reviewer chỉ ra rủi ro giữ nhầm số khi ghi chú vạch kia dẫn revision vắng mặt.
3. **Mục tiêu** · Sales giải thích được vì sao cần chờ và vẫn gửi ngay dữ kiện đủ nguồn.
4. **Căn cứ** · SALES-ADVICE/1 và báo cáo độc lập TR-46 SHA-256 `b33d22500117cfe00142121c29b6f7bf3b1dfbd3baa86d5c0eba682650d85c39`.
5. **Baseline** · datnv41001/ac, research/amc-sales-mark-authority, `78ddc6476c7bb32261da0e9c93b2a1194d966951`.
6. **Phạm vi** · Lời khách cho hai loại thiếu căn cứ và hiệu lực của ghi chú giới hạn rõ một vạch.
7. **Ngoài phạm vi** · Thay rubric, chạy bộ kín lịch sử, sửa runtime phát hành, merge hoặc triển khai.
8. **Yêu cầu** · Nêu đúng vạch ghi trên nhãn và trong trích đoạn; chỉ ra phiếu chưa ghi vạch. Chỉ ngưng báo số khi thông báo có thể ảnh hưởng vạch đang xét.
9. **Kỹ thuật** · Giữ contract JSON, CLI, standard library, Python 3.12.14 và cơ chế kiểm nguồn.
10. **Nghiệm thu DEV** · Tám lời sửa vẫn giữ trường độc lập, công việc và điều kiện chuyển tiếp. Kiểm revision thiếu ở vạch kia, vạch hỏi và thông báo phạm vi chưa rõ.
11. **Kiểm thử** · RED/GREEN, ca DEV mới hai chiều, đối chiếu CLI trên cùng byte, kiểm riêng delta trên DEV TR-46 công khai.
12. **An toàn** · Dữ liệu tổng hợp, worker cục bộ tối thiểu, kiểm checksum, giữ quyền đóng và kết quả âm.
13. **Tài liệu** · Cập nhật đầu HANDOFF và lộ trình nghiên cứu.
14. **Bằng chứng** · Input, stdout, SHA-256, phiếu so sánh, log, manifest và bundle có thể kiểm lại.
15. **Dừng và bàn giao** · Dừng nếu sai pin hoặc sai ranh giới. Phiên bản có thể quay về parent. Independent Reviewer nhận bản đã khóa để chấm độ dùng ngay.

## Lời gửi khách

Với TR-46, bốn ca nhãn khác trích đoạn nêu cả hai vạch theo thứ tự trên nguồn. Ví dụ “Nhãn trên phiếu ghi vạch mồi, nhưng phần mô tả ghi vạch mồi sâu.” Bốn ca có số nhưng chưa có vạch nêu “Phiếu hiện có chưa ghi số đo đến vạch nào.” Trong cả hai trường hợp, Sales giữ dung tích, trả màu vòng ngoài và trả khối lượng lõi kèm điều kiện cân khi khách hỏi. [Trích đoạn khác nhãn](MARK-EXPLANATION-LABEL.json) · [Phiếu chưa ghi vạch](MARK-EXPLANATION-UNMARKED.json)

Đối chiếu byte nguồn và stdout cũ của 32 ca DEV TR-46 với gói đã khóa. Tám JSON có đúng hai trường thay đổi là `customer_reply` và `missing`. Các trường thể hiện quyết định, claim và việc giao Catalog đều khớp. 24 stdout còn lại giống nguyên byte.

## Kiểm trường hợp thiếu revision

Fixture BC-64 dùng bình chiết mẫu bản cổ rộng khi gắn vòi ở rãnh trên. Số hiện hành đến vạch rót là 0,84 L và đến vạch rót nhanh là 1,26 L. Đổi chiều hỏi và thêm câu hỏi khối lượng cho mỗi hồ sơ. Hai revision được cấp cùng byte đầu vào qua CLI.

| Hồ sơ trên DEV mới | Số ca | Kết quả |
|---|---:|---|
| Nhãn khác trích đoạn, hoặc phiếu chưa ghi vạch | 8 | PARTIAL, giải thích rõ nguyên nhân và chuyển đúng phần cần Catalog xác minh. |
| Ghi chú chỉ đình chỉ vạch kia, revision dẫn vắng mặt hoặc tên tài liệu thiếu revision | 8 | ANSWER, trả đúng số từ MS; Sales hoàn tất việc. Parent giữ thừa cả tám số. |
| Cùng ghi chú nhưng đình chỉ đúng vạch hỏi | 8 | PARTIAL, giữ số và yêu cầu Catalog đối chiếu phiên bản tài liệu. |
| Tên vạch chưa xác định hoặc phần dẫn tài liệu có thêm lệnh ngừng cả hai vạch | 8 | PARTIAL, giữ phần cần làm rõ và trả độc lập màu hoặc khối lượng. |

Phạm vi loại trừ một ghi chú chỉ gồm vạch khác đã định danh trên đúng đại lượng và một tham chiếu đơn. Chấp nhận tên/ID tài liệu từ nguồn, mã phiếu riêng hoặc tiêu đề mới được đặt trong ngoặc kép với revision đơn khi có. Phần dẫn tài liệu tự do chưa xác định được ranh giới vẫn cần Catalog. Đây là giới hạn của bộ đọc tất định.

Parent đạt 16/32 và candidate đạt 32/32 theo các điều kiện DEV mới. Ba đối chứng công khai D1–D3 giữ nguyên byte. Hồi quy Sales đạt 225/225 unittest, gồm bảy test mới. Bộ pytest toàn ứng dụng chưa chạy do interpreter thiếu pytest. Không đo thời gian tiết kiệm hoặc sự chấp nhận của doanh nghiệp.

## Bằng chứng và bước review

Gói ZIP có log RED, GREEN, bundle, manifest, input và stdout từng revision. Lệnh dùng Python 3.12.14 `-I -S -B -X utf8` với `run_dev.py green-final`, `demo.py` và `recheck_tr46.py`. Hãy kiểm tám lời khách theo mức gửi nguyên văn và đối chiếu cả hai chiều thiếu revision trên BC-64. Kết quả độc lập MH-73, HOLDOUT-01/02, R2 cùng trạng thái R1 giữ nguyên theo receipt lịch sử.
