# Mailbox B · Hồ sơ đối chiếu cho Independent Technical Reviewer

**PASS_WITH_CONDITIONS** theo quyết định sơ bộ của reviewer. Maintainer tái tính offline từ 12 artifact của lượt `20261130T113745Z`. Cả 12 SHA-256 khớp manifest gốc `1906953f02a65bcab2ddc4b7b00bee16c9b3712e7a743201dfcb58e10d2577e9`. Tested commit `7695565d16591dd367d392e8fa1c34655aaefcd7`, tree `96857a2e908bf8daaaf1db6f12b04edaf551c25a`, PostgreSQL 16.16, core v26, loopback 55433, system ID `7713927811339402272`. Chủ lab xác nhận danh tính Windows. Token launcher và postmaster cùng SID, quan hệ PID cha/con khớp, token launcher bị giới hạn, owner PGDATA khớp. Bản công bố giữ kết quả đối chiếu danh tính. [Receipt đã lược](receipts.json)

## Ma trận sáu ca

Đơn vị ms. Hai cột đầu đo khả năng đọc result qua SQL trên attempt đang hoạt động. Recovery ở cột cuối dùng mốc quan sát sẵn sàng sau outage, mốc nhả lock hoặc đối chứng cuối đã được quan sát đóng. Cận dưới 0 nghĩa là hai mốc có thể nằm trong cùng tick.

| Ca | Sự kiện × đối tượng thu hồi | XID report / thu hồi | Report → NULL | Thu hồi → NULL | Sau sự kiện → NULL | Verdict |
|---|---|---|---:|---:|---:|---|
| MB-01 | Dispatcher ngừng × source | 906 / 907 | 1672–1734 | 1438–1562 | Ready 0–46 | PASS |
| MB-02 | Dispatcher ngừng × mandate | 1060 / 1061 | 2078–2156 | 1687–1875 | Ready 0–63 | PASS |
| MB-03 | Knowledge lock × source | 1213 / 1214 | 187–281 | 0–265 | Nhả khóa 0–156 | PASS |
| MB-04 | Knowledge lock × mandate | 1376 / 1377 | 171–266 | 0–250 | Nhả khóa 0–172 | PASS |
| MB-05 | Hai đối chứng chờ trước × source | 1812 / 1813 | 312–391 | 218–391 | Đối chứng cuối 0–79 | PASS |
| MB-06 | Hai đối chứng chờ trước × mandate | 2254 / 2255 | 297–391 | 219–375 | Đối chứng cuối 0–78 | PASS |

**Cách tái tính.** Đặt khoảng commit report hoặc thu hồi là [a,b] và khoảng consume là [c,d]. Tính [max(0,c−b),d−a] trên các mốc monotonic, rồi làm tròn ms. Report/thu hồi có XID và assertion `pg_xact_status = committed`. Với consume, c là trước lời gọi, d là sau khi kết nối owner riêng thấy cùng attempt closed, result NULL và body rỗng. `consume` mở transaction trong [pool_dispatch.py](../../../../app/pool_dispatch.py). Không có XID hay thời điểm COMMIT riêng của consume. Việc đọc trạng thái dùng projection boolean qua owner trong lab; observer quyền thấp thu telemetry PostgreSQL. [Receipt và các mốc đầu vào](receipts.json)

