# ADR đề xuất · điểm đóng sổ khi mất Knowledge writer

**Quyết định cần duyệt.** Enforce một barrier bền tại journal authority độc lập trước khi phục hồi dispatcher. Chủ Knowledge phải chấp thuận chuyển điểm hiệu lực của mọi quyết định source/mandate sang journal. DBA và Security xác nhận durability, tách quyền quản trị và mọi đường cấp/nhận việc thực thi fence. Trạng thái hiện tại là **Restore BLOCKED**, R71-01 OPEN. [Điều kiện restore](../bounded-operations/RESTORE.md) · [Hồ sơ authority](../bounded-operations/mailbox-b/RESTORE-AUTHORITY.md)

Nếu writer còn sống, còn đủ lịch sử và có thể chứng minh toàn bộ scope tới fence, dùng giao thức đối soát writer hiện có. Khi mất writer, chỉ lịch sử journal được ACK bền qua miền lỗi độc lập mới có thể cấp bằng chứng đó. Một outbox bất đồng bộ còn nằm cùng writer, database target vừa phục hồi hay checkpoint cũ có chữ ký đều có thể thiếu revoke ở đuôi.

## Giao thức tối thiểu để đóng khoảng đua tại cutover

| Bước đề xuất | Invariant và receipt cần thấy |
|---|---|
| `append(epoch, event_id, scope, digest)` | Xác thực issuer và scope. Cùng transaction, ghi quyết định, sequence, previous digest và frontier rồi mới ACK. Mất ACK và gửi lại cùng ID/digest trả receipt cũ. Khác digest thì giữ để điều tra. Chỉ journal được cấp epoch hiện hành mới xác nhận ý định. Projection tụt sau frontier phải chặn cấp và nhận việc liên quan. |
| `seal(epoch, cutover_id)` | Trong cùng thứ tự commit với append **và** thay đổi scope registry, chặn epoch cũ, cố định inventory version/digest và vector sequence/digest theo scope, gồm scope im lặng, mới tạo, đã đóng. Thu hồi trước seal phải xuất hiện; writer cũ không thể ghi sau seal. Duy trì trạng thái fenced khi journal hoặc coordinator khởi động lại. Lặp cùng cutover ID trả receipt bền cũ. |
| Replay vào target cô lập | Xác thực registry, chữ ký, lịch sử key và tính liên tục từ checkpoint đã gắn snapshot tới seal. Mỗi event cập nhật projection + dedup + checkpoint trong một transaction. Đối chiếu source và mandate ở đúng tenant/brand/campaign/object/revision, gồm cả đối chứng còn quyền. Worker/dispatcher/client thông thường chưa được truy cập target. |
| `activate_if_current(cutover_id, epoch, inventory, vector, target_id)` | Sau phê duyệt, journal so khớp nguyên tử seal còn hiệu lực, bằng chứng target đã replay đúng vector và identity target sẽ nhận epoch mới. Giữ ingress fenced tới khi kích hoạt có receipt bền. Nếu có revocation mới trong thời gian fence, giữ yêu cầu chưa ACK hoặc hủy seal rồi lập frontier mới trước kích hoạt; policy phải rõ với caller. Khi journal mất liên lạc hoặc frontier không khớp thì tiếp tục cách ly. |

Một checkpoint độc lập dùng đối chiếu rollback/truncation. Nonce phản hồi từ journal giúp phát hiện cache cũ; nó chỉ chứng minh độ mới của **phản hồi**. Để ngăn chính journal quay lui sau một ACK, authority phải lưu bằng chứng frontier của mọi ACK ở miền lỗi tin cậy, hoặc có cam kết durability chống rollback tương đương đã kiểm định. Periodic anchor có thể bỏ sót cả đuôi giữa hai lần neo; khi phạm vi mất dữ liệu chưa được chứng minh, target tiếp tục đóng. Dữ liệu journal chỉ gồm metadata quyền tối thiểu; log vận hành ghi digest và receipt có scope.

## Bằng chứng cần đạt sau khi có quyền

| Ca tại ranh giới giao dịch | Điều kiện chấm |
|---|---|
| Revoke cạnh tranh seal, cùng lúc tạo hoặc đóng scope | Mỗi commit nằm hẳn trước/sau barrier, registry tái tạo đúng kể cả scope im lặng. Không có revoke được ACK rồi nằm ngoài vector. |
| Writer mất ngay trước/sau ACK; mất projection | Trả một receipt cho cùng payload. Cả revoke source và revoke mandate đã ACK đều có mặt, đúng scope; đối chứng scope khác nguyên quyền. |
| Cache cũ hợp lệ, journal bị cắt đuôi hoặc thiếu witness | Từ chối activation; lưu receipt âm. Fork và event cùng ID khác digest không được replay thành công. |
| Crash sau replay, trước checkpoint; crash sau kích hoạt, trước trả receipt | Không có transaction một nửa. Replay lại cho cùng digest, lag và dedup; chỉ một target sở hữu epoch, không ghi usage hai lần. |
| Epoch cũ cố dispatch/consume; target mới sai ID hoặc sai vector | Đóng quyền tương ứng, lưu quyết định âm có scope. Rollback đưa target về cách ly, vẫn giữ quyết định thu hồi. |

**Phép kiểm dự kiến.** Sau phê duyệt riêng, mô phỏng bằng fixture synthetic với journal/writer/target tách process trên standard GitHub Actions, attempt 1, `contents: read`, tối đa 10 phút. Lưu SHA, epoch/registry/vector trước–sau, causal order, receipt âm và cleanup. Một runner chỉ xác minh giao thức logic. Chứng minh khả năng chịu mất writer hoặc rollback hạ tầng cần test miền lỗi độc lập và chính sách retention riêng. Chưa thực thi các ca trong ADR.

**Đánh đổi.** Một lần ACK thêm round trip tới kho độc lập và có thể giữ dispatch khi journal chậm. Dự toán storage theo event/ngày × byte/event × ngày lưu × số bản; 10.000 × 1 KiB × 90 × 2 ≈ 1,72 GiB trước index/witness/backup. Cần đo latency ACK, lag projection, thời gian bắt kịp và dung lượng witness trước khi định SLO hoặc chi phí VND. Quyết định tiếp theo thuộc Knowledge (semantics lúc fence), DBA/Security (durability và mọi đường kiểm quyền), PO (rủi ro, ngân sách và phép kiểm).
