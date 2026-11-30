# Bàn giao hành trình Marketing → Sales Operations

**AMC-SALES-RELIABILITY-01 · chờ Independent Review.** Điều phối viên Marketing cần biết hồ sơ nào phải tư vấn thêm, khi nào được phân công và ai đã nhận việc. Trên PostgreSQL tổng hợp, một yêu cầu báo giá đi từ landing có nguồn và consent tới quyết định tiếp nhận của đúng nhân viên Sales. Mục tiêu vòng này là kiểm độ tin cậy của writer, journal và quyền hiện hành. Core v26, 49 module, 37 vai trò logic và 24 workflow cha vẫn là phạm vi của sản phẩm. [Sứ mệnh và tiêu chuẩn nghiệm thu nghiệp vụ](../../PRODUCT_MISSION.md)

## Đọc theo câu hỏi cần kiểm

| Câu hỏi | Bằng chứng |
|---|---|
| Main sau merge #71 có đúng bản đã duyệt? | [Hai parent, tree, CI và kết quả Qwen](MAIN-71.md) · [Số đo gốc trích từ Actions](main-ci.json) |
| Ca 409 lịch sử đã tái hiện được chưa? | [JUnit cũ, số lần chạy tự nhiên trên từng môi trường và hai đối chứng tách biệt](diagnostic/README.md) |
| Có phải cùng một yêu cầu đã đi từ Marketing đến Sales? | [Run, plan, consent, source, actor và từng receipt](journey/README.md) · [Journal của inquiry](journey/journey.json) |
| Quyền cũ, thao tác đồng thời, mất phản hồi hoặc dữ kiện sai có tạo thêm sự kiện? | [Ma trận phản chứng](journey/negative-matrix.json) · [JUnit ca cuối](journey/junit.xml) · [Lỗi setup đã giữ lại](journey/setup-failed.xml) |
| Dispatcher có khôi phục sau khi chết trước commit? Khi nào được đo tải renderer? | [Thử restart, giới hạn retention/WAL và kế hoạch đo](OPERATIONS.md) · [Hai PID, hai kết nối DB và ledger](mailbox-restart.json) |
| Quyết định AI, Knowledge và pilot nào còn thiếu? | [RS-01, WF-03/06, O-09, D/A/C, #65 và hai phương án nhân sự](READINESS.md) |
| Bản Sales đã được chạy những phép thử nào? | [Kết quả regression của candidate](REGRESSION.md) · [Manifest SHA-256 từng file](MANIFEST.json) |

## Đọc đúng các trạng thái kinh doanh

Cùng một inquiry đi qua chuỗi dưới đây. ID cuối là `cc040f0f227f166ff5cb55d31b883c663e1bc84f3d5f2b9a0aea6feaffcdbfb1`. Đối chiếu cả scope, plan, run, visit, purpose, đơn vị và revision; tên campaign không đủ để nối receipt. [Mã kiểm các bất biến](../../../tests/test_sales_journey_reliability.py)

| Mốc quan sát | Kết luận có thể dùng |
|---|---|
| Rev 1, `received`, 1 hộp | Marketing nhận submission đồng ý cho mục đích yêu cầu báo giá. MOQ đã duyệt là 5 hộp. Hồ sơ thiếu điều kiện thương mại. |
| Rev 2–4, `consulting` | Điều phối viên chuyển tư vấn. Cập nhật lên 2 hộp vẫn dưới MOQ. Sau khi đổi người phụ trách, người cũ mất quyền trên ca đó. |
| Rev 5, `awaiting_assignment`, 5 hộp | Số lượng và nơi nhận đã được bổ sung trên cùng hồ sơ. Hệ thống ghi đủ dữ kiện theo quy tắc. |
| Rev 6, `assigned` | Điều phối viên đã phân công. Người nhận chưa chấp nhận tại revision này. |
| Rev 7, `accepted` | Sales đã tiếp nhận. Hai giao dịch cạnh tranh cho cùng revision chỉ bổ sung một hàng journal. Receipt cuối là `0ab77de4-9679-4f0b-bd8c-6a4d40051663`. |
| Quote issued / order / confirmed revenue | Kết thúc hành trình với 0 báo giá, 0 đơn và 0 đồng doanh thu xác nhận. Chưa đo thời gian người dùng tiết kiệm, conversion thực hoặc hiệu quả thương mại. |

Việc rút lại yêu cầu được kiểm ở một inquiry đối chứng riêng bằng quyền hủy của điều phối viên. Journal bảo toàn consent ban đầu và ghi lý do dừng xử lý inquiry. Việc thu hồi consent trên toàn bộ liên hệ hoặc hệ thống khác cần contract riêng. Ca lỗi setup cũng có inquiry/plan riêng. [Phạm vi từng đối chứng](journey/README.md)

## Chạy lại và tiếp quản

Dùng Python, dependency và database PostgreSQL tổng hợp riêng theo bước **Test SQLite and PostgreSQL isolation** trong CI. Bước đó cấp các role cho runtime và migration, tạo secret dùng một lần và áp dụng migration. Đặt `AMC_TEST_PG=1` cùng cấu hình từ bước này trước khi gọi pytest. Ghi bằng chứng ra thư mục mới. Với kiểm thử toàn bộ, ca Sales lịch sử được tính vào ngân sách tái hiện của môi trường. [Cấu hình chính xác của repository](../../../.github/workflows/ci.yml) · [Hướng dẫn máy phát triển](../../CODEX_LOCAL_HANDOFF.md)

```shell
python -m ruff check app tests migrations scripts
python -m pytest -q tests/test_sales_journey_reliability.py tests/test_guide_dispatcher_restart.py
python -m pytest -q --junitxml=full-regression.xml
```

Bản bàn giao chỉ thêm kiểm thử và hồ sơ. Rollback candidate bằng cách bỏ draft hoặc revert commit của candidate nếu đã tích hợp về sau. Dùng lịch sử Git để khôi phục tài liệu. Giữ journal, attempt, lease, ledger, receipt và lịch sử migration ở nguyên trạng. SHA base, head, trial, tree và digest manifest của bản giao được ghi trong mô tả draft PR sau khi đã đọc lại từ GitHub.

## Kiểm tra khả năng tiếp quản

Một agent kỹ thuật riêng, bắt đầu từ HANDOFF và chỉ đọc checkout, đã đối chiếu receipt, 29 mục trong ma trận, JUnit lịch sử, hai tiến trình dispatcher và dự toán pilot. Sau lần đọc này, hồ sơ ghi rõ khi nào Marketing chỉ định người tư vấn, trường clock nào có ở trace 03, ý nghĩa trường cũ `qualified_quotes` và sự khác nhau giữa preview trong fixture Sales với phép thử tải renderer. Lần đọc không bao gồm xác minh hosted CI hoặc chấm sản phẩm bởi practitioner. Drill quản trị độc lập #65 vẫn còn mở.

## Việc tiếp theo và người quyết định

1. **Marketing/Sales.** Independent Reviewer đối chiếu quan hệ giữa hai phần A/B và điểm dừng ở rev 7. Với R64-02, người vận hành giữ payload cùng inbox của chính revision bị từ chối trong giới hạn quyền. Maintainer chỉ xem xét sửa runtime khi có bằng chứng mới.
2. **Engineering Reliability.** Chủ sở hữu Workforce và hạ tầng lập lịch đo retention, WAL, restart và render sau khi Product Owner duyệt trần tài nguyên. R71-01 và R60-03 còn mở.
3. **AI & Knowledge.** Giữ kết quả âm và baseline. Chỉ tiếp tục cohort kín khi có evaluator/custodian, readback, rubric, ngân sách và quyền chạy được duyệt. #65 cần provenance độc lập theo đúng checkout.
4. **Practitioner.** Product Owner chọn phép thử khả thi nhỏ hoặc pilot đầy đủ rồi duyệt consent, đối tượng, giờ công và ngân sách. Chưa tổ chức pilot. R71-02 còn mở.

**Câu hỏi cho Independent Reviewer.** Có receipt nào ghi nhận Sales acceptance trước khi phân công, hay lần replay nào tạo thêm journal? Có thể quy nguyên nhân 409 lịch sử từ những trường thực sự còn lưu hay không? Có bằng chứng nào tại revision 7 đủ để ghi báo giá hoặc doanh thu? Khi phản biện, ghi request ID, revision, scope và artifact có thể đọc lại. Production và Commercial GA vẫn **NO-GO**.
