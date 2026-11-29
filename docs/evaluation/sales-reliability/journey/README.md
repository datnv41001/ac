# RFQ từ Marketing đến Sales Operations

**Một inquiry tổng hợp đã đi từ yêu cầu mua 1 hộp, dưới MOQ 5 hộp, tới quyết định tiếp nhận của đúng nhân viên Sales ở revision 7.** Revision 5 đủ dữ kiện, revision 6 mới có phân công, revision 7 mới có Sales acceptance. Funnel sau quyết định ghi 1 visit, 1 submission, 1 inquiry đủ dữ kiện, 1 Sales acceptance, 0 báo giá, 0 đơn và 0 đồng doanh thu xác nhận. Phạm vi là thực thi sandbox nội bộ. Trường tương thích lịch sử `qualified_quotes` đếm RFQ đủ điều kiện. Số báo giá phát hành lấy từ `quotes_issued`. [Journal, consent và measurement](journey.json) · [JUnit PostgreSQL](junit.xml)

### Mã định danh của hành trình

| Đối tượng | ID |
| --- | --- |
| Tenant / client | `e0555335-c7eb-48e2-8eaa-db29ae7a0952` / `8ca8f7be-41fb-45b6-afa7-ef15d1f0e5f7` |
| Brand / campaign | `ce92d2ee-3905-4273-a4e9-12c6c432fb89` / `f7198e0e-bdb7-412c-b0a1-439f24af26d6` |
| Plan / receipt phê duyệt | `16de8258-5774-42c0-b763-0d3b0e771c1e` / `dcdd8082-fae2-4db3-86e1-48884c4eec94` |
| Workforce run / distribution | `8767ea3b-6b3d-43af-933b-c4da27c8de5e` / `56aa5198-0240-46a6-b362-b57e3ac7397a` |
| Landing package / intake contract digest | `58f43925-4f57-461c-baef-43f355f32ced` / `c2a11204cc85f3566f0900e8acc867678f3f23ffa1e3e4e17df288dd2061a0fd` |
| Visit / receipt | `4dbe7d6a950f5e433186176bfcf57d31f7e5e4d08b3e3cc456cf978d22958623` / `a1141934-7e01-45bf-a36b-e111f1447cdb` |
| Inquiry xuyên suốt | `cc040f0f227f166ff5cb55d31b883c663e1bc84f3d5f2b9a0aea6feaffcdbfb1` |

Bộ test đi từ fixture connected Marketing, dùng controlled replies, landing và preview đã duyệt trong PostgreSQL cục bộ. Form lưu sự đồng ý cho mục đích `quote_request`. Test đối chiếu product ID, đơn vị `box`, MOQ từ plan đã duyệt, digest của intake và toàn bộ `landing_source` tại từng revision. Câu trả lời ban đầu của người mua vẫn ghi 1 hộp sau khi nhân viên bổ sung số lượng. [Kịch bản và assertions](../../../../tests/test_sales_journey_reliability.py)

### Phần A và B của cùng inquiry

| Rev | Sự kiện | Trạng thái | Hộp | Journal sequence | Receipt |
| --- | --- | --- | ---: | ---: | --- |
| 1 | Tiếp nhận từ landing | `received` | 1 | 12 | `4e845605-cae4-4ebf-8d19-599a0a7e4f86` |
| 2 | Marketing chuyển tư vấn | `consulting` | 1 | 13 | `3d0922e0-7ff0-437c-a123-e76a59b04b00` |
| 3 | Sales ghi nhận 2 hộp | `consulting` | 2 | 14 | `0df3d9bd-2c19-49f6-bdee-03fe0964483f` |
| 4 | Marketing đổi người tư vấn | `consulting` | 2 | 15 | `d4bb405f-a504-486b-852d-48ea66e116f3` |
| 5 | Sales bổ sung 5 hộp và địa điểm | `awaiting_assignment` | 5 | 16 | `b81143d1-6413-40fd-a24d-7557fcb3a5de` |
| 6 | Marketing phân công Sales | `assigned` | 5 | 17 | `7e6f9ca7-0c52-461f-acf3-8706a17080f8` |
| 7 | Người được giao tiếp nhận | `accepted` | 5 | 18 | `0ab77de4-9679-4f0b-bd8c-6a4d40051663` |

Ở phần A, form ghi số lượng, nơi nhận, ngày cần hàng và consent. Ở revision 2, điều phối viên Marketing chỉ định người tư vấn cho hồ sơ thiếu MOQ. Quyền nhận việc tư vấn chưa cho phép tiếp nhận thương mại hoặc phát hành báo giá. Không có quyết định ngoại lệ. Ở phần B, người tư vấn được phân công nhập bổ sung theo writer hiện hữu. Kết quả `awaiting_assignment` và `missing=[]` đưa hồ sơ về bàn phân công. Đến revision 7, không có lệnh báo giá, đơn hàng hay xác nhận tiền. Bước tiếp theo cần sự kiện tương ứng và thẩm quyền thực tế. Kết quả thử không cấp quyền chạy KPI RFQ chính thức, xác nhận doanh thu, gửi thư hoặc liên hệ khách hàng.