- **Outage.** Backend cũ biến mất, tiến trình mới gửi heartbeat và consume bằng PID/backend khác. Từ bắt đầu dừng tới lúc sẵn sàng ≤1672/2078 ms, trong trần 15 giây. Từ lúc xác nhận dừng tới nhìn thấy NULL ≤1562/1875 ms. Thời điểm thật sự hết outage nằm giữa xác nhận dừng và receipt ready; cận tương ứng tới NULL là 0–1562/0–1875 ms. Khoảng 0–46/0–63 chỉ bắt đầu khi nhận ready.
- **Lock.** Giao dịch writer bị giữ trước commit, thấy advisory lock được cấp. Lần poll không chặn trả về chưa consume và attempt vẫn reported. Poll chiếm 94/63 ms; bao ngoài thời gian giữ khóa ≤187/171 ms. Khóa được thả sau `poll_end` và trước `revocation.upper`. Dùng hai mốc này cho [a,b]. Không có timestamp lock manager hay số đo thời gian backend chờ khóa chính xác.
- **Backlog.** SQL đối chiếu thứ tự theo started/ID và kiểm target vẫn reported sau khi từng đối chứng đóng. Từ commit report mục tiêu tới quan sát đối chứng cuối đã đóng là 312–312/297–313 ms theo đồng hồ đã ghi. Mỗi backlog đúng hai đối chứng còn quyền; từ từng lần ghi nhận cuối tới NULL ≤79/78 ms. Trần recovery 30 giây đạt ở cả sáu ca, kể cả cách tính bảo thủ của lượt gốc.
- **Độ phân giải.** Mốc UTC ghi tới phần triệu giây, monotonic tính bằng giây. Nhiều mốc trùng hoặc cách nhau khoảng 15–16 ms trên host Windows này. Receipt không lưu `get_clock_info`, độ phân giải danh định và sai số hiệu chuẩn chưa xác minh. Khoảng trong bảng là cận quan sát trên đồng hồ đó. Heartbeat trước/sau là probe chủ động, không đo thời gian hệ thống tự phát hiện dispatcher chết.

## Quyền, trạng thái cuối và chi phí

Mỗi mục tiêu và mỗi đối chứng có scope tenant/client/brand/campaign, run, attempt, receipt và manifest tổng hợp. Harness nối attempt → task bằng run/step và so cả worker/Content trước report. Có mười attempt và mười run phân biệt. `revoked_revision` lưu giá trị ID của đối tượng được chọn để rút quyền; receipt không chứa toàn bộ lịch sử revision Knowledge. Revenue hoặc chất lượng đầu ra Marketing chưa đo.

| Quan sát | Căn cứ và giới hạn |
|---|---|
| Quyền | Đúng membership, không superuser/BYPASSRLS với ba login được probe. Worker và observer thiếu SELECT result, dispatcher có SELECT. Kiểm tra take/candidates và observer thấy session qua projection tối thiểu. App dùng runtime để thực hiện API. Thiếu readback trực tiếp SELECT result trên **runtime**. Grant tại [migration 009](../../../../migrations/009_company_operations.sql) cấp SELECT cho dispatcher; membership theo chiều dispatcher kế thừa runtime. Trạng thái runtime tại lượt B chỉ có căn cứ tĩnh. |
| Sáu lần kết thúc | Kết quả `guide_authority_changed`, closed, result NULL, body rỗng, lease NULL, chỉ checkpoint Director, không có guide cùng campaign hoặc deliverable đầu ra. Gửi lại worker report và consume lần nữa đều trả false theo harness. Kiểm receipt mã 200/200/409, sổ cái sau replay đúng một hold, một usage, một receipt. Usage 110/12 token tổng hợp, rate 0. [Assertion checkpoint/guide](../../../../tests/test_product_guide_mailbox.py) |
| Bốn đối chứng | MB-05 và MB-06 mỗi ca có hai run khác nhau. Đối chứng 1 báo cáo thành công, đóng mailbox, sổ cái đúng hold → usage. Đối chứng 2 báo timeout tổng hợp, đóng mailbox, chỉ có hold. Harness đọc ledger bằng SQL và kiểm target còn chờ. Không đo tiền bị giữ ở đơn giá dương hay hoàn thành guide cho bốn đối chứng. |
| Tài nguyên | 234 mẫu host; 195 mẫu PG. RAM thấp nhất 3,665 GiB, disk thấp nhất 52,305 GiB, CPU cao nhất 60,55%. Post-start 23 mẫu/22,125 giây. PGDATA mới đạt 74.627.950 byte tại đỉnh lấy mẫu, 74.769.310 byte sau shutdown. DB từ 11.516.951 lên tối đa 16.071.703 byte, WAL tiến 4.225.680 byte, bộ đếm temp 0. PGDATA bao gồm DB/WAL/temp; cộng lại sẽ đếm trùng. [Dữ liệu chuỗi](resource-series.json) · [Tổng hợp](resources.json) |
| Phạm vi đo | Khoảng mẫu host lớn nhất 1,031 giây, PG 1,459 giây; DB telemetry bắt đầu sau provision. Các peak giữa hai mẫu và dung lượng transient trước mẫu PG đầu không xác định. Hai snapshot RSS là của launcher/postmaster. Tổng lượt 348,083 giây, mailbox 229,733 giây. Không có tín hiệu STOP. Cluster B dừng, pidfile mất; so listener trước/sau khớp. Chi phí provider/cloud mới bằng 0. Nhân công, điện và chi phí máy thực tế chưa đo. |

