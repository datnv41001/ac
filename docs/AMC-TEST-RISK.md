# AMC · Phép thử bị bỏ qua và phép thử chưa có cổng, xếp theo rủi ro

Hai chuyện khác nhau. Phần 1 là phép thử bộ mặc định bỏ qua vì SQLite không có thứ cần kiểm. Phần 2 là tệp pytest không tự tìm thấy, chỉ chạy khi CI gọi tên.

Nhóm xếp theo tên tệp, chưa được người có chuyên môn nghiệp vụ xét. Đạt phép thử trong lab không thay nghiệm thu.

## 1. Bộ mặc định bỏ qua trên SQLite

Đo ngày 02/01/2027 trên `cf57059a`: 3990 phép thử, bỏ qua 1231. Điều kiện chạy chung: `AMC_TEST_PG=1` và PostgreSQL thử đã migration.

| Nhóm | Bảo vệ điều gì | Bỏ qua | Không có nhánh SQLite | Tệp | Tệp chạy mỗi lần đẩy | Quyết định | Lý do |
|---|---|---:|---:|---:|---:|---|---|
| Q · Quyền trên nguồn tri thức, registry, phê duyệt | Người không có quyền đọc, duyệt hoặc dùng nguồn đã rút | 147 | 33 | 32 | 15 | Mỗi lần đẩy: các phép cốt lõi. Lượt đầy đủ: tất cả | Chỉ grant và row policy của PostgreSQL chứng minh được |
| T · Tiền: hóa đơn, thu, chi, báo giá, dự báo | Sai số tiền, thu hai lần, chi vượt khóa | 207 | 27 | 33 | 24 | Mỗi lần đẩy: các phép cốt lõi. Lượt đầy đủ: tất cả | Khóa dòng và giao dịch đồng thời khác với SQLite |
| C · Cô lập tenant, khách hàng, danh tính, phiên | Dữ liệu của tenant này lộ sang tenant khác | 108 | 38 | 31 | 18 | Mỗi lần đẩy: các phép cốt lõi. Lượt đầy đủ: tất cả | Row policy chỉ có trên PostgreSQL |
| K · Khóa, hàng đợi, worker, phục hồi dữ liệu | Một việc chạy hai lần, mất kết quả, giữ chỗ không trả | 71 | 63 | 13 | 4 | Mỗi lần đẩy: pool, lease, tranh chấp. Lượt đầy đủ: tất cả | Cần giao dịch và khóa thật; nhóm này chạy lâu |
| D · Dữ liệu khách gửi, lỗi trả về, chữ đang gõ | Mất yêu cầu của khách, lộ dữ liệu trong lỗi, mất chữ đã nhập | 255 | 34 | 30 | 16 | Mỗi lần đẩy: RFQ, webhook, lỗi. Lượt đầy đủ: tất cả | RFQ đã có ở việc quick; phần lớn phép còn lại có nhánh SQLite |
| N · Nội dung, chiến dịch, nghiên cứu, màn hình khác | Kết quả sai hoặc không dùng được, sửa lại được | 443 | 107 | 74 | 7 | Lượt đầy đủ | Phần lớn có nhánh SQLite chạy trong bộ mặc định; sai sót sửa lại được |

«Không có nhánh SQLite» là phép thử không chạy cùng tên trên SQLite; với chúng, bộ mặc định xanh không nói gì.

«Chạy mỗi lần đẩy» đếm tệp được một việc của lần đẩy gọi tên; tệp có thể chỉ được gọi một phần hoặc chỉ ở nhánh SQLite.

| Điều kiện ghi trong phép thử | Bỏ qua |
|---|---:|
| Nghiệm thu PostgreSQL nói chung; cần `AMC_TEST_PG=1` | 986 |
| Cần registry, role và grant thật trên PostgreSQL | 151 |
| Cần database PostgreSQL dùng một lần | 64 |
| Cần giao dịch, khóa, phiên và row policy thật | 18 |
| Lý do khác, xem tệp | 12 |

Không nhóm nào vào bộ mặc định: bộ này chạy trên SQLite và không thể chứng minh chúng. Lượt đầy đủ chạy mọi tệp `test_*.py` trên cả hai cơ sở dữ liệu, chia thành một phần giữ bằng chứng và ba phần song song (`scripts/test_parts.py`).

## 2. Tệp ngoài mẫu tên của pytest

| Nhóm | Tệp | Hàm | Mỗi lần đẩy | Chỉ lượt đầy đủ | Theo yêu cầu |
|---|---:|---:|---:|---:|---:|
| Q · Quyền trên nguồn tri thức, registry, phê duyệt | 1 | 1 | 0 | 1 | 0 |
| T · Tiền: hóa đơn, thu, chi, báo giá, dự báo | 21 | 30 | 19 | 2 | 0 |
| C · Cô lập tenant, khách hàng, danh tính, phiên | 4 | 6 | 4 | 0 | 0 |
| K · Khóa, hàng đợi, worker, phục hồi dữ liệu | 1 | 1 | 0 | 1 | 0 |
| D · Dữ liệu khách gửi, lỗi trả về, chữ đang gõ | 22 | 45 | 16 | 6 | 0 |
| N · Nội dung, chiến dịch, nghiên cứu, màn hình khác | 51 | 100 | 10 | 36 | 5 |

Tệp chỉ chạy theo yêu cầu:

| Tệp | Lý do |
|---|---|
| `tests/browser_strategy_benchmark.py` | Gọi mô hình cục bộ nhiều lần; cần duyệt tài nguyên |
| `tests/browser_strategy_model_return.py` | Gọi mô hình cục bộ; cần tệp mô hình đã ghim |
| `tests/browser_strategy_qa_share.py` | Gọi mô hình cục bộ trước khi QA ký |
| `tests/browser_strategy_stability.py` | Gọi mô hình cục bộ nhiều lần; cần duyệt tài nguyên |
| `tests/mailbox_retention_lab.py` | Đo theo đồng hồ thật khoảng 12 phút, cần vào container của PostgreSQL thử; luật đã có phép thử ở tests/test_mailbox_retention.py |

Danh sách từng tệp và lệnh chạy: [AMC-TEST-DISCOVERY.md](AMC-TEST-DISCOVERY.md).

## Thời gian của một lần đẩy

Trước thay đổi, lượt đẩy 53233754443 ngày 02/01/2027 mất 14 phút 41 giây, job lâu nhất là `quick`. `isolation` và `browser-screens` chạy song song với `quick`. Sau thay đổi, lượt 521 (53272874137, commit 77e35eed) mất 15 phút 10 giây; `quick` vẫn lâu nhất, 15 phút 8 giây. `isolation` 10 phút 30 giây, `browser-screens` 7 phút 38 giây, `navigation-history` 6 phút 18 giây. Lượt đầy đủ 522 (53272897521) mất 27 phút 53 giây.

## Giữ cho bảng đúng

- `tests/test_test_risk.py` đỏ khi có tệp kiểm thử mới không được việc CI nào gọi và không có lý do, hoặc khi bảng lệch với `ci.yml`.
- Sửa xong `ci.yml` thì chạy `python scripts/test_risk.py --write` và `python scripts/test_discovery_inventory.py --write`.
- Số bỏ qua là số của ngày đo. Đo lại: chạy bộ mặc định với `--junitxml`, rồi `python scripts/test_risk.py import <tệp.xml>` và `--write`.
