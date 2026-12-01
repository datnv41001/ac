# MI04 · Đối chứng D3.1 cho Research và Strategy

**Trạng thái bàn giao:** candidate đã công bố để nghiên cứu offline. Hai nhánh live chưa chạy. Reviewer xét workflow này trước khi PO quyết định ngân sách. WF-03 tiếp tục dùng baseline.

| Nhánh | Contract và weights | Dữ liệu để chấm |
|---|---|---|
| H | D3 × Qwen2.5-0.5B | Run 46609768826, attempt 1. Execution COMPLETE, model quality FAIL. Cả tám first return bị từ chối vì citation. |
| A | D3.1 × Qwen2.5-0.5B | 8/8 NOT RUN |
| B | D3.1 × Qwen2.5-7B | 8/8 NOT RUN |

H → A đo thay đổi tổng hợp contract trong hai lượt hosted khác thời điểm. A → B đo thay weights trên cùng tám body digest, seed 42, temperature 0, context 8.192 và 512 output token/call. Engine chạy CPU với giới hạn 2 vCPU và một slot. Hai nhánh dùng chung engine image, client image và wheel lock từ #84. Các ca SC01–08 là regression đã biết. [Candidate và 8 request đã khóa](https://github.com/datnv41001/ac/tree/bd7d10e48b3a2d24e59df90c5297e182cb52e669/docs/evaluation/mi04-d31) · [Bằng chứng H](https://github.com/datnv41001/ac/actions/runs/46609768826) · [Harness lịch sử đúng SHA](https://github.com/datnv41001/ac/tree/f43c34da1e4a1c352eb38397eabd6e59006a11bd/engineering/mi04-live)

### Đường chạy cần review

1. Workflow manual yêu cầu main, repository ID, public standard runner, workflow SHA, input merge SHA, attempt 1 và environment `renderer-qualification`. Quyền từng lượt gắn với ba biến environment `AMC_D31_APPROVED_SHA`, `AMC_D31_APPROVED_RUN_ID` và `AMC_D31_APPROVED_ARM`. Sau approval riêng của PO, người vận hành cho A chạy trước, thu hồi cả ba biến sau guard, đối chiếu seal/cleanup trước khi xét B với bộ quyền riêng. Giữ nguyên kết quả âm, không retry.
2. Trước download, cả A/B phải có ≥13 GiB RAM khả dụng và ≥12 GiB trống ở lab, workspace và Docker. Launcher kiểm đủ SHA-256 trước khi start engine, giữ basename hai shard B, mount read-only và ghi inode cho cleanup. Engine dùng network none; client chỉ chia sẻ namespace loopback của engine. Watchdog #84 tiếp tục giám sát PID, heartbeat, CPU, RAM, disk và thời hạn.
3. Harness kiểm cả manifest D3 lịch sử và 18 blob D3.1 (hai revision HANDOFF khác nhau). Trước call đầu, server ghép template và tokenize cả tám request. Kiểm ChatML nguyên văn, cap và context thực, ghi digest token IDs. Sau mỗi call đối chiếu prompt token thực trong envelope. Sai lệch dừng cấp request. Mỗi nhánh tối đa 20 phút gồm cleanup và seal, 8 call tuần tự, 90 giây/call, tổng 34.893 input reservation và 4.096 output. Cả hai nhánh tối đa 40 runner-minutes, 16 call, 69.786 / 8.192 token, mục tiêu 0 USD.
4. Baseline xác định dùng lại composer lịch sử. Gateway lưu HTTP raw trước khi parse và chỉ settle ledger sau kiểm transport, digest và envelope. Sau response, harness đọc lại archive đã pin và so ticket. Đường nhận kết quả gọi chính `wf03_semantic_d31.accept_reference` với raw do Gateway trả. Chỉ thay cổng đọc DB bằng projection tổng hợp read-only. Quyền này áp dụng cho archive nghiên cứu. Hành vi thu hồi trong workspace đang hoạt động nằm ngoài phép đo. Tên hàm replay không cung cấp usage; usage đến từ HTTP thực và SQLite ledger. Đầu ra được chấm ở ba vị trí riêng: `SCxx.raw`, `matrix[SCxx].validator`, `matrix[SCxx].strategy`.
5. Reviewer khóa điểm raw và assembled theo từng brief trước khi mở nhãn model. Chấm ID, quote, nghĩa của quan hệ, lựa chọn Research hoặc căn cứ HOLD, hành động Marketing cho editor, điều khoản thương mại, KPI và quyền. Ghi riêng raw có nghĩa đúng nhưng bị validator D3 giới hạn (`unsupported_semantic_relation` hoặc `unsupported_method` là tín hiệu cần người chấm đối chiếu). HOLD rỗng hợp contract vẫn cần chấm tính hữu ích. Giữ đủ tám slot, liệt kê ca mất cặp và nguyên nhân. Mọi quyết định promote hoặc chấp nhận nghiệp vụ cần bằng chứng riêng.

### Tái lập offline

Chuẩn bị hai thư mục từ Git blobs, với checkout D3 ở `782f2ed6115a36cbfb7945d70da26f9ab7ba9794` và checkout D3.1 ở `bd7d10e48b3a2d24e59df90c5297e182cb52e669`. Dùng LF hoặc `git -c core.autocrlf=false archive` để giữ nguyên byte lưu trong Git. Thêm bản `HANDOFF.md` nguyên byte ở parent D3 vào thư mục D3.1 dưới tên `.mi04-d3-handoff` (launcher tự thực hiện cho lab). Đặt `AMC_MI04_CANDIDATE` thành thư mục D3, `AMC_MATCHED_CANDIDATE` và `PYTHONPATH` thành thư mục D3.1. Cài dependencies dev của candidate rồi chạy từ checkout harness:

```sh
python -m pytest -q engineering/mi04-live/check_offline.py engineering/mi04-live/check_matched.py
actionlint .github/workflows/mi04-matched.yml
bash -n engineering/mi04-live/launch.sh
```

Với mỗi thư mục scratch trống, chạy `bash engineering/mi04-live/check_weights.sh "$scratch" ok` hoặc `corrupt`. Ca corrupt phải thoát 1 trước mốc ready-to-load. JUnit dùng responder loopback tổng hợp và tokenizer stub. Khả năng tải hai shard thật, template/tokenizer của server, watchdog trên VM, latency, chất lượng Research và chi phí thực chờ phép thử hosted.

Gói review D3.1 giữ SHA-256 `fa075ead825d478a09a64273c3551b7a1131b39e9ffcc707382f803a67b36f0c`. Chỉ số hiện hành: AI-qualified static editorial 4, runtime 0, business-accepted 0. Renderer phase 1 PASS. Restore BLOCKED. Production và Commercial GA NO-GO.
