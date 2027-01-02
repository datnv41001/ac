# Qualification vận hành giới hạn · AMC-OPS-QUAL-01A

**02/01/2027 · R71-01 vẫn OPEN.** [Văn bản thô nằm lại bao lâu](RETENTION.md): số đo lab khi bộ điều phối dừng, khóa kéo dài, dồn việc, và trong bản sao. [Một trang cho người phục hồi dữ liệu](RESTORE-OPERATOR.md).

**Renderer phase 1 · PASS.** Independent review accepted 24/24 batches, 36/36 committed previews and 56/56 cross-tenant probes at concurrency 1/2. The [Cloud Lab index](cloud-lab/README.md) preserves all four original archives, scope limits and decision history. Restore remains BLOCKED.

**Lịch sử Mailbox B · lượt B · 20261130T113745Z.** Cluster disposable tại tested main `7695565d` đã chạy 6/6 mục tiêu và 4/4 đối chứng. PASS_WITH_CONDITIONS trong lab. Preflight lịch sử bên dưới và lượt A dừng ở SID vẫn giữ kết quả BLOCKED. [Ma trận](mailbox-b/REVIEW.md) · [Manifest lượt B](mailbox-b/MANIFEST.json) · [Renderer](mailbox-b/RENDERER-TASK.md) · [Restore Authority](mailbox-b/RESTORE-AUTHORITY.md)

**STOP trước request đầu tiên.** Trên máy Windows ngày 30/11/2026, bộ đếm bộ nhớ khả dụng trả 705 MiB. Ngưỡng dừng chung là dưới 2.048 MiB. Renderer còn yêu cầu tối thiểu 4.096 MiB để bắt đầu. Ổ đĩa có 64.055.812.096 byte trống (59,66 GiB), đạt yêu cầu 20 GiB. Ba mẫu chỉ đọc sau quyết định lần lượt ghi 807, 779 và 718 MiB; CPU 12,54–38,61% trong khoảng quan sát này. Ba mẫu không đủ để kết luận về CPU trong 15 giây. Quyết định dừng đã có hiệu lực từ mẫu đầu. [Telemetry Windows, thời gian UTC và độ chính xác](preflight.json)

## Chứng nhận PR #72

Đã kiểm PR còn mở, đúng base, head, trial và tree trước merge. GitHub trả `protected=false`, không có rule áp dụng hay required check; head chưa có hosted check. Đã tải lại đủ 27 blob của manifest theo head, đối chiếu kích thước và SHA-256. Merge thường vào `main` lúc **08:04:12 ngày 30/11/2026 (UTC+7)**. Commit message dùng `[skip ci]` theo giới hạn inference. GitHub trả **0 workflow run** cho merge SHA khi chứng nhận. Kết quả 838 đạt, 2 skip là regression Windows của candidate #72; 3/3 hosted job thuộc main sau #71. [Chứng nhận máy đọc được](merge-72.json) · [PR #72](https://github.com/datnv41001/ai-company/pull/72) · [JUnit candidate #72](../sales-reliability/REGRESSION.md) · [CI của #71](../sales-reliability/MAIN-71.md)

| Đối tượng | Git SHA hoặc SHA-256 |
|---|---|
| Merge, baseline vòng vận hành | `cf14269b3867739edf10c86515b26ea26e2e3a14` |
| Parent 1, main trước merge | `88af810a71363b3a1e06e1ded04dfbc3598c2da7` |
| Parent 2, approved head | `0347399f4f9369f92536dba90efa265d23fb3d29` |
| Trial GitHub #72 | `ba0ba93f5b1c5a6e2950a5963eecfaa5f292dbee` |
| Tree chung merge/head/trial | `73e26dab732b2460f2fdd94f76a8984193f9b968` |
| Manifest #72 | `30c362a96a6b441a5f41bd6ed7255a5d8a66d7c58a96276ee8ec13cc27dac57d` |

## Số ca và phạm vi bằng chứng

