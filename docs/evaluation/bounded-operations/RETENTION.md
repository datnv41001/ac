# R71-01 · Văn bản thô của việc AI nằm lại bao lâu

**Kết luận, ngày 02/01/2027.** Trong lab, bản yêu cầu và câu trả lời thô rời bảng hàng chờ (`amc_ops.attempts`) chậm nhất 90 giây sau khi hết hạn giữ, kể cả khi bộ điều phối dừng, **với hai điều kiện: dịch vụ xóa `mailbox-retention` đang chạy và không phiên nào khác giữ dòng đó**. Trước bản này không có giới hạn khi bộ điều phối dừng. **R71-01 vẫn OPEN**: bản sao, WAL, ổ đĩa và việc mở lại sau phục hồi cần hạ tầng thật và người có thẩm quyền. **Phục hồi vẫn BLOCKED.**

## Giới hạn trong mã

Hạn giữ (lease) = thời gian chờ mô hình + 20 giây: 110 giây theo mặc định, 200 giây ở `compose.pool.yaml`, nhỏ nhất 25, lớn nhất 320.

| Tình huống | Văn bản rời bảng khi nào | Do đâu |
|---|---|---|
| Bộ điều phối chạy bình thường | Lượt xử lý kế tiếp sau câu trả lời | `app/pool_dispatch.py` |
| Khóa tri thức đang giữ | Chờ trong hạn giữ, rồi xóa ở lượt kế sau khi hết hạn, dù khóa còn | như trên |
| Bộ điều phối dừng hoặc treo | Hết hạn giữ + 60 giây + nhiều nhất 30 giây | `app/mailbox_retention.py` |
| Phiên khác giữ đúng dòng hàng chờ | Lượt kiểm đầu tiên sau khi dòng được nhả. Mỗi dòng bị giữ làm lượt kiểm chậm thêm tới 5 giây | như trên |
| Dừng cả bộ điều phối và dịch vụ xóa | **Không giới hạn** | Người vận hành |

Số lượt còn mở không vượt số login worker, vì mỗi worker chỉ giữ một lượt. Dịch vụ xóa không đổi trạng thái việc, khoản giữ hay sổ chi phí. Nó giữ lại hai số đếm token và trần token đầu ra để bộ điều phối ghi chi phí khi quay lại.

## Số đo

Đo ở commit `6a6377e7`. PostgreSQL 16.16 trong container lab, dữ liệu tổng hợp, đồng hồ thật, hạn giữ 25 giây, không gọi mô hình.

| Ca | Kết quả |
|---|---|
| Bộ điều phối dừng, không có dịch vụ xóa | Cả 2 lượt còn nguyên văn bản 120 giây sau khi hết hạn, lúc ngừng quan sát |
| Bật dịch vụ xóa muộn | Xóa ở lượt kiểm đầu, 122 giây sau khi hết hạn |
| Dịch vụ xóa chạy sẵn, 3 vòng, 6 lượt | 65 đến 84 giây sau khi hết hạn. Giới hạn 90 |
| Khóa tri thức giữ quá hạn, bộ điều phối sống | 44 lần hoãn, rồi đóng 1,0 giây sau khi hết hạn, khóa vẫn đang giữ |
| Phiên khác giữ dòng run của cả 2 việc | Xóa 66 và 67 giây sau khi hết hạn. Bộ điều phối vẫn sống |
| Phiên khác giữ 2 dòng hàng chờ | Lượt kiểm mất 10,1 giây, báo `busy` 2, lượt kế xóa đủ 2 |
| 12 worker trả lời cùng lúc, bộ điều phối vừa quay lại | Xóa hết sau 0,8 giây |
| 12 lượt quá hạn cùng lúc, chỉ có dịch vụ xóa | Một lượt kiểm 0,22 giây |
| 12 worker trả lời liên tục, 48 câu trả lời | Từ trả lời đến đóng: trung vị 0,11 giây, lâu nhất 0,33 giây |

Đo lại cả năm ca ở `ce34b8ef`: dịch vụ xóa chạy sẵn vẫn xóa sau 65 đến 84 giây. Từ trả lời đến đóng khi dồn việc chậm hơn lần đầu: trung vị 0,21 giây, lâu nhất 0,59 giây. Các kết luận khác không đổi.

Mã cũ bị một phiên treo giữ một run làm dừng cả bộ điều phối: ba phép thử đỏ. Nay bộ điều phối chờ nhiều nhất 1 giây cho khóa đó rồi sang việc kế.

## Dưới lớp SQL và trong bản sao

Một chuỗi ngẫu nhiên đặt trong câu trả lời, rồi tìm lại từng byte.

| Thời điểm | Đọc bằng SQL | Tệp dữ liệu | WAL | Bản sao logic lấy lúc đó |
|---|---|---|---|---|
| Câu trả lời đang chờ | có | có | có | có |
| Đã xóa | không | **có** | **có** | không |
| Sau VACUUM | không | không | **có** | không |
| Sau đoạn WAL mới và hai checkpoint | không | không | **có** | không |

- Bản sao lấy trước lúc xóa, phục hồi sang cơ sở dữ liệu khác, **vẫn có nguyên câu trả lời**. Nó còn 8 việc đang mở, sẽ tự chạy nếu ai bật bộ điều phối và worker ở đó.
- VACUUM làm mất chuỗi trong lần đo này. PostgreSQL không hứa như vậy: trang chưa dùng lại có thể còn byte cũ. VACUUM tự động chỉ chạy khi đủ số dòng chết, không theo giờ.
- Lab tắt lưu trữ WAL. Đoạn WAL cũ bị ghi đè theo lượng ghi (`max_wal_size` 1 GB), không theo giờ.
- Văn bản còn có thể nằm ở bộ nhớ worker, bộ nhớ đệm của máy chủ mô hình và nhật ký PostgreSQL khi một lệnh lỗi. Chưa đo ba chỗ này. Câu trả lời đã qua kiểm được giữ trong `workforce_runs.checkpoints` theo thiết kế.

## Lab nói được gì

| Đã thấy trong lab | Chỉ hạ tầng thật mới trả lời |
|---|---|
| Giới hạn ở bảng hàng chờ khi dừng, khóa và dồn việc với 12 worker | Giới hạn dưới tải và phần cứng thật, có giám sát dịch vụ xóa |
| Bản sao và WAL giữ văn bản lâu hơn bảng | Nhịp sao, thời hạn giữ, kho WAL, replica, snapshot, xóa trên ổ đĩa |
| Bản phục hồi đưa văn bản và việc xếp hàng trở lại | Nguồn đối chiếu độc lập, cách ly, người ký mở lại |

Phần còn lại chờ [gói XD-10](../../AMC-DECISION-PACKAGES.md). Người vận hành dùng [trang phục hồi](RESTORE-OPERATOR.md).

## Chạy lại

Cần PostgreSQL tạm có tên bắt đầu bằng `amc_test` và container của nó ở `AMC_LAB_CONTAINER`. Mất khoảng 12 phút.

```sh
AMC_TEST_PG=1 python -m pytest -q tests/test_mailbox_retention.py
AMC_TEST_PG=1 AMC_MAILBOX_EVIDENCE=<thư mục> python -m pytest -q tests/mailbox_retention_lab.py
```
