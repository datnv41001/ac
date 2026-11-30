# Cloud Lab · Hồ sơ công bố để Independent Technical Reviewer đánh giá

**Lịch sử LAB-02 tại `94a96b90`.** [Hồ sơ hiện hành LAB-03](REMEDIATION.md) ghi điều kiện trước lần push kế tiếp. Quyết định LAB-02 chỉ cho phép công bố draft PR. Renderer NOT RUN (0/24 batch, 0/36 request). Restore BLOCKED. R60-03 và R71-01 OPEN. Mailbox B PASS_WITH_CONDITIONS. Production và Commercial GA NO-GO.

Repo công khai **datnv41001/ac**, ID **1468316820**. Tên trước là datnv41001/ai-company. Base công bố là `813b59fee57484e4929c1873e2675d9feb1cf752`. Runtime test tương lai là `7695565d16591dd367d392e8fa1c34655aaefcd7`, tree `96857a2e908bf8daaaf1db6f12b04edaf551c25a`. Guard dùng repo ID. Bảy workflow hiện hữu giữ nguyên, kể cả điều kiện model dùng tên repo lịch sử. [Workflow mới](../../../../.github/workflows/amc-ops-qualification.yml) · [Runbook và 15 trường](../../../../engineering/ops-cloud/README.md)

## Kiểm chứng và delta từ LAB-01

Đã đối chiếu 28/28 thành viên của ZIP LAB-01, gồm 27 tệp và manifest. SHA-256 ZIP gốc là `73a22048e20b9ae0f9c07934d105cbf2280f63aa8e95ca75718a8f261975ddcc`. Bản công bố thêm pin Git tree riêng cho toàn bộ harness, guard explicit event, loại host/Linux/X64 và run ID đã duyệt. Receipt host có workflow SHA, harness tree, run ID, runtime SHA/tree. Khi disk thiếu, launcher dừng ngay, không xóa cache trên host. Ngưỡng admission và ma trận giữ nguyên. Manifest mới tính theo byte Git của toàn bộ diff, trừ chính manifest. Head, tree, trial và checksum của gói công bố được bàn giao qua PR. [Xác minh mới](verification.json) · [Kiểm thử offline](offline-tests.txt) · [Manifest](SHA256SUMS.txt)

**Phạm vi bằng chứng.** 27/27 test offline đạt. actionlint 1.7.12 trả exit 0 trên workflow cuối. Đã kiểm hash của binary archive trước khi lint. Hai OCI image Linux/amd64 ghim digest, hai Action ghim commit, 42 package ghim version và wheel hash. Phép chạy offline không có initdb, SQL login, admission sau startup, số đo Linux, render, inference hay restore. [Nguồn và pins từ LAB-01](sources.json)

## Vì sao công bố không chạy inference

Bản đọc trực tiếp từ GitHub trước push ghi 7 workflow active, Actions enabled. Main trả protected=false và danh sách required checks rỗng. Endpoint classic protection dưới tài khoản maintainer trả 404 “Branch not protected”. Rulesets (kể cả inherited) và rules cho main/nhánh review trả danh sách rỗng. Snapshot có từng event, workflow digest và các run không ở trạng thái terminal. [Readback trước công bố](publication-gates.json)

ci.yml chạy trên push/pull_request và gọi inference thật trong workforce-model. matched-model có thể gọi workflow_call nếu thỏa điều kiện. department-study cũng bắt pull_request. Các workflow còn lại chỉ dùng push/pull_request có path filter. Không có create, pull_request_target hoặc workflow_run trong bảy workflow đã kiểm. Nhánh mới trỏ ngay vào một commit có [skip ci]. Cùng commit làm head khi mở draft PR. GitHub áp dụng skip cho cả hai event này. Workflow mới chỉ dùng workflow_dispatch; quyền mở draft không bao gồm dispatch. Không dựa vào draft hoặc path filter để chặn model. [Quy tắc skip của GitHub](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs)

## Điều kiện DBA và Security trước một lượt thực thi

- **DBA** xác nhận đổi từ Windows native sang Linux Docker, PG 16.16 SCRAM, secrets mới chỉ trong job, PGDATA disposable, đúng system ID/schema/role và cleanup. Bắt buộc có preflight ≥20 giây sau startup, RAM chung ≥2 GiB, RAM khi bắt đầu renderer ≥4 GiB và disk trống ≥20 GiB trên mọi volume liên quan. Standard runner công bố 14 GB disk. Tài nguyên thật có thể chặn cả lượt trước request đầu.
- **Security** xác nhận environment renderer-qualification chỉ duyệt main đã review, required reviewer, ngăn self-review/bypass theo policy. Chứng thực policy ở GitHub trước khi giao quyền. Kiểm cùng namespace loopback, PID visibility, drop capabilities, không có Docker socket/token GitHub trong app. Phần build lấy dependency công khai trước workload. Artifact public chỉ xuất projection được kiểm, retention 1 ngày, có SHA-256. Repo settings chưa thay đổi trong lượt công bố.
- **PO và reviewer** xác nhận scope tổng hợp, một run/attempt, ngân sách tăng trưởng DB/WAL/temp ≤2 GiB, CPU >85% liên tục 15 giây thì dừng, render >30 giây hoặc edit/QA tenant khác chậm thêm >500 ms thì dừng. Job tối đa 60 phút, launcher dừng cấp việc ở khoảng phút 50 để dành thời gian recovery/evidence. Chỉ chọn standard GitHub-hosted Ubuntu 24.04 x64. Kiểm lại free compute, storage, retention và nơi nhận evidence trước dispatch.
- **Restore** vẫn thiếu authority độc lập, completeness/freshness và cutover fence. Merge tooling hoặc có đủ RAM/disk không cung cấp bằng chứng đóng finding.

## Mẫu phê duyệt tương lai · chưa có hiệu lực

1. **Independent Reviewer** ghi PR, base, head/tree, trial/tree, Git tree harness, SHA-256 manifest, verdict và điều kiện còn mở.
2. **PO** duyệt merge nội bộ đúng head nếu base, tree, rules và required checks vẫn khớp. Dùng merge commit có [skip ci], giữ nguyên protection. Nếu policy thay đổi hoặc có khả năng kích hoạt model thì dừng trước merge.
3. **DBA và Security** ghi mã quyết định, ngày, người chịu trách nhiệm, phạm vi và hạn hiệu lực cho đúng environment. Chủ repo xác nhận readiness của protected environment trước khi dispatch.
4. **PO** duyệt tối đa một manual dispatch trên merge SHA đã đọc lại, cùng harness tree và runtime ở trên, với chi phí phát sinh cho phép 0. Đặt AMC_RENDERER_APPROVED_SHA theo full merge SHA. Người có quyền dispatch nhập đúng SHA, ghi run ID. Trong lúc job chờ environment review, gắn AMC_RENDERER_APPROVED_RUN_ID với đúng run ID trước khi cho chạy. Xóa hai biến phê duyệt sau khi gate đã đi qua. Không tự rerun, chuyển sang Codespaces hoặc VM trả phí.
5. **Bàn giao cuối lượt tương lai** ghi verdict theo từng batch, tổng request, telemetry, cleanup, hash manifest và artifact đã lưu vào kho được duyệt. Trường hợp thiếu artifact hoặc gate dừng vẫn giữ toàn bộ trạng thái âm có thể kiểm chứng.
