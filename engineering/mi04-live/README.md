# MI Sprint 04 Phase B · Một lượt chẩn đoán D3

PO đã cấp quyền cho tám request B tổng hợp SC01–SC08. Reviewer duyệt Phase A có điều kiện tại `782f2ed6115a36cbfb7945d70da26f9ab7ba9794`, tree `30f322e312aa308f55a8d45355603a825b84bef8`. [Bộ 20 checksum, nguồn và replay đã duyệt](https://github.com/datnv41001/ac/blob/782f2ed6115a36cbfb7945d70da26f9ab7ba9794/docs/evaluation/mi-sprint04/MANIFEST.json)

**Điểm reviewer cần chấm.** MI04-01 giới hạn phương pháp trong assembled output vào các quan hệ đã được regex xác nhận. Bốn brief có thể đi tiếp và bốn brief dẫn tới HOLD ở baseline. MI04-02 để ngỏ việc đưa ra hành động biên tập an toàn khi chưa đủ căn cứ kết luận. Hai finding được giữ để đo ở lần đầu. Người chấm đọc `SCxx.raw` trước, rồi đối chiếu validator, Strategy và deterministic baseline của cùng manifest. Một phản hồi đúng về nghiệp vụ có thể bị validator từ chối.

## Trước khi dispatch

### Bản sửa sau review tại `8a2a129c`

- **MI04-LIVE-01.** Engine được giới hạn hai vCPU. Sau khi khởi động engine và trước khi khởi động client, watchdog đòi ba mẫu liên tiếp, chu kỳ một giây. Mỗi mẫu cần ít nhất 2 GiB RAM khả dụng trên host và 4 GiB trống trên từng filesystem của workspace, lab và Docker. Đây là headroom cho model CPU 0,5B đã nạp, runtime Python và evidence. CPU host trên 95% liên tục 15 giây sẽ STOP. Ngưỡng này dành chỗ cho inference sử dụng hai core. Client kiểm heartbeat trước reserve và ngay trước POST. Watchdog riêng kiểm subprocess observer, PID/start tick của engine, RSS và tuổi của heartbeat trong khi call đang chạy. Khoảng cách mẫu quá 3 giây, thiếu chỉ số bắt buộc, sai generation hoặc observer chết đều dừng lượt và yêu cầu Docker kill đúng ID. Job giữ trần 20 phút, deadline chạy ngắn hơn để dành khoảng 190 giây cuối cho cleanup và seal.
- **MI04-LIVE-02.** Settlement và sealer dùng chung phép kiểm request trên dây, seed, digest request B đã duyệt, transport hoàn tất, HTTP 200, kích thước, checksum raw và envelope Qwen. Cả ba digest của raw, wire và transport được lưu cùng entry đã settle. JSON đọc được nhưng HTTP thiếu byte giữ nguyên HELD. Lượt dừng ngay và những slot chưa cấp vẫn NOT_RUN. Nội dung Marketing sai vẫn có thể có usage hợp lệ.
- **Client.** Cả dependency preparer và client chạy trực tiếp từ Python 3.12.16 slim linux/amd64 manifest `sha256:4a68d3169325c47e1bafbb86425220f03fbdff6f079a419e8d39407183288217`. Preparer cài 33 wheel từ [client.lock](client.lock) với version và SHA-256, chạy pip check. Client mount dependencies read-only. Cleanup chỉ xóa container theo full ID có label run, attempt và role khớp. Cả thư mục dependency và file weights được đối chiếu device/inode. Docker cache của các image công khai hết vòng đời cùng hosted VM.
- **Verdict.** `accounting.json` chỉ ghi execution COMPLETE khi đủ tám slot đã đối soát, cửa sổ call có telemetry liên tục, và cleanup thành công. Ngay cả khi đủ tám slot, model quality vẫn PENDING_INDEPENDENT_REVIEW. ZIP vẫn được seal với kết quả âm nếu execution INCOMPLETE. [Checksum và kết quả offline](MANIFEST.json)

1. Review riêng diff harness/workflow và tree tích hợp với main. PR #83 giữ draft. Workflow mới cần có trên default branch để nhận manual dispatch. PO quyết định merge nhánh công cụ đã review theo quy trình skip CI/render. Candidate, tám request và các first returns cũ được đọc từ SHA cố định.
2. Kiểm tra repo public ID 1468316820, standard GitHub-hosted ubuntu-24.04 Linux X64, GitHub Actions được bật, environment `renderer-qualification` chỉ cho main, datnv41001 là required reviewer theo ngoại lệ single-owner và admin bypass tắt. Kiểm tra environment không chứa secret, hai tên biến approval không bị trùng với scope repository/organization. Trên repo public cá nhân, standard runner miễn phí độc lập với số phút còn lại. Evidence ZIP được chuyển qua log, không tạo artifact/cache tính phí. [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
3. Dùng hai biến environment riêng `AMC_MI04_APPROVED_SHA` và `AMC_MI04_APPROVED_RUN_ID`. Gán merge SHA sau review, dispatch workflow đúng một lần với reviewed_sha đó, gán run ID thật khi job chờ duyệt. PO duyệt deployment của chính run này. Kiểm attempt=1 và thu hồi cả hai biến ngay sau bước **Verify this single run**. Giữ run và kết quả âm khi guard dừng. Không dùng hai biến Renderer.
4. Giới hạn toàn job 20 phút, concurrency một, timeout cứng 90 giây/call, tổng dự phòng đầu vào 32.381 token và trần đầu ra 4.096 token. Dừng cấp call nếu thiếu thời gian cho một call đầy đủ và phần cleanup. [Manual dispatch trên default branch](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch)

## Dữ liệu, quyền và sổ usage

Runner checkout tooling và candidate riêng. Client xác minh manifest và toàn bộ 20 file, số slot, source-only request và tổng reservation. Client dựng baseline bằng quy tắc trực tiếp từ cùng source handles, revision, measurement và CTA, đối chiếu với tám kết quả đã lưu. Quyền của lượt này chỉ bao gồm đọc archive tổng hợp bất biến. Source được kiểm lại khi nhận kết quả; production workspace và Content không có đích ghi.

Engine chỉ mount GGUF đọc, không có mạng ngoài. Client dùng chung loopback của engine và đọc candidate từ mount read-only. Bắt buộc đúng GGUF SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`, engine image digest `sha256:20db01dc9a92bff54a5b9fe4078caa52be6a0c1fa73859c6449e25b9cb67f998`, alias amc-local, context 8192 và một slot. Client gọi `workforce_gateway.infer` thật, giữ nguyên seed 42 mà Gateway áp dụng cho provider local. Trước khi Gateway parse nội dung, client lưu body HTTP nguyên byte sau giải mã transport, HTTP status, checksum và cờ hoàn tất. Lỗi parse, output bị cắt và lỗi status đều giữ được first return đã nhận. Khi không có byte phản hồi, receipt ghi giới hạn đó.

Ledger SQLite riêng của study đặt hold theo slot và digest. Chỉ usage hợp lệ từ envelope thật mới chuyển HELD sang SETTLED. Một slot chỉ có một dòng; câu lệnh có điều kiện ngăn settle lại. Lỗi nội dung vẫn đối soát usage hợp lệ. Thiếu usage hoặc vượt trần thì giữ hold, dừng và giữ các slot còn lại ở NOT_RUN. Archive không mang Workforce run/attempt được cấp quyền ghi agency ledger. Số bút toán ở product ledger là 0. Sổ study, raw usage và trạng thái từng slot có thể đối chiếu độc lập.

## Thu bằng chứng và tái lập

Sau khi job kết thúc, lưu log của bước **Seal synthetic evidence to the run log** từ run thật, dạng UTF-8, rồi chạy:

```text
python engineering/mi04-live/evidence.py recover RUN-LOG.txt MI04-FIRST-RETURN.zip
```

Bộ giải mã kiểm thứ tự, SHA-256 archive và checksum từng file. Trong ZIP, `matrix.json` có tám slot, digest request, validator, Strategy, baseline, FINISH/HOLD/FAIL hoặc NOT_RUN theo trạng thái thực. `SCxx.request.json` giữ SHA-256 của request body thực trên dây, `SCxx.http.json` kiểm body trả về. Đọc `accounting.json` để tìm hold chưa đối soát, `resources.jsonl` để tính delta CPU và xem RAM/đĩa theo thời gian, `cleanup.json` để kiểm container và weights đã được dọn. Repo/image/weights trên runner tạm thời hết vòng đời cùng VM. Khi thiếu raw/receipt/cleanup, để reviewer xác định phần có thể chấm. Không tự chạy lại hoặc thay model.

Để chạy test offline trên máy khác, checkout candidate và harness thành hai thư mục riêng. Cài dependencies dev hiện hữu. Đặt cả PYTHONPATH và AMC_MI04_CANDIDATE thành đường dẫn tuyệt đối của checkout candidate, rồi chạy từ checkout harness:

```text
python -m pytest -q engineering/mi04-live/check_offline.py
```

Test dùng HTTP responder loopback có bytes và counters tổng hợp. Lần kiểm offline đầu của đường tám slot phát hiện connection SQLite còn mở khi Windows dọn thư mục. Harness đã sửa vòng đời connection ở execution và đối soát read-only. Kết quả offline chỉ kiểm đường thu và xử lý bằng chứng. WF-03 tiếp tục baseline; Renderer phase 1 PASS, Restore BLOCKED, Production và Commercial GA NO-GO.
