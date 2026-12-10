# AMC-SPEC-HARNESS-01 · Đối chiếu ngoại tuyến

Ngày 06/12/2026. Công cụ chuẩn bị công việc dùng danh mục của nhánh nghiên cứu dựa trên `109b13524e72a8d45df67bd5a49c7b4a753d4181`. Hai brief là dữ liệu tổng hợp. Phạm vi thử gồm chuẩn bị phiếu, một số hành trình DEV đã có và đọc lại bằng chứng đã khóa.

| Kiểm thực tế | Kết quả |
|---|---|
| Kiểm kê charter | Đối chiếu ID, trigger, bước làm và điều kiện duyệt của 24 workflow. Tập hợp phân công bao phủ 49 module và 37 vai trò. Mỗi workflow có thể tạo phiếu dự thảo. |
| Hai nhu cầu | Phiếu sản phẩm có bốn lần giao từ Catalog đến Sales. Phiếu agency có bảy bước từ brief đến báo cáo vận hành. Cả hai chỉ xuất draft, ghi rõ thiếu xác nhận nhu cầu, thời điểm dùng, người có quyền nhận và ngân sách. |
| Unit của công cụ | 9/9 đạt, gồm ma trận đủ 24 workflow; phát hiện mã lạ, thiếu giao phẩm, trùng bước, lệch charter/catalog; workflow quay lại với bản sửa hợp lệ; vai trò đề xuất ngoài ma trận được đưa cho Director. Kể cả khi điền mọi mã tham chiếu, authorization vẫn là NONE. |
| CLI | Tra module AGY-07 và vai trò Research được; WF-25 trả exit 2, không sinh phiếu. |
| Hành trình tổng hợp | 9/9 test Editor, 6/6 test trang đối chiếu đạt. Luồng bàn giao chạy 27 trường hợp và chặn 10 đối chứng. Các con số có phạm vi riêng, không cộng thành số công việc được khách hàng nhận. |
| Đọc lại bằng chứng KN-48 | Cùng bốn input nguyên byte. Baseline `efdedf47` đạt 0/4, candidate `109b1352` đạt 4/4 theo hai tiêu chí máy kiểm được: dùng BV/LA khi đủ căn cứ và giao đúng hai số cho Catalog một lần khi còn lệch. Đây là đối chiếu hồi cứu trên ca đã biết; rubric chuyên môn và quyền quyết định vẫn thuộc reviewer. |

CPython 3.12.14 standard library, worker DEV bỏ thông tin xác thực, guard cục bộ chặn socket và tạo tiến trình con. Kiểm soát này có phạm vi kiểm thử chức năng. Lệnh baseline `python -I -S -B -m pytest -q` dừng vì interpreter thiếu pytest. Full suite ứng dụng chưa chạy. Thời gian lao động thật, chi phí giao dịch vụ, doanh thu, tỷ lệ khách chấp thuận và khả năng sẵn sàng trả tiền chưa đo. Business-accepted MWU vẫn bằng 0.

### Tái kiểm

Dùng lệnh trong [hướng dẫn mở việc](../../AMC-WORK-ORDER.md), rồi chạy các lệnh dưới đây trong môi trường DEV được phép. Thay hai đối số cuối bằng hai ZIP reviewer gốc trước/sau theo thứ tự. Mã kiểm đọc archive và receipt, xác minh commit, SHA-256, case ID và input trùng nguyên byte. Hai archive có SHA-256 `6d34b9f8ebae24ed6fe0cc294f9f101e40ebe9d601fe1cb1f3626427c571a3c2` và `fbbf4f35823b15eb04892fa4318fdec2cf1f78d2bdfbf248b4e15ad2201554f4`.

```text
python -I -S -B -X utf8 tests/test_work_order_context.py -v
python -I -S -B -X utf8 docs/evaluation/work-order-context/check_reference_example.py BEFORE.zip AFTER.zip
```

**Quyết định kế tiếp.** Reviewer có thể kiểm riêng chất lượng phiếu từ góc nhìn Account, Catalog và Sales. PO/chủ nghiệp vụ chọn một nhu cầu có lịch sử dụng thật, quyền nguồn, người nhận và trần công. Khi các điều kiện đó đủ, dùng [protocol thực hành hiện hữu](../C3-PRACTITIONER-KIT.md) hoặc kit nghiệp vụ phù hợp để quan sát giá trị; chọn đúng protocol cho loại việc.