### Các kiểm soát đã chạy

| Điều kiện | Kết quả |
| --- | --- |
| Sai state / sai thời gian | Từ `consulting`, accept, quote và order đều nhận 409. Với state có thể phân công, thời điểm sớm hơn sự kiện cuối cũng nhận 409. Lệnh ở tương lai nhận 409. Hai nguyên nhân đầu có chung thông báo. |
| Revision, duplicate, replay | Revision 4 khi hồ sơ thực là 5 nhận 409. Gửi lại nguyên lệnh trả receipt cũ. Đổi payload trên cùng request ID nhận 409. Tạo mới inquiry trùng ID bằng key mới cũng nhận 409. |
| Mất phản hồi sau commit | Client TCP gửi lệnh consultation. Một phiên độc lập đọc được revision 3 trước khi client đóng socket mà chưa đọc byte phản hồi nào. Retry qua HTTP trả receipt `0df3d9bd-2c19-49f6-bdee-03fe0964483f`. Số hàng journal tăng thêm khi retry là 0. |
| Hai yêu cầu tiếp nhận đồng thời | Hai PostgreSQL virtual transaction `6/101211` và `11/73965` thực sự cùng chờ lock của cùng scope. Sau khi thả lock, một lệnh nhận 200, lệnh kia nhận 409. Journal có đúng một receipt mới. |
| Phân quyền | Nhân viên chưa được phân công và người nhận cũ replay sau reassignment đều nhận 404. Bốn kiểm soát tenant, client, brand và campaign trả 404. Ba campaign đối chứng trong cùng agency được gán grant hợp lệ để tách sai scope khỏi thiếu grant. |
| Điều khoản và số lượng | Plan đối chứng có MOQ 7 chưa phê duyệt nhận 409. Không thể thêm `override_moq` vào lệnh tư vấn. Đơn vị khác plan và lượng lẻ theo hộp nhận 409. Lượng âm và 0 nhận 422. |
| Thu hồi đồng ý theo inquiry | Dùng inquiry đối chứng riêng `withdrawal-00786e9683be4de1ac31360094334ae9`. Người điều phối ghi lý do người mua rút yêu cầu, receipt `f298a87d-2dbe-44b9-87c3-d6316d2eb9ad`; phân công và tư vấn tiếp đều bị chặn. Form giữ lại mục đích consent ban đầu. Bằng chứng này chỉ áp dụng cho việc dừng xử lý inquiry đó. |

Tệp đối soát có 29 dòng, gồm 24 kiểm tra HTTP bị từ chối trực tiếp với journal delta bằng 0, cùng các ca replay, cạnh tranh và receipt thu hồi. Các lần chặn đã được kiểm trực tiếp. Trong phép thử cạnh tranh, một session quan sát giữ cùng advisory lock cho đến khi `pg_locks` có hai waiter; HTTP đều đi qua route và principal bình thường. Việc điều khiển lịch trình ở đây tách biệt với các lần probe tự nhiên của R64-02. [Danh sách chi tiết từng ca và receipt](negative-matrix.json)

### Chạy lại và giới hạn

Dùng checkout bàn giao, PostgreSQL riêng cho kiểm thử theo [HANDOFF](../../../../HANDOFF.md), có renderer cục bộ sẵn sàng như job API thường lệ. Đặt `AMC_SALES_JOURNEY` tới thư mục trống nếu cần xuất JSON; writer dùng chế độ tạo file mới để bảo toàn lần đo trước.

```shell
python -m pytest -q tests/test_sales_journey_reliability.py --junitxml=sales-journey.xml
```

Base sau merge #71 là `88af810a71363b3a1e06e1ded04dfbc3598c2da7`, tree `1f785a489e3f5e9327a915cb9ccb6505e61a9db5`. SHA-256 của test cuối với newline LF là `e548a38c86c8cb811de58c19b6a09420bd9909020ac19b4a58cf3980524a532e`. JUnit đính kèm bỏ hostname. Lần thiết lập đầu dùng lại một client đã có profile khi tạo plan đối chứng nên API trả 409. Lần sau dùng client riêng. Hai lần phát triển trước bản cuối cũng đạt, gồm lần đầu với replay thường và lần thử đóng TCP ngay sau gửi. Lần cuối kiểm soát rõ thời điểm rơi phản hồi sau commit. File JUnit lỗi rút gọn traceback có thông tin đăng nhập tổng hợp thành assertion, mã HTTP và lý do. [Thiết lập lỗi](setup-failed.xml) · [Lần đạt đầu](first-pass.xml) · [Lần thử đóng TCP](disconnect-pass.xml) · [Bản cuối](junit.xml)

Phép thử xác minh phiên bản hiện tại của journal, phạm vi truy cập, chuyển trạng thái và consent theo inquiry trong môi trường tổng hợp. Chưa có đo người dùng thật, tỷ lệ chốt, chi phí Sales hay hiệu quả Marketing. Nguyên nhân lần lỗi Windows lịch sử vẫn cần đọc trong [hồ sơ chẩn đoán riêng](../diagnostic/). Production và Commercial GA giữ NO-GO.