| Mailbox | Thu hồi | Đã cấp / đã chạy | Chờ lần đo khác |
|---|---|---:|---:|
| Dispatcher ngừng | Source | 0 / 0 | 1 |
| Dispatcher ngừng | Mandate | 0 / 0 | 1 |
| Knowledge lock | Source | 0 / 0 | 1 |
| Knowledge lock | Mandate | 0 / 0 | 1 |
| Backlog | Source | 0 / 0 | 1 |
| Backlog | Mandate | 0 / 0 | 1 |

Tổng 6 ca mục tiêu bị dừng ở preflight; 0/4 attempt đối chứng tối đa được cấp. Số liệu report commit, thu hồi, downtime, lock, backlog, heartbeat, consume, result/body, lease, checkpoint, guide, usage và reconciliation của **cả sáu ca** đều chưa đo. Không có fixture setup, transaction, database restore, tài nguyên lab phải dọn hoặc hàng ledger phát sinh trong đợt này. Thiếu quan sát không có nghĩa là invariant PASS. Raw result và envelope không được đưa vào telemetry.

**Renderer R60-03 · BLOCKED.** Giai đoạn 1 gồm tối đa 24 batch và 36 request mục tiêu. Đã cấp 0, chạy 0; toàn bộ ma trận chờ đủ headroom. Chưa có sample latency, lock wait/hold, render, commit/rollback, edit/QA, RSS, throughput, growth hay media; median và max chưa xác định. Quy trình render hiện giữ khóa trong transaction tạo preview. Trước lần đo khác, xác nhận DB disposable, CPU/RSS/storage, clock đơn điệu và quyền tra pg_locks, pg_stat_activity. Dùng clip 18/32 giây, cùng board, hai board cùng brand hoặc hai tenant, chỉ concurrency 1/2. Cold là process API mới, warm là process đã render; dùng request ID mới. Giữ edit/QA baseline cùng scope trước batch. Dừng khi render quá 30 giây, edit/QA tenant khác vượt baseline 500 ms hoặc vi phạm giới hạn dùng chung. Phiên này chưa kiểm tra khả dụng của DB hay công cụ đo lock bằng cách mở kết nối. [Thiết kế và điểm giữ khóa](../sales-reliability/OPERATIONS.md)

**R71-01 · OPEN.** Bằng chứng lịch sử từ #72 ghi một lần ngắt thật trước commit và một lần consume bằng PID/backend mới. Một usage 110/12 token tổng hợp, lease đóng, 0 checkpoint Content, 0 guide; mỗi loại hold/usage có đúng một hàng. Kết quả chỉ thuộc attempt đó. Sổ thử cũ cũng có ca thu hồi source/mandate với receipt/replay. Thời hạn lưu tối đa khi mất dispatcher, khi lock và khi backlog vẫn là câu hỏi mở. [Receipt cũ](../sales-reliability/mailbox-restart.json) · [Các thứ tự commit cũ](../guide-qualification/postgresql/README.md)

**Cách ghi lần đo kế tiếp.** Chủ Workforce dùng fixture guide, worker được giao, fence và dispatcher hiện hữu. Lấy monotonic và UTC trước khi gửi report/withdraw và sau khi observer trên kết nối khác thấy commit. Lưu khoảng quan sát cùng độ phân giải; trường `attempts.started` chỉ là thời điểm bắt đầu attempt. Ghi thời điểm process dừng/khởi động, PID/backend, lock acquire/release, heartbeat, tuổi report chờ, thời điểm consume và khoảng observer thấy NULL/{}; cùng run, attempt và scope xuyên suốt. Outage/lock tối đa 15 giây, recovery tối đa 30 giây, mỗi backlog tối đa hai attempt đối chứng còn quyền. Kiểm quyền đọc raw của runtime/worker qua metadata, checkpoint/guide/lease, một usage tương ứng usage đã xác minh, receipt/replay và giữ hold khi chưa xác minh. Dừng tại lỗi invariant đầu tiên, giữ RED. [Fixture restart](../../../tests/test_guide_dispatcher_restart.py) · [Thu hồi trong giao dịch thật](../../../tests/test_product_guide_mailbox.py) · [Fence](../../../migrations/product_guide.sql)

