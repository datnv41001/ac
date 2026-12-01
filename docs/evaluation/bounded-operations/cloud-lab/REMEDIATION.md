# PR #75 · Quyết định sau phản biện LAB-03

Main của repo public `datnv41001/ac`, ID 1468316820, được đọc lại ở `813b59fee57484e4929c1873e2675d9feb1cf752`. PR vẫn draft tại `94a96b90cf0f2508c4dc48fe35972f461203dc84`, trial `fa55c1330424584306bed63941bd06d5fcb47aa2`, cùng tree `05005e61f7c0b533ac95cd1bcfec8740778c4a5e`. Bản sửa được bàn giao local cho Independent Technical Reviewer. Người hưởng lợi là reviewer và DBA cần bằng chứng để quyết định có cấp một lượt đo Renderer.

## R75-01 · Công bố bị chặn tại Render

GitHub ghi suite Render 125628684000 queued, 0 check run và 0 GitHub deployment cho reviewed head. Head và trial cũ có 0 Actions run. API danh sách dịch vụ Render trả HTTP 401. Chưa xác minh được workspace, service, Blueprint, deployment đang chạy/chờ và chi phí. Giá của service preview phụ thuộc cấu hình service gốc; các tài nguyên của preview environment cũng có thể tính phí theo giây.

1. Chủ Render kiểm tất cả workspace liên kết với repo, kể cả tên cũ. Trong từng Service → Settings ghi Git branch, auto-deploy mode, build filters, PR Previews mode và plan. Trong Blueprints kiểm branch, preview mode và tài nguyên. Đối chiếu Deploys, Events, Previews và Billing cho PR 75, nhánh review và SHA đã nêu. Bàn giao xác nhận có thời điểm, phạm vi workspace và định danh đã lược. Giữ kín credential và giá trị biến môi trường.
2. Commit công bố dùng cả `[skip ci]` và `[skip render]`. Với automatic service previews và Blueprint previews, dùng `[skip preview]` trong **tiêu đề PR** trước push, sau khi chủ Render xác nhận tác động. Thêm marker vào tiêu đề PR hiện hữu có thể **thu hồi preview đang chạy**. Có thể dùng label cho service preview, nhưng Blueprint cần marker tiêu đề. Kiểm các deploy hook hoặc tích hợp riêng nếu có.
3. Chỉ khi chủ dịch vụ đã xác minh phạm vi, chi phí, các deployment hiện tại và đường publish an toàn, đọc lại base/head, rules, trigger và marker rồi cập nhật cùng PR. Lượt này giữ nguyên title, nhãn, settings và branch remote.

[Render auto-deploy](https://render.com/docs/deploys) · [Service previews](https://render.com/docs/service-previews) · [Blueprint previews](https://render.com/docs/preview-environments)

## R75-02 · Environment chưa sẵn sàng cho dispatch

Main trả protected=false, danh sách environments rỗng, GET renderer-qualification trả 404. Repo thuộc tài khoản cá nhân và chưa có biến repo trùng hai tên approval.

1. Chủ repo vào Settings → Environments → New environment → `renderer-qualification`. Chọn **Selected branches and tags**. Tạo duy nhất một rule kiểu **Branch** với tên chính xác `main`. Bỏ tag, wildcard và refs/pull. Với repository chưa có branch protection, chế độ Protected branches only có thể cho phép mọi nhánh.
2. Thêm Required reviewer độc lập, bật Prevent self-review, tắt Allow administrators to bypass configured protection rules. Xác minh environment secrets rỗng, token contents:read, đọc lại protection rules và danh sách branch policies. Kiểm không có biến approval trùng tên ở scope rộng hơn.
3. Sau các quyết định merge và dispatch riêng, đặt environment variable `AMC_RENDERER_APPROVED_SHA` theo full merge SHA đã đọc lại. Dispatch một lần trên main. Khi job chờ environment, owner đặt `AMC_RENDERER_APPROVED_RUN_ID` bằng ID thật, đọc lại hai giá trị; reviewer khác dispatcher kiểm SHA, run và attempt=1 trước khi duyệt. Step đầu đọc qua `vars` trong job gắn environment và so với GitHub trước checkout. Xóa hai biến sau khi guard đạt. Nếu runner chưa nhận được giá trị tạo trong lúc chờ, guard dừng; giữ kết quả âm.
4. Phải xác minh danh tính người duyệt, cấm bypass, tác dụng thực của branch policy và giá trị runner nhận ở lượt hosted. Chưa có chứng nhận chi phí hay quyền chạy. [Chính sách environment](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [Thời điểm biến có hiệu lực](https://docs.github.com/en/actions/reference/workflows-and-actions/variables)

## R75-03–05 · Phạm vi hồ sơ sửa

| Finding | Bản sửa và bằng chứng offline | Cần kiểm trên hosted Linux |
|---|---|---|
| R75-03 | Sealer đối chiếu workflow, run, harness, SQL/host system ID, PG 160016, schema 26, bốn role, fixture đã ghim, scope probe, process generation, timestamp, preflight, chuỗi telemetry, commit và cleanup. | Đọc SQL và pg_control, xác minh 24 batch, 36 receipt, bytes media, quyền thật, resource và latency thực. |
| R75-04 | STOP có stage, UTC/monotonic, mã lỗi, timeout, exit code khi quan sát được và site đã lọc. Giữ nguyên receipt từ batch qua controller tới host. Tách hạn 30 giây của request khỏi hạn 45 giây của RPC gồm probe/readback. Ghi issued, started và commit quan sát được. | Seal/upload có step outcome riêng. Xác minh timestamp của GitHub, hash artifact tải về và điều kiện cleanup. Exit code/timeout nội bộ của action có thể chưa biết. |
| R75-05 | Recovery tiếp tục theo từng tài nguyên dù child lỗi. Kiểm nhãn và tên/ID thực, kể cả khi lệnh tạo đã timeout. Hậu kiểm container, volume, image và thư mục credential. Docker inspect đối chiếu namespace, ports, user, mounts, root filesystem, capability và tên biến được phép. App kiểm loopback và route. | Kiểm effective configuration trong Docker thật, isolation, telemetry, tình trạng sau hủy cưỡng bức và thời gian recovery/seal/upload. Cleanup thiếu hậu kiểm chưa đủ nghiệm thu. |

Job tối đa 60 phút, ngừng cấp việc trước phút 50, chốt recovery trước phút 54, dành cửa sổ riêng cho seal và upload (mỗi bước tối đa 2 phút). RAM chung ≥2 GiB, RAM cấp renderer ≥4 GiB, disk từng volume ≥20 GiB, tăng DB/WAL/temp ≤2 GiB. CPU >85% trong 15 giây, request >30 giây hoặc tenant khác chậm thêm >500 ms là điều kiện dừng. Thời gian seal/upload trong log và thời gian từng step của GitHub phải được đối chiếu sau run. ASGI TestClient đo endpoint trong tiến trình; chưa có kết quả HTTP SLO ở production.

Chạy lại `python -B test_offline.py` trong `engineering/ops-cloud`. [Log kiểm thử](offline-tests.txt) · [Kiểm định tĩnh](verification.json) · [Manifest](SHA256SUMS.txt). Reviewer có thể xóa một trường bắt buộc, đổi tenant probe hoặc đảo clock trên fixture hoàn chỉnh và kiểm rằng thư mục public không được tạo. Rollback trước công bố là giữ nguyên reviewed head của PR. Renderer NOT RUN (0/36), R60-03 và R71-01 OPEN, Restore BLOCKED, Production và Commercial GA NO-GO.
