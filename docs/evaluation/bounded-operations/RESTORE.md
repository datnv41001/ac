# Quyền sau phục hồi và dữ liệu còn tồn tại

[Trang ngắn cho người vận hành](RESTORE-OPERATOR.md) · [Số đo thời hạn giữ, 02/01/2027](RETENTION.md)

**Sau Mailbox B · vẫn BLOCKED.** Chưa xác minh nguồn authority độc lập với snapshot và đủ lịch sử đến cutover. [Contract đề xuất, kiểm thử fail-closed và phân quyền quyết định](mailbox-b/RESTORE-AUTHORITY.md).

**Disposition ngày 30/11/2026 · BLOCKED ở preflight.** Chưa tạo archive, database phục hồi, reader, writer hay dispatcher. R71-01 OPEN. Điểm cần chứng minh là một source hoặc mandate bị thu hồi **sau** recovery point vẫn chặn thực thi **trước** khi môi trường phục hồi được nối trở lại. [Preflight](preflight.json)

| Lớp dữ liệu | Điều có thể xác minh và người chịu trách nhiệm |
|---|---|
| Logical visibility | Observer mở transaction mới sau commit, kiểm trạng thái cùng attempt, result NULL, envelope rỗng, quyền SELECT của runtime và worker. Transaction với snapshot cũ có thể có góc nhìn trước đó. Workforce chịu trách nhiệm phép đo. |
| Dead tuple | UPDATE/DELETE để lại phiên bản row cũ do MVCC. Vacuum chuẩn cho phép dùng lại dung lượng. NULL trên API và vacuum đều chưa chứng minh byte bị xóa an toàn trên mọi thiết bị. DBA chịu trách nhiệm chính sách lưu vật lý. [PostgreSQL 16 §25.1.2](https://www.postgresql.org/docs/16/routine-vacuuming.html#VACUUM-FOR-SPACE-RECOVERY) |
| WAL/PITR và base backup | Phục hồi vật lý kết hợp base backup với chuỗi WAL liên tục đến một thời điểm xác định. Recovery point trước thu hồi có thể tái tạo quyền cũ. Logical dump chứa dữ liệu tại snapshot của nó; dump không phải base backup để replay WAL. DBA quản lý quyền đọc archive, retention và bằng chứng chọn recovery point. [PostgreSQL 16 §26.3](https://www.postgresql.org/docs/16/continuous-archiving.html) |
| Snapshot và replica | Snapshot có mốc và vòng đời lưu riêng; replica có vị trí replay riêng. Xác minh mốc, độ trễ và quyền đọc từng bản sao theo cơ chế hạ tầng thực tế. Chưa kiểm cấu hình hay chính sách lưu các bản này. |
| Worker memory | Dữ liệu job đã giao có thể còn trong bộ nhớ tiến trình worker. Readback ở DB không đo được vòng đời bản sao trong worker, OS hay crash dump. Tránh ghi raw/envelope vào log hoặc telemetry. |
| Audit, receipt, ledger | Bảo toàn khóa attempt, receipt và các khoản hold/usage/reconciliation phục vụ truy vết. Một hold chưa đối soát tiếp tục theo contract hiện hữu. Ledger cho biết chi phí và quyết định đã ghi; quyền source/mandate hiện tại phải do writer Knowledge xác lập. |

## Điều kiện đóng mở môi trường restore

1. Khi lab đủ tài nguyên, lấy logical dump của database tổng hợp sau report, trước thu hồi. Ghi run/attempt, phạm vi, revision nguồn/mandate, mốc snapshot, SHA-256 archive và parent checkout. Tạo thu hồi bằng writer có thẩm quyền ở nguồn đang hoạt động, bảo toàn receipt và revision của quyết định đó.
2. Chỉ restore vào database cách ly trong lab riêng, chỉ người vận hành recovery có quyền kiểm tra. Chặn kết nối ứng dụng, runtime, worker, scheduler, dispatcher và người dùng từ trước restore; giữ nguyên ACL/RLS sản phẩm. Không đưa DSN cho dịch vụ. Chỉ đọc projection tối thiểu từ kết nối quản trị lab sau phục hồi.
3. Đối chiếu nguồn Knowledge còn được tin cậy với trạng thái phục hồi, qua **đúng tenant/brand/campaign, nguồn, mandate, revision và receipt**, gồm các quyết định sau snapshot. Kiểm đầy đủ thứ tự/độ bao phủ đến mốc cutover. Đóng băng phát việc trong khi so khớp. Đối chiếu hold và usage độc lập. Kiểm tra gate Guide trên dữ liệu đã đối soát và yêu cầu người có thẩm quyền xác nhận trước khi cấp quyền thực thi.
4. **Gap.** Hệ thống có writer Knowledge, journal và fence dựa vào dữ liệu hiện tại của database. Test restore hiện hữu so dữ liệu, fence và các guide theo snapshot. Không tìm thấy contract tự lấy mọi thu hồi Knowledge sau recovery point từ một nguồn độc lập có thẩm quyền rồi chứng minh lịch sử đầy đủ. Nếu chỉ còn archive cũ, không có nguồn đủ mới hoặc không chứng minh được đầy đủ, **giữ cách ly, cấm thực thi**. Không mở lại quyền, tự phát lệnh thu hồi hoặc sửa journal để làm đẹp kết quả. [Kiểm restore hiện hữu](../../../tests/check_postgres_upgrade.py) · [Fence tại thời điểm consume](../../../migrations/product_guide.sql)

Bằng chứng lịch sử #71 khôi phục được 34 bảng, 8 guide và authority fence của snapshot. Năng lực đối soát thu hồi WF-06 phát sinh sau snapshot vẫn phải kiểm riêng. Nhóm DBA và chủ Knowledge cần phê duyệt thời hạn lưu active/backup/WAL và cách chứng minh freshness trước khi cân nhắc đóng R71-01. [Chứng nhận lịch sử](../sales-reliability/MAIN-71.md)

<a id="ms151"></a>
## MS151 · Kiểm phạm vi sau mốc sao lưu trong lab

**R71-01 vẫn mở.** Chạy `python scripts/restore_authority.py --evidence` từ gốc repo. Tám bộ dữ liệu tổng hợp in ra dưới `fixtures`. `fixture_digest` ràng buộc nội dung bộ mẫu. `reports` ghi kết quả. Các mã băm dùng SHA-256 của JSON với khóa sắp thứ tự, không khoảng trắng, ký tự ngoài ASCII được escape. Chúng phát hiện lệch dữ liệu, không xác thực thẩm quyền. Hàm `check` chỉ phục vụ đối chiếu mẫu trong bộ thử. Không đưa dữ liệu thật vào đây.

| Mẫu | Kết quả | Người phụ trách cần kiểm |
|---|---|---|
| missing_writer | MISSING_EVIDENCE | Chủ Knowledge xác nhận nguồn còn sống độc lập với bản sao và đích. |
| missing_scope | INVENTORY | DBA so toàn bộ tenant, khách, thương hiệu và chiến dịch, kể cả phạm vi không có thay đổi. |
| unconfirmed | UNCONFIRMED_SILENCE | Yêu cầu xác nhận riêng từng phạm vi trống, số sự kiện bằng 0 và mốc không đổi. |
| gap | GAP | Đối chiếu từ vị trí ngay sau snapshot đến hết mốc cuối. Không tự bỏ qua đoạn thiếu. |
| late | CUTOVER_CHANGED | Đọc lại mốc và toàn bộ xác nhận dưới cùng khóa ghi. Có thay đổi thì cần bổ sung phần chênh lệch và kiểm lại. |
| shared | SHARED_DECISION | Hai chiến dịch của cùng thương hiệu dùng chung nguồn. Đối chiếu lại nếu quyết định khác nhau. |
| withdrawals | WITHDRAWN | Ba thu hồi trong chiến dịch A, gồm nguồn và ủy quyền. B dùng nguồn riêng. Phải chặn sử dụng quyền cũ. |
| control | PROVEN_SILENCE | Hai xác nhận trống đầy đủ trong mẫu. Chỉ chuyển xem xét, vẫn cách ly. |

Mẫu giới hạn ở các quyết định đang có hiệu lực lúc sao lưu. Mỗi phạm vi có luồng riêng, epoch và mốc đầu riêng. `sequence` là thứ tự quyết định trên một phiên bản, `position` là thứ tự trong luồng mẫu. Mỗi sự kiện rút quyền kết thúc hiệu lực trên đúng đối tượng, không mô phỏng cấp lại. Biên nhận ràng buộc nội dung sự kiện. Mã chuỗi bắt đầu từ mã snapshot cùng điểm đầu phạm vi, sau đó gắn lần lượt từng biên nhận duy nhất. Phát lại cùng ID và nội dung chỉ tính một lần. Xung đột, sai luồng, sai phiên bản hoặc thay đổi bằng chứng khi đọc lại đều giữ chặn. Khi kiểm không trọn vẹn, bỏ toàn bộ kết quả áp dụng tạm. Chỉ số `affected.index` bắt đầu từ 0 theo `snapshot.points`.

`isolation_required=true` và `isolation_verified=false` ở cả tám trường hợp. Chưa có nguồn độc lập đã xác thực, khóa ghi thật, replay bền vững qua sự cố, đối soát chi phí, kiểm dispatch/consume trên đích phục hồi hay chữ ký mở lại. Không lấy số thứ tự từng phiên bản trong API làm journal toàn cục. [Kiểm thử](../../../tests/test_restore_authority.py) dùng đối chứng API đang sống. [Hợp đồng đầy đủ](mailbox-b/RESTORE-AUTHORITY.md) vẫn cần chủ Knowledge và DBA quyết định.

<a id="ms152"></a>
## MS152 · Kiểm gián đoạn ghi thu hồi

Chạy `python -m scripts.restore_rehearsal` từ gốc repo. Lệnh chỉ dùng mẫu MS151, không nhập tệp, không đọc dữ liệu khách hàng, không khởi động bộ phát lệnh. `restore=BLOCKED`, `isolation_required=true` và `isolation_verified=false` luôn giữ nguyên. Kết quả kiểm phạm vi MS151 vẫn xem bằng `python scripts/restore_authority.py --evidence`.

Một lần thử giữ tiến trình cha sống để nhớ mốc đã xác nhận. Tiến trình con được phép ghi đúng một sự kiện trong vùng tạm. Trạng thái nguồn hoặc ủy quyền, biên nhận và vị trí đã áp dụng nằm trong cùng giao dịch SQLite. Chỉ một tiến trình ghi được bắt đầu giao dịch ghi tại một thời điểm. Chạy tiếp từ kết nối mới phải xác minh lại toàn bộ chứng cứ MS151, so `binding` gồm phiên bản quy ước, snapshot và manifest, kiểm biên nhận theo thứ tự và dựng lại trạng thái từng đối tượng để đối chiếu. Khi gặp yêu cầu lặp, chỉ nhận lại kết quả đã ghi nếu khớp đầy đủ và đúng một bước chưa được xác nhận.

| Dừng tiến trình con | Số biên nhận khi mở lại trước commit | Số biên nhận khi mở lại sau commit |
|---|---:|---:|
| Thu hồi nguồn thứ nhất | 0 | 1 |
| Thu hồi ủy quyền | 1 | 2 |
| Thu hồi nguồn thứ hai | 2 | 3 |

Mỗi lần mở lại, gửi lặp toàn bộ sự kiện. Đối chiếu `interruptions[].on_reopen` với bảng. Sau khi chạy tiếp, mỗi danh sách `receipts` phải đúng ba biên nhận như `reference`. `decisions` là trạng thái đối chứng đã xác minh. Phạm vi 0 có ba quyết định đã rút, phạm vi 1 có một nguồn riêng không đổi. Trạng thái chưa rút trong mẫu không cấp quyền dùng nguồn.

`replay=VERIFIED` xác nhận sáu phép thử cục bộ. Nếu `replay=BLOCKED`, lưu mã lý do và giữ cách ly. `CHECKPOINT` hoặc `PROJECTION` yêu cầu đối chiếu biên nhận và quyết định. `BINDING` hoặc `CUTOVER_CHANGED` yêu cầu kiểm lại lịch sử và mốc chốt, không ghép với mốc cũ. `STORAGE` cần kiểm nơi lưu. Không tạo lại dữ liệu đã mất rồi coi là chạy tiếp. Giữ SHA, mã thoát và JSON riêng, không sao chép biên nhận lên phiếu khách hàng.

Không thử mất điện, mất cả tiến trình cha, hỏng thiết bị, phục hồi PostgreSQL, chi phí thực hay chữ ký độc lập. Vùng tạm không phải kho checkpoint vận hành lâu dài. Trong kiểm thử API, nếu nguồn bị thu hồi giữa hai lần kiểm thì mốc cũ bị từ chối. Cả hai nền dùng writer đang sống, không có khôi phục thật. [Điều kiện để mở lại](mailbox-b/RESTORE-AUTHORITY.md) vẫn giữ nguyên.

<a id="ms153"></a>
## MS153 · Kiểm khoản giữ, mức dùng và biên nhận

Chạy `python -m scripts.restore_costs` tại gốc dự án. Công cụ chỉ đọc mẫu dựng sẵn, không truy cập tài khoản, không sửa sổ hoặc phát lệnh. Kết quả theo micro-USD, một phần triệu USD. Mã thoát 0 chỉ xác nhận đã xuất kết quả. `restore=BLOCKED` và `isolation_verified=false` kể cả khi số dư khớp.

| Mẫu | Kỳ vọng | Người phụ trách cần lưu ý |
|---|---|---|
| unknown | PENDING | Chưa xác minh một lần đã gửi. Giữ 700. Lần khác ghi chi 31. |
| refunded | MATCHED | Sau hóa đơn 350 và hoàn đủ, gửi lại hóa đơn cũ không làm chi phí tăng. Còn chi 31 của lần khác. |
| duplicate_usage | LEDGER_MISMATCH | Mức dùng bị ghi hai lần. So từng dòng theo thứ tự gốc. |
| conflict | RECEIPT_CONFLICT | Cùng mã trong cùng tenant phải trỏ cùng lần thực thi và số tiền. |
| lost_hold | LEDGER_MISMATCH | Thiếu dòng tạm giữ. Không tự bù số dư. |
| omitted | INVENTORY | Bỏ cả lần thực thi đã hoàn và các dòng đi kèm. Tổng tiền vẫn khớp nhưng sai kiểm kê. |
| late | CUTOVER_CHANGED | Bằng chứng lúc chốt đã đổi. Lấy lại xác nhận của nguồn độc lập. |

`binding` dùng cùng snapshot và manifest với MS152. Trước đối chiếu, ghim riêng danh sách run, phạm vi, lần thực thi, kỳ gốc, khoản giữ, tình trạng gửi và đóng, số dùng và biên nhận theo thứ tự. Chỉ bỏ lần gửi lại y hệt. So từng bút toán trong từng lần thực thi rồi so khoản giữ cộng chi của từng run. Không dùng tổng cả công ty để bù sai giữa các bên.

Chỉ xét các lần đã đóng. Nếu chưa gửi, giải phóng đúng khoản giữ và từ chối ghi chi. Với yêu cầu đã gửi nhưng chưa xác minh, không suy ra mức dùng bằng 0. Khi có số token hợp lệ trong mẫu, nhân đơn giá đã ghim lúc đặt trước, cộng rồi làm tròn lên một lần. Với hóa đơn, số tiền là giá trị thay thế tuyệt đối, phần ghi sổ là chênh lệch. Hóa đơn có thể vượt khoản giữ. Chỉ mã mới được điều chỉnh chi phí. Không tự giải phóng ngân sách hoặc cấp lại quyền vì hóa đơn khớp.

[Thử nghiệm PostgreSQL](../../../tests/test_pool_dispatch.py) tạo tình huống riêng trong lab rồi đọc số liệu cùng một snapshot giao dịch để kiểm. Phân biệt với [bảy mẫu ngoại tuyến](../../../tests/test_restore_costs.py). Dữ liệu chi phí và mã băm tổng hợp không chứng minh nguồn độc lập, thông tin xác thực, sang tháng thật hoặc toàn bộ sổ production. Chỉ kiểm mẫu token dương và xác nhận chưa có số liệu, không thay thế kiểm hạn mức token của gateway hay mô hình ghi nhận riêng của adapter cục bộ không token. [Hợp đồng mở quyền](mailbox-b/RESTORE-AUTHORITY.md) giữ nguyên.

<a id="ms154"></a>
## MS154 · Khởi động lại điều phối từ đĩa

Chạy `python -m scripts.restore_restart` ở gốc repo. Đây là diễn tập ngoại tuyến trên SQLite tạm với mẫu dựng sẵn. Lệnh tạo một lượt đối chứng liền mạch và chín lượt gián đoạn. Mỗi lượt gián đoạn có hai tiến trình điều phối kế tiếp nhau. Tiến trình giám sát còn sống để khởi chạy và so kết quả, chỉ truyền đường dẫn thư mục cho tiến trình thay thế.

### Chứng cứ trong một lượt

- `archive.sqlite` là bản sao SQLite của trạng thái ban đầu trước khi áp dụng các thu hồi mẫu. Công cụ sao bản này vào `target.sqlite`. Đích lưu mã băm archive, định danh lượt và mã băm dữ liệu kiểm tra. Hai lượt có cùng nghiệp vụ vẫn khác định danh.
- `evidence.json` chứa bằng chứng thu hồi và chi phí MS151–153. `witness.sqlite` ghi mã băm, mốc và từng xác nhận, tách khỏi giao dịch cập nhật quyết định. Đối chiếu toàn bộ chuỗi, kiểm kê, số dư và trạng thái từng đối tượng. Không dùng tệp bị thiếu như mốc rỗng.
- Hàng đợi mô phỏng có một việc chưa nhận. Công cụ thử nhận việc trong giao dịch luôn hoàn tác. Cơ chế chặn trên bảng thử phải từ chối thao tác này cả trước và sau khi áp dụng. Không có dispatcher hoặc worker thật.
- Chỉ khi đọc lại sau lần xác nhận cuối mới báo kết quả. `PENDING` trong ca kiểm thử riêng vẫn giữ khoản chờ dù đã ghi đủ thu hồi. `MATCHED` chỉ đối chiếu tập dữ liệu đã ghim. Không tự mở quyền.

### Cách đọc JSON

Với bước thứ `n` từ 1 đến 3, `confirmed` là số xác nhận trong sổ riêng, `applied` là số biên nhận trên đích. Đọc `on_reopen` ngay khi tiến trình thay thế mở lại và `final` khi kết thúc. Các trường ở cấp trên cùng thuộc lượt đối chứng.

| Điểm ngắt | confirmed | applied | Hành động |
|---|---:|---:|---|
| before · trước commit quyết định | n − 1 | n − 1 | Áp dụng bước n |
| after · sau commit, chưa ghi xác nhận | n − 1 | n | Đối chiếu rồi chỉ ghi xác nhận còn thiếu |
| confirmed · sau commit xác nhận | n | n | Tiếp tục sau bước n |

Đích lùi, tiến quá một bước, thiếu chứng cứ, sai chiến dịch, chi phí lệch hoặc không chặn nhận việc đều phải dừng. Giữ riêng JSON, mã thoát và SHA. Không ghi biên nhận chi tiết vào phiếu khách. Khi gặp `STORAGE`, `WITNESS`, `CHECKPOINT` hoặc `PROJECTION`, giữ cách ly và đối chiếu bản gốc. Với `INPUT_CHANGED`, `ARCHIVE_CHANGED` hoặc `WRONG_TARGET`, kiểm lại cùng lượt, phạm vi và mốc. Không tự ghi đè bằng chứng để tiếp tục.

Lệnh chỉ tự tạo và dọn vùng tạm, không hỗ trợ nhập DB khác. Hai sổ cùng máy chưa phát hiện được khi toàn bộ tệp cùng quay về một mốc hợp lệ trước đó. Mã băm cục bộ không xác thực tác giả. Không kiểm mất điện, mất cả máy, nguồn độc lập, quyền hạ tầng hay khôi phục PostgreSQL. `drill=VERIFIED` xác nhận chín ca, `restore=BLOCKED` giữ nguyên. [Điều kiện mở lại](mailbox-b/RESTORE-AUTHORITY.md) vẫn cần thẩm quyền riêng.