**Quyết định còn mở.** Preflight lịch sử và Execution A (SID không khớp, 0/6) giữ nguyên. R71-01 OPEN. 2,156 giây là cận trên lớn nhất của sáu khoảng report → NULL; còn thiếu quyết định DBA, chủ Knowledge và Product Owner về retention online và bản sao. WAL, snapshot, replica, backup, MVCC và bộ nhớ worker có vòng đời riêng. Trạng thái SQL chưa chứng minh xóa vật lý. Renderer R60-03 và Restore vẫn BLOCKED. Production và Commercial GA NO-GO.

## Bảo quản và tái lập

Một [receipt lịch sử của Guide Qualification](../../guide-qualification/postgresql/report_commits_first-source.json) có trường `runtime_login: false` trên run và attempt khác. Test tại checkout ghim cũng có assertion quyền này. Hai nguồn giúp kiểm contract runtime; vẫn thiếu giá trị đo tại chính cluster B. Helper đo host ngoài manifest 12 file có SHA-256 đọc lại trong vòng closure là `721af3108b39755749bfefdf4a97235685ac966ba3fe79339fbba8ece0b63a33`. Lượt B không ghi checksum helper lúc chạy.

Custodian giữ 12 file gốc theo manifest riêng, gồm supervisor, cases, dispatcher probe và trình đọc token. Cũng cần giữ phụ thuộc đo host `ops-lab-readiness02/observe.py` (ngoài 12 file), checkout và Python environment tương thích. Không gói PGDATA, khóa, raw payload, đường dẫn máy hay SID người dùng. Reviewer được quyền đọc kho riêng có thể tái tính offline theo lệnh dưới đây, truyền hai thư mục riêng vào script phân tích bàn giao kèm candidate. Script dùng thư viện chuẩn, không kết nối PostgreSQL.

```text
python -B audit_offline.py <THU_MUC_RECEIPT_GOC>/20261130T113745Z <THU_MUC_SO_SANH_MOI>
```

So SHA-256 của ba JSON được tái sinh với [manifest riêng](MANIFEST.json). Bản công bố có các scope/UUID tổng hợp, mã giao dịch, PID chạy lab, LSN và số đo cho reviewer tự kiểm tra từng hàng. Bộ harness thực thi gốc tiếp tục lưu riêng với checksum. Để tái lập **một lượt thực thi mới**, người vận hành cần quyền riêng, cluster rỗng và danh tính đã xác nhận; entry point lịch sử là `python -B <private-run-dir>/run.py` từ checkout ghim, cùng các bước admission, helper và `harness.ready` của lượt B. Không chạy lại lệnh trên lab B đã sử dụng. Nếu cần version hóa harness trong Git, trình riêng bốn file harness và helper, thay đường dẫn/SID cố định bằng đầu vào, review phạm vi và privacy trước.

Bước kế tiếp là [task Renderer](RENDERER-TASK.md) và [contract Restore Authority](RESTORE-AUTHORITY.md). Chờ quyết định riêng về ngân sách và việc công bố candidate.