**Giới hạn cho cả đợt.** Tối đa 60 phút kể cả recovery và thu số đo, tổng tăng trưởng DB/WAL/temp tối đa 2 GiB. Dừng cấp request khi RAM dưới 2 GiB, disk dưới 20 GiB, CPU trên 85% liên tục 15 giây, có timeout/OOM, thiếu telemetry, tác vụ khác bị ảnh hưởng, sai quyền/revision, partial receipt hoặc sổ cái lệch. Các giá trị này là giới hạn lab. Không có số liệu để phê duyệt SLO hoặc retention production. Phí provider 0, cloud mới 0; đơn giá giờ công và điện máy thực tế chưa đo.

## Bốn luồng và quyết định tiếp nối

1. **Marketing Operations.** Điều phối viên kiểm theo plan đã ký, nguồn và consent của inquiry khi tư vấn MOQ. Quyết định khả thi tiếp theo là yêu cầu người mua xác nhận **số lượng theo đơn vị bán** nếu còn thiếu. Cần nghiên cứu thêm khi chưa biết nguyên nhân nhiều hồ sơ thiếu điều kiện. Thay creative cần căn cứ và revision được duyệt riêng. Writer optimization hiện tạo proposal với report digest theo plan/cutoff; một người duyệt khác kiểm digest rồi mới phát work package nội bộ. Một inquiry tổng hợp chưa xác định tác động nhân quả hay KPI mới. R64-02 OPEN, dừng rerun chuyên biệt; nếu xuất hiện tự nhiên thì giữ request, inbox đúng revision và journal trước retry. Hủy một inquiry chặn xử lý tiếp hồ sơ đó; rút consent toàn liên hệ và suppression qua nhiều campaign còn là hai contract khác. [Nguồn Sales](../sales-reliability/journey/README.md) · [Writer và quyết định tối ưu](../../../app/campaign_operations.py)
2. **Engineering Reliability.** Infrastructure/DBA và Workforce xem preflight trước lần đo khác trên lab cục bộ. Cần bằng chứng recovery theo từng ca và quyết định retention riêng. Xem điều kiện cách ly và dữ liệu thu hồi sau recovery point. [Restore authority và PostgreSQL](RESTORE.md)
3. **AI & Knowledge.** WF-03, WF-06/1 và kết quả âm RS-01 là baseline. R70-01 OPEN. D/A/C tối đa 72 lượt vẫn PROPOSED; O-09 chưa niêm phong. #65 vẫn draft ở head `3a9d8908fed6bb062cc364f43d79889647075f0d`, chờ provenance độc lập và đồng bộ baseline. [Các điều kiện chấm, custodian, vault và readback](../sales-reliability/READINESS.md)
4. **Practitioner.** R71-02 OPEN. Phép thử khả thi 4 giờ 25 phút dự kiến khoảng 1.333.333 đồng; pilot đầy đủ 20 giờ, trần 6.490.000 đồng. Cả hai ở mức đề xuất. Người phê duyệt nhân sự/ngân sách quyết định sau. Chưa có business validation. [Protocol](../sales-reliability/READINESS.md)

**Kiểm tra gói bàn giao.** Tại root chạy `python -m pytest -q docs/evaluation/bounded-operations/test_evidence.py` và `ruff check docs/evaluation/bounded-operations/test_evidence.py`. Các phép kiểm offline đối chiếu metadata Git, receipt cũ và giới hạn; kết quả nằm trong [JUnit](junit.xml). Kiểm dữ liệu máy trên Windows bằng `Get-Counter '\Memory\Available MBytes'` và `Get-PSDrive C`. [Manifest của diff](MANIFEST.json). Hoàn nguyên bằng bỏ draft hoặc revert riêng commit hồ sơ. Core v26, 49 module, 37 vai trò và 24 workflow cha. Production và Commercial GA **NO-GO**.

**Câu hỏi cho Independent Reviewer.** Mẫu RAM đầu có đủ để kích hoạt ngưỡng dừng chung không? Có bằng chứng độc lập nào cho phép biết các quyết định thu hồi sau điểm phục hồi trước khi mở lại dispatcher?
