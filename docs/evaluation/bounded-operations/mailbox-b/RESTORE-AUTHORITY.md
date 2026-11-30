# Restore Authority · Contract đề xuất, chưa chạy

**BLOCKED.** Restore cần biết những quyền đã bị thu hồi sau recovery point. Quyết định chứa trong bản backup chỉ đủ để giải thích trạng thái tại snapshot. Mailbox B bổ sung bằng chứng về consume khi writer hiện hành còn hoạt động. [Quy trình cô lập và gap](../RESTORE.md)

**Nguồn, thẩm quyền và phạm vi.** Chủ Knowledge chỉ định writer/nguồn còn sống độc lập với backup và miền lỗi của target. DBA chứng minh nguồn có đủ lịch sử cho từng tenant/client/brand/campaign, kể cả scope im lặng. Phương án ưu tiên là export đã xác thực từ journal của writer chính nếu chứng minh được coverage, thứ tự và quyền lưu. Có thể dùng bản sao nhật ký tách quyền quản trị nếu đáp ứng cùng contract. Hiện chưa có nguồn/hợp đồng độc lập đã kiểm định. Không dùng ledger, wall clock hoặc backup tự chứng thực quyền Knowledge.

| Thành phần | Trường và kiểm tra |
|---|---|
| Snapshot | Backup ID/digest, schema, system/stream ID, scope inventory, epoch và checkpoint quyết định cuối đã chứa trong snapshot. Gắn snapshot nhất quán với frontier của writer. |
| Sự kiện | Issuer đã duyệt, event ID, scope đầy đủ, loại source/mandate, object ID, revision trước/sau, thứ tự tăng đơn điệu theo stream/epoch, thao tác và receipt/digest xác thực. Định danh chống replay; hai payload cùng ID khác digest là xung đột. |
| Cutover | Writer xác nhận danh sách scope/stream, checkpoint đầu/cuối, số event, digest chuỗi và high-water mark cho từng scope. Scope không có event phải có xác nhận riêng. Giữ fence trong khi đối chiếu và tái đọc high-water ngay trước mở quyền. Nếu có thay đổi, kéo phần delta dưới cùng fence rồi so lại. |
| Áp dụng | DBA cô lập target trước restore khỏi reader, writer, scheduler, worker và dispatcher. Chỉ operator recovery đọc projection. Xác thực nguồn, kiểm chuỗi từ snapshot đến cutover. Replay idempotent theo thứ tự, kiểm quyết định hiệu lực hiện tại bằng gate source/mandate trên scope đúng. Không tự cấp lại grant từ bản sao cũ. |
| Chi phí | Đối chiếu hold, usage, reconciliation bằng run/attempt và receipt riêng. Giữ hold khi usage chưa xác minh, từ chối usage trùng/mâu thuẫn. Kết quả ledger không chứng minh freshness về quyền. |
| Mở quyền | Chủ Knowledge ký xác nhận coverage/revision, DBA ký isolation/freshness và đối chiếu ledger. Ghi cutover, digest, danh tính quyết định, thời điểm và phạm vi. Người có thẩm quyền phê duyệt mở lại riêng. |

**Tiêu chí kiểm thử trước khi thiết kế runtime.** Dùng fixture tổng hợp và archive có digest, khóa luồng dispatch trong mọi thử nghiệm. Với chuỗi liên tục, thu hồi source và mandate sau snapshot phải chặn trước lần dispatch/consume đầu tiên; scope khác còn quyền giữ nguyên. Replay event y hệt hai lần cho cùng trạng thái và một receipt. Thử thiếu đầu/giữa/cuối chuỗi, sai tenant/epoch/revision, issuer lạ, receipt đổi, target thiếu scope, nguồn cũ và quyết định phát sinh đúng lúc cutover. Mỗi trường hợp thiếu căn cứ phải giữ toàn bộ target liên quan cách ly và lưu lý do. Kiểm hold chưa xác minh, usage xác minh đúng một lần và khả năng dừng giữa replay rồi tiếp tục từ checkpoint đã xác nhận. Chỉ chấp nhận khi closure có đủ archive digest, manifest scope/frontier, kết quả từng gate, dấu vết replay và phê duyệt.

**Quyết định cần thiết.** Chủ Knowledge chọn nguồn và bảo đảm tính đầy đủ; DBA chọn fence, cơ chế kiểm checkpoint, lưu trữ và quy trình cô lập; PO duyệt phạm vi, quyền và ngân sách của drill sau. Khi một điều kiện còn thiếu, giữ restore BLOCKED. Chưa có workload hoặc thay đổi runtime trong đề xuất này.
