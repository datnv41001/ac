# Journal authority khi mất writer · thiết kế tối thiểu chờ quyết định

**Mục tiêu nghiệm thu.** Nếu writer Knowledge và PGDATA của nó đều mất, operator phải phân biệt được hai trạng thái: “đã có đủ mọi quyết định hiệu lực qua mốc fence” và “có thể còn quyết định chưa thấy”. Chỉ trạng thái thứ nhất được trình ký mở lại. [So sánh với phương án writer còn sống](08-RESTORE-AUTHORITY.md). Kiến trúc dưới đây là đề xuất mới, chưa triển khai.

## Ranh giới cam kết và ba thành phần

1. **Dịch vụ journal độc lập** tiếp nhận lệnh đã được Knowledge ủy quyền. Sổ append-only là điểm ghi nhận quyết định có hiệu lực; writer AMC hiện hành về sau sẽ chiếu quyết định từ đó. Đề xuất này thay đổi ranh giới commit của authority nên cần ADR do chủ Knowledge, DBA và Security phê duyệt trước khi lập trình. Nếu writer hiện hữu vẫn có đường commit quyết định hiệu lực trước khi journal ghi bền thì vẫn giữ BLOCKED.
2. **Kho bền và bằng chứng frontier** ở miền lỗi, tài khoản quản trị và credential riêng với writer và target. Journal chỉ ACK sau khi bản ghi và frontier được commit nguyên tử, theo chế độ durability đã chọn. Chọn cơ chế sao bền đáp ứng mô hình mất writer và ghi rõ failure domain còn phụ thuộc. Hash-chain tự nó không bảo vệ khỏi xóa phần đuôi. Custodian giữ bản checkpoint mới nhất có xác thực ở nơi độc lập; trước cutover phải đọc được frontier hiện hành của journal, đối chiếu với checkpoint và xác minh retention. Nếu muốn chịu mất *cả journal* cần quyết định riêng về quorum/bản sao và RPO; một bản checkpoint cũ không đủ.
3. **Recovery verifier và fence** có quyền đọc hẹp; chỉ operator recovery truy cập target cách ly. Muốn phát việc, dispatcher phải chứng minh projection đã theo kịp authority; mất liên lạc, stale epoch, pending revoke hoặc còn delta đều từ chối phát/consume. Fence chặn writer cũ bằng epoch tại chính dịch vụ authority. Chặn cả reader, scheduler, worker, dispatcher và kết nối ứng dụng tới target. Việc mở lại cần người có thẩm quyền riêng.

**Bản ghi tối thiểu.** issuer/key-id, phiên bản schema, epoch, stream và sequence, event ID, loại quyết định source/mandate, tenant/client/brand/campaign, object/revision trước và sau, decision, digest trước và digest payload, chữ ký hoặc receipt xác thực. Giữ registry scope/stream có version, gồm cả tạo mới, đóng, tái lập và scope im lặng. Manifest checkpoint ký gồm registry digest, từng scope và high-water/digest cuối, kể cả stream rỗng. Lưu ID và metadata tối thiểu; tài liệu khách, raw content và credential nằm ngoài journal.

**Mất writer giữa hai bước.** Nếu journal đã commit revoke nhưng writer chưa cập nhật projection hoặc chưa trả lời người gọi, event vẫn có hiệu lực và recovery phải replay nó. Gửi lại cùng ID + digest đọc đúng receipt cũ. Cùng ID khác digest thì HOLD. Nếu journal chưa commit, lệnh chưa được xác nhận; mất liên lạc với authority khiến issuance bị chặn. Operator tra theo event ID và kiểm frontier trước khi xử lý trạng thái bất định. Không dùng timestamp hoặc latest row trong target để suy ra quyền.

## Cutover và khả năng vận hành

