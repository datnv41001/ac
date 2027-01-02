# F1 · Sổ số liệu chuẩn

Chạy từ gốc kho trong môi trường kiểm thử AMC. Lệnh dựng lại [mẫu giả](../tests/fixtures/reference_ledger.json) cho từng tình huống, không gửi tin hay ghi vào hệ thống kinh doanh.

```sh
python -B -X utf8 -m pytest -q -p no:cacheprovider tests/test_reference_ledger.py
```

SQLite chạy mặc định. Để kiểm cả hai, đặt `AMC_TEST_PG=1` và `DATABASE_URL` trỏ tới PostgreSQL cục bộ đã chạy migration, tên riêng bắt đầu bằng `amc_test`, dùng tài khoản runtime. Khi nghiệm thu phải có kết quả cho cả hai, không tính lượt bỏ qua.

## Đối chiếu theo tháng và theo nhóm đơn

Đơn vị trong bảng là **triệu đồng**. Tệp mẫu lưu số nguyên VND. Kỳ tính theo giờ Việt Nam.

| Kênh | Yêu cầu tháng 1 | Chi tháng 1 | Đơn tháng 1 | Sổ tháng 1 | Sổ tháng 2 | Đơn tháng 1 đến hết tháng 2 |
|---|---:|---:|---|---:|---:|---:|
| A | 60 | 6 | 30 + 10 + 10 + 10 | 60 | −24 | 36 |
| B | 20 | 4 | 12 + 12 + 12 | 36 | — | 36 |
| **Tổng** | **80** | **10** | **7 đơn** | **96** | **−24** | **72** |

A-01 hoàn lúc 00:10 ngày 01/02/2025 (17:10 UTC ngày 31/01). Sổ kỳ cộng bút toán theo `month`. Nhóm đơn chọn `sale_month` tháng 1 và cộng cả điều chỉnh đến hết tháng 2. Dòng `later_changes` chỉ để tra cứu, cộng lại sẽ trừ hai lần. Dấu — là không có bút toán.

[Phép thử](../tests/test_reference_ledger.py) tạo đơn và hoàn qua API nội bộ. Hàm `source_state` dựng 80 yêu cầu A-01…A-60 và B-01…B-20 cùng liên kết phiên và chi phí giả để gọi [by_source](../app/revops.py) trên bút toán API. Đây là phép đối chiếu trong lab. Đường nhập tay chưa ghi các liên kết này vào cơ sở dữ liệu.

## Từ điển dùng chung

| Chỉ tiêu | Cách đếm và nơi kiểm |
|---|---|
| Yêu cầu | Một nhu cầu có mã riêng trong phạm vi tổ chức, khách hàng và chiến dịch. Hai công trình chung điện thoại vẫn có hai phiếu. [observation](../app/campaign_operations_crm.py) |
| Khách đủ điều kiện | Đếm theo yêu cầu đang mở ở mức MQL, đủ thông tin và chờ Sales nhận. [assess](../app/rfq_qualification.py) |
| Sales đã nhận | Mức SQL cần người được giao còn quyền và chính người đó xác nhận kèm phản hồi. Chỉ phân công chưa đủ. [accepted_by_recipient](../app/rfq_qualification.py) |
| Báo giá | Một đề nghị có phiên bản. Tách bản nháp, bản được duyệt và quyền chốt theo điều kiện hiện tại. [review](../app/rfq_quotes.py) |
| Đơn | Sổ chỉ tính lần ghi bán đầu tiên của đơn đã xác nhận. Hoàn, hủy và sửa giá là điều chỉnh. [ledger](../app/period_report.py) |
| Doanh thu ròng | Tổng bút toán có dấu gồm bán, sửa giá, hoàn và hủy. Chỉ tiêu này chưa trừ chi phí và chưa chứng minh đã thu tiền. [\_figures](../app/period_report.py) |
| Tiền thực thu | Tiền có chứng từ thu đã đối chiếu. Mẫu chưa có nguồn, để trống thay vì ghi 0. [\_unmeasured](../app/weekly_report_figures.py) |
| Chi phí | Cộng một lần cho mỗi hoạt động đã thực hiện trong tháng, dù tạo nhiều đơn. Không dùng hạn mức hay ngân sách dự kiến. [source_totals](../app/revops.py) |

## Chạy riêng từng biến thể

- Mất nguồn B-03 chuyển 12 sang chưa rõ nguồn. A còn 36, B còn 24, tổng 72.
- Gửi lại REF-1 giữ một bút toán. Thay bằng REF-X và REF-Y mỗi lần 12 thì có hai bút toán. Cả hai cách đều còn 72.
- Hai thương hiệu cùng tổ chức và một khách thuộc tổ chức khác cùng dùng A-01. Hoàn chỉ tác động đúng chiến dịch. Đọc chéo trái quyền trả 404.
- Rút đồng ý trước bước tiếp theo loại đúng người khỏi danh sách. Hai công trình chung số giữ quyền theo từng phiếu. Đổi giá phạm vi công việc đã ký phải ký lại trước khi tiếp nhận.
