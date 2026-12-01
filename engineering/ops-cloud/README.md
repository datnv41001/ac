# AMC · Renderer trên lab Linux dùng một lần

**Trạng thái đề xuất.** Gói này chuẩn bị một lượt đo R60-03 cho reviewer. Người dùng nghiệp vụ cần nhận preview của đúng storyboard đã duyệt trong khi khách khác tiếp tục biên tập và QA. Chưa có số liệu latency từ Linux. Mailbox B giữ PASS_WITH_CONDITIONS, R60-03/R71-01 OPEN, Restore BLOCKED, Production và Commercial GA NO-GO.

## Phiếu phê duyệt cho một lượt

| Trường | Nội dung |
|---|---|
| 1. Task ID | AMC-OPS-CLOUD-LAB-01-RENDERER, một run ID và một attempt. |
| 2. Bối cảnh | Recovery-03 dừng trước startup. Cluster Windows cũ giữ offline. Chưa có máy lab vật lý riêng. |
| 3. Mục tiêu | Xác minh media, quyền và ảnh hưởng tới tenant lân cận của thao tác tạo preview. |
| 4. Quy chuẩn | [RENDERER-TASK](https://github.com/datnv41001/ac/blob/813b59fee57484e4929c1873e2675d9feb1cf752/docs/evaluation/bounded-operations/mailbox-b/RENDERER-TASK.md) và [OPERATIONS](https://github.com/datnv41001/ac/blob/7695565d16591dd367d392e8fa1c34655aaefcd7/docs/evaluation/sales-reliability/OPERATIONS.md). |
| 5. Baseline | Repo ID 1468316820. Main trước công bố `813b59fee57484e4929c1873e2675d9feb1cf752`. Checkout runtime `7695565d16591dd367d392e8fa1c34655aaefcd7`, tree `96857a2e908bf8daaaf1db6f12b04edaf551c25a`. SHA của workflow được review và SHA runtime được ghi riêng. |
| 6. Phạm vi | Sau phê duyệt riêng, công bố đúng package đã đối chiếu, một manual dispatch trên standard public Ubuntu 24.04 x64. Khởi tạo duy nhất cluster test PostgreSQL 16.16, schema v26. |
| 7. Ngoài phạm vi | Model, paid API, dữ liệu thật, Mailbox, Restore, thay runtime, runner lớn, Windows lab cũ và production. |
| 8. Chức năng | Supervisor đo tài nguyên, tạo DB và scope tổng hợp, kiểm xác thực, migration, observer và health qua ASGI. Đo batch trực tiếp qua endpoint AMC trong API process riêng. |
| 9. Ràng buộc | 60 phút cả job. Mục tiêu 12 phút chuẩn bị/admission, 8 phút dựng fixture và instrumentation, 30 phút ma trận, 10 phút recovery/thu evidence. Tối đa 3 giờ công kế hoạch (DBA/hạ tầng 1,5, Workforce 1, reviewer 0,5). Chi phí dịch vụ mới được phép 0. |
| 10. Nghiệm thu | Cần 24 batch và 36 receipt hợp lệ, đúng run/board/QA revision/scope/landing, đủ media, đầy đủ baseline edit và QA. Kiểm quyền đọc media chéo tenant. Giữ số liệu và kết luận riêng cho từng batch. Reviewer quyết định finding. |
| 11. Kiểm thử | 18/32 giây × cùng board/hai board cùng brand/hai tenant × concurrency 1/2 × cold/warm. Tất cả concurrency 1 trước 2. Mỗi cặp dùng một API PID, cold dùng process mới, warm bắt đầu sau cold thành công. Không có warm-up render hoặc lượt smoke thêm. Mỗi batch baseline edit/QA riêng. |
| 12. Bảo mật | Chỉ dữ liệu tổng hợp. Token GitHub contents:read chỉ dùng checkout. DB network none, API dùng chung network namespace loopback của DB, user non-root, root filesystem chỉ đọc, drop capabilities, no-new-privileges, không gắn Docker socket. |
| 13. Tài liệu | Khi được phép công bố, thêm mục liên kết gói này vào HANDOFF trên nhánh review. Sau run mới ghi run ID, SHA, digest và disposition vào bounded operations. Dữ kiện lịch sử giữ nguyên. |
| 14. Evidence | Metadata CPU model, affinity, cgroup/quota, Linux runner image, Python/Pillow/WebP, PG system ID, role và schema. Host và DB lấy mẫu mỗi giây, RAM/disk, RSS/peak, CPU-time, WAL/temp, sessions/locks và blockers. Mỗi request có thời gian UTC/monotonic, lock/commit/rollback, size/digest media, scope alias, latency và delta; mỗi batch có median/max/count và throughput. |
| 15. STOP, rollback, bàn giao | RAM chung <2 GiB hoặc khi cấp render <4 GiB; disk <20 GiB trên volume liên quan; tăng DB/WAL/temp >2 GiB; CPU >85% liên tục 15 giây; request >30 giây; edit/QA tăng >500 ms; telemetry stale, OOM, timeout, sai quyền/pin hoặc receipt thiếu. Dừng cấp việc, giữ ô chưa cấp NOT RUN, thu hồi đúng container/volume/image theo nhãn run, hủy credential và bàn giao cho Independent Technical Reviewer. |

## Quy trình công bố và thực thi sau review

1. PO duyệt một lần cho đúng manifest, chi phí tối đa 0, publication path, một run manual và budget. DBA duyệt PostgreSQL Docker/Linux, SCRAM, hệ thống file, migration/observer và hủy volume. Security duyệt network namespace, chia sẻ PID namespace chỉ để đối chiếu PID backend, phân quyền và trường được xuất. Maintainer ghi tên người duyệt, ngày, expiry, digest, repo ID và main được phép.
2. Trước công bố, đọc lại main, visibility, rulesets/required checks và toàn bộ trigger. Các commit nhánh và merge commit cần chỉ thị skip dành cho cả push/pull_request để tránh workforce-model, hoặc đường công bố có policy tương đương đã được xác minh. Tránh close/reopen/ready-for-review gây event ngoài kế hoạch. Nếu required CI cần inference hoặc skip làm required check pending, dừng và trình chủ policy. Không bypass protection. Workflow dispatch phải hiện diện trên default branch. [Skip behavior](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs) · [Manual dispatch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
3. Chủ repo cấu hình environment `renderer-qualification` chọn **Selected branches and tags**, chỉ một quy tắc kiểu Branch có tên chính xác `main`, required reviewer độc lập, ngăn tự duyệt và không cho bỏ qua. Ghi biến environment `AMC_RENDERER_APPROVED_SHA` bằng **full SHA chứa workflow đã đối chiếu sau publication**. Khi job chờ duyệt environment, đặt AMC_RENDERER_APPROVED_RUN_ID bằng đúng ID của lượt được cấp. Duyệt run đúng người yêu cầu và đúng commit. Thiếu protection, policy hoặc xác nhận runner miễn phí thì giữ BLOCKED. Branch/fork có thể sửa YAML riêng của họ nên việc bảo vệ environment và quyền dispatch là điều kiện phía GitHub.
4. Maintainer chọn manual dispatch trên main, nhập cùng SHA. Workflow kiểm repo ID, public, main, SHA input, workflow SHA, biến approval, run attempt đầu tiên và mutex. Sau khi duyệt đúng run, gỡ quyền cho các dispatch mới bằng cách xóa biến approval khi gate đã đi qua. Không re-run hay cho phép run thứ hai dùng approval này.
5. Host checkout hai revision với persist-credentials false. Chỉ ở pha chuẩn bị mới cần GitHub, Docker Official Images và PyPI. Dockerfile dùng image Python ghim digest, chỉ cài wheel với hash, kiểm dependency. Giữ nguyên các thư mục của runner và dừng nếu thiếu disk. Đo lại sau khi chuẩn bị, cả trên volume thật của Docker; nếu thiếu thì STOP.
6. PostgreSQL tạo password ngẫu nhiên trong thư mục host riêng 0700, chỉ bind file bootstrap read-only cho container PG. API supervisor nhận password một lần qua stdin và truyền migration DSN cho riêng migration child. Cấu hình PG chỉ listen 127.0.0.1 trong namespace bị cắt egress, không publish port. Đối chiếu system ID từ pg_controldata với SQL thật và phiên bản `160016`, HBA, DB name, PGDATA/tablespace trước migration. Runtime/API không nhận GitHub token. Không có vault dùng lại hoặc credential Windows.
7. Sau health và observer, mỗi giây lấy mẫu trong cửa sổ ≥20 giây. Số liệu DB/WAL/temp dùng cận trên bảo thủ, kể cả khi WAL được tái sử dụng. Các giới hạn thời gian RPC hoặc telemetry có thể dừng một batch trước khi đủ evidence về latency của sản phẩm. Khi đó đọc reason, scope và timeline trước khi quy nguyên nhân.
8. Khi xong hoặc STOP, hai container dừng, volume và image của run bị gỡ, secret bootstrap xóa. Hậu kiểm qua exit code và nhãn Docker. Nếu runner bị cưỡng bức hủy, dựa trên việc GitHub thu hồi VM để cô lập; cleanup ứng dụng và số đo còn thiếu giữ trạng thái chưa xác minh. Kiểm job log và summary trước khi kết luận.
9. Chỉ thư mục do `seal.py` tạo thành công được upload, retention 1 ngày. So SHA256SUMS sau khi tải. Danh sách trường cho phép loại headers, raw body, DSN, envelope, secrets và bytes media. File lạ bị bỏ qua, trường lạ trong receipt làm bước seal thất bại. Tải artifact đúng hạn và lưu theo policy bằng chứng của PO. Nếu checkout, seal hoặc upload thất bại, lưu run ID, bước dừng và trạng thái thiếu artifact.

## Lặp lại kiểm thử offline

Đọc [quyết định LAB-03](../../docs/evaluation/bounded-operations/cloud-lab/REMEDIATION.md) trước khi công bố hoặc duyệt chạy. ASGI TestClient đo trong tiến trình API; TLS, reverse proxy và SLO HTTP production nằm ngoài phép đo.

Từ thư mục này, chạy `python -B test_offline.py`. Các adapter có nguồn nội bộ từ fixture của Recovery-02 và instrumentation của Recovery-03. Các test dùng dữ liệu giả lập, bao gồm cả một ma trận đầy đủ trong bộ nhớ. Các kết quả này không cung cấp latency hoặc receipt nghiệp vụ từ renderer.

### Fixture 18 giây và 32 giây

Run [46552810372](https://github.com/datnv41001/ac/actions/runs/46552810372) dừng khi chuẩn bị landing, trước request Renderer đầu tiên. Artifact gốc chỉ ghi `fixture.py:40`. Đối chứng SQLite ở runtime `7695565d` tái hiện HTTP 409 tại `approved_destination` dòng 76 và assertion ở `knowledge_fixtures.py:21`. Brief giáo dục gốc dùng `choose_session`. Chỉ đổi thành RFQ vẫn thiếu đơn vị bán đã duyệt.

Harness tạo brief RFQ mới cho buổi đọc nhịp 18 giây, kèm báo giá tổng hợp theo lượt. Storyboard và landing dùng cùng hành động từ lúc lập brief. Ca khay linh kiện giữ nguyên 32 giây. Harness chuẩn bị cả hai độ dài cho hai tenant và kiểm tra các pin trước vòng cấp request. Diagnostic của assertion landing chỉ ghi substage, mã HTTP khi có response, tên tệp được phép và số dòng.

Để kiểm lại offline, dùng Python cùng dependencies test của runtime đã ghim. Đặt `PYTHONPATH` gồm thư mục harness, checkout runtime và thư mục `tests` của runtime. Đặt `DATABASE_URL=sqlite:///:memory:` và `AMC_DEV_MAILBOX_DIR` trỏ vào thư mục tạm riêng. Từ harness chạy `python -B -m pytest -p no:cacheprovider -p agency_fixtures test_fixture_compatibility.py test_offline.py`. Các phép kiểm dùng API QA và landing thật trên SQLite, mô phỏng publisher và hàng đợi PostgreSQL. Qualification trên hosted runner vẫn cần quyết định riêng.

### Điều phối Edit/QA theo tenant

Mỗi batch tạo event riêng cho từng tenant có request render. Tại lối vào renderer, request ID nối với tenant dự kiến và tenant trên route đã xác thực. Edit và QA chờ event của tenant khác. Khi hai tenant cùng render, cả hai cặp probe chờ độc lập; khi chỉ A render, chỉ B có phép đo liên tenant. Hai request cùng tenant dùng tín hiệu renderer đầu tiên của tenant đó. Mỗi phép đo vẫn phải có khoảng giao dương với thời gian render thực tế của tenant khác và delta so với baseline tối đa 500 ms. Thiếu tín hiệu trong 10 giây thì dừng.

Kiểm thử lịch A trước B, B trước A, render đồng thời, sai scope, mất event và không giao thời gian bằng cách thêm `test_probe_schedule.py` vào lệnh pytest ở trên. Phép thử dùng đồng bộ event, API tổng hợp trong bộ nhớ và dữ liệu SQLite.

[Run 46558198780](https://github.com/datnv41001/ac/actions/runs/46558198780) có 16 batch PASS, một FAIL và bảy NOT RUN. Hai request của batch 17 trả HTTP 200, nhưng cả Edit và QA của B kết thúc trước khi A bắt đầu render. Một trong hai mẫu PostgreSQL trong cửa sổ request cho thấy backend A (7414) chờ advisory lock với B (7409) là blocker. Cận giữ khóa đầu tiên đến commit của A là 1774,50–1775,17 ms; của B là 1077,11–1077,69 ms. Telemetry thiếu định danh khóa và thời điểm bắt đầu/kết thúc chờ. Phạm vi khóa và ảnh hưởng nhân quả đến latency còn mở.

### Chẩn đoán observer

[Xem phân tích run 46561316741 và quy trình đọc receipt](../../docs/evaluation/bounded-operations/cloud-lab/observer-reliability/REVIEW.md). Chạy thêm `test_observer.py` trong lệnh pytest offline ở trên. Nếu thư mục tạm mặc định của Windows thuộc SID khác, truyền `--basetemp` trỏ tới **thư mục mới, chưa tồn tại** trong vùng evidence được phép ghi.

## Diễn giải kết quả

Cold/warm áp dụng cho process API. OS page cache và PostgreSQL cache tồn tại suốt job, không được flush giữa hai batch. Lock hold là cận suy từ thời gian statement và transaction, observer lấy mẫu có thể bỏ lỡ một wait ngắn. Cùng một VM chạy DB, API và observer nên cạnh tranh CPU là một phần của phép đo. So sánh Windows chỉ sau khi nêu CPU model, quota/affinity, PID, phiên bản, giới hạn disk, cold/warm và cỡ mẫu. Các ngưỡng chỉ áp dụng cho qualification tổng hợp. Kết quả chưa xác lập SLA production.