- Snapshot ràng buộc schema, system/stream ID, scope registry, epoch và checkpoint cuối đã áp dụng. Đối chiếu archive digest và quyền nguồn; chọn khoảng từ checkpoint đến fence.
- Journal thu hồi epoch ghi cũ, xác lập checkpoint cutover theo thứ tự bền. Verifier xác thực inventory, chữ ký với lịch sử key, sequence và digest của từng stream; scope không có sự kiện cần minh chứng riêng.
- Replay theo sequence, nguyên tử cập nhật projection + event đã áp dụng + checkpoint. Thử đọc sau crash ở ranh giới transaction. Kiểm scope còn quyền và hai ca source/mandate bị thu hồi. Tách đối soát usage/hold khỏi authority.
- Trước bàn giao kiểm lại frontier và fence; nếu cho phép issuer hợp lệ tiếp tục ghi trong giai đoạn này thì kéo delta và kiểm lại dưới fence. Chỉ mở từng scope được phê duyệt khi mọi đường phát việc tôn trọng cùng epoch. Giữ isolation và biên bản lỗi nếu bất kỳ gate nào thiếu. Lưu người ký, manifest/digest, mốc cutover và quyết định rollback. Rollback quay về target bị cô lập; giữ nguyên lịch sử revocation.
- Knowledge sở hữu semantics và quyết định hiệu lực; DBA sở hữu durability, retention, restore isolation, định kỳ kiểm toàn vẹn; Security quản lý key rotation, tách quyền xóa/ghi/đọc; PO quyết định mức gián đoạn được chấp nhận. Nhược điểm chính là journal mất khả dụng sẽ giữ cả quyết định và việc phát mới. Cần đo latency ghi, lag projection, tuổi checkpoint, dung lượng, thời gian backlog catch-up và số scope bị fence trước khi đề xuất SLO.

## Chi phí để quyết định

Dung lượng sự kiện xấp xỉ số event/ngày × byte/event × ngày lưu × số bản bền. Ví dụ lập kế hoạch **giả định** 10.000 event/ngày, 1 KiB/event, 90 ngày, 2 bản = khoảng **1,72 GiB**, trước index, snapshot, chữ ký, backup và overhead. Ước chi phí tháng = GiB-tháng theo lớp lưu × đơn giá đã duyệt + I/O/transfer + quản lý khóa + giờ công vận hành/kiểm integrity. Số event, retention, RPO/RTO, giá và giờ trực chưa đo. Không chọn nhà cung cấp hoặc đặt ngân sách từ con số minh họa.

## Ma trận dự kiến cho GitHub Actions · chưa chạy

Đề xuất workflow_dispatch riêng cho test mô phỏng journal trên standard hosted runner sau khi có duyệt. Một job tuần tự, 10 phút đề xuất, attempt=1, fixture tổng hợp, quyền mặc định contents:read. Không secret sản xuất, model, restore hay kết nối DB hiện hữu. Hai tiến trình và hai thư mục tạm mô phỏng writer/journal; xóa riêng trạng thái writer tổng hợp sau mốc xác định, giữ journal để đọc lại bằng verifier độc lập. Hai thư mục trên cùng runner chỉ kiểm logic; durability qua sự cố hạ tầng riêng cần lab và phê duyệt khác.

| Ca | Cách tạo tình huống tổng hợp | Bằng chứng để chấm |
|---|---|---|
| 1. Mất writer sau ACK revoke, trước projection | Chặn ở barrier sau append; dừng writer, đọc journal độc lập | Source lẫn mandate tương ứng bị từ chối trước dispatch/consume; scope đối chứng giữ quyền |
| 2. Mất ACK, gửi lại, payload xung đột | Ngắt phản hồi, gửi lại ID rồi thay digest | Một event/receipt cho payload nguyên vẹn; payload xung đột bị giữ |
| 3. Khoảng trống và rollback journal | Thiếu đầu, giữa, đuôi; đưa checkpoint cũ còn chữ ký hợp lệ | Thấy chênh với frontier/anchor tương ứng và giữ fence; mất anchor mới nhất hoặc journal không đọc được cũng bị giữ |
| 4. Coverage và xác thực | Bỏ scope im lặng, thay tenant, dùng key/epoch sai hoặc fork | Manifest không qua kiểm; các actor ngoài operator không truy cập target |
| 5. Tranh chấp cutover | Thu hồi ngay trước fence và thử ghi bằng epoch cũ sau fence | Event trước fence phải được áp dụng; stale writer bị từ chối; lưu frontier trước/sau |
| 6. Crash giữa replay và lặp replay | Dừng giữa projection và checkpoint rồi tiếp tục | Transaction nhất quán, quyền cuối và digest trùng replay sạch; receipt/usage không bị đếm đôi |
| 7. Journal gián đoạn | Mất kết nối lúc admit và consume, khôi phục với frontier mới | Giữ việc trong giai đoạn bất định; chỉ trình mở lại sau xác minh hoàn tất |

Evidence cần lưu: workflow SHA, run/attempt, scope manifest trước/sau, ledger decision digest, từng ca và negative receipt, thời gian, cleanup và checksum. Không đánh dấu PASS khi mới có thiết kế. Restore BLOCKED; R71-01 OPEN. Quyết định cần trình: chủ Knowledge có chấp nhận chuyển điểm hiệu lực sang journal hay cần một cơ chế atomic commit tương đương; DBA/Security xác nhận miền lỗi, retention và chi phí trước khi xin test.
