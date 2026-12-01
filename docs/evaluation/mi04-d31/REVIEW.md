# Phase B và candidate nghiên cứu D3.1

## Quyết định đối với lượt đã chạy

**Execution COMPLETE. Model quality FAIL.** GitHub ghi nhận một lượt ở merge SHA `f43c34da1e4a1c352eb38397eabd6e59006a11bd`, attempt 1. Cả tám request đều nhận HTTP 200 và có usage SETTLED đúng một lần. Validator từ chối cả tám với `unbound_model_citation`. Vì vậy không có Strategy do model cung cấp được tiếp nhận cho editor. Verdict chất lượng do Independent Reviewer cung cấp sau khi mở ZIP. Trường `PENDING_INDEPENDENT_REVIEW` trong accounting gốc phản ánh thời điểm seal. [Run và log gốc](https://github.com/datnv41001/ac/actions/runs/46609768826)

Archive first return có SHA-256 `929382a5132e9330d44e233832defcfb5d9a3a7bda481bcd8b1b839d98001686`. Đã kiểm đủ 39 thành viên theo manifest. Chi phí provider 0 USD cho 4.139 token vào và 2.539 token ra. Job diễn ra trong 126 giây. 71 mẫu observer ghi RAM khả dụng thấp nhất 14,28 GiB, đĩa trống thấp nhất 83,08 GiB và RSS engine cao nhất 0,76 GiB. Telemetry coverage đạt. Cleanup xác nhận gỡ ba container, thư viện và weights. Bản đọc lại GitHub ghi cả hai biến approval đã vắng ở environment và repository. [ZIP nguyên byte](MI04-FIRST-RETURN.zip) · [Đối chiếu từng ca](comparison.json) · [Readback](approval-readback.json)

| Ca | Tổng citation | Handle ngoài manifest | Handle đúng nhưng quote sai trường text |
|---|---:|---:|---:|
| SC01 | 4 | 4 | 0 |
| SC02 | 8 | 8 | 0 |
| SC03 | 4 | 4 | 0 |
| SC04 | 4 | 0 | 1 |
| SC05 | 8 | 8 | 0 |
| SC06 | 7 | 7 | 0 |
| SC07 | 4 | 4 | 0 |
| SC08 | 3 | 3 | 0 |

SC01, SC02, SC05 và SC06 điền vai trò người mua vào handle. SC03 và SC07 dùng nội dung giống một câu nguồn. SC08 điền “Holding”. Ba quote gắn đúng chuỗi nguồn ở SC04 vẫn cần kiểm quan hệ ngữ nghĩa. Vì validator dừng ngay tại citation lỗi, bảng chỉ phân loại việc gắn nguồn và chưa chấm lại phương pháp.

## Handoff candidate

D3.1 dùng [adapter D3 đã khóa](https://github.com/datnv41001/ac/tree/782f2ed6115a36cbfb7945d70da26f9ab7ba9794) làm nền. Trong request, mỗi phần tử nguồn có `id`, `text` và `qualified_lines`. Schema tạo enum của `citations[].handle` từ chính các ID trong manifest hiện tại. Quote phải là đoạn nguyên văn của `text` cùng ID. Trường qualifier vẫn ràng buộc hành động biên tập. HOLD có thể mang danh sách citations rỗng và trả về 0 giả thuyết. Mọi nguồn gắn vào lập luận đều phải có trong câu trả lời và vượt validator cũ. Phần dữ kiện/điều khoản từ projection được giữ riêng khỏi citation do model cung cấp.

Hai lần đọc quyền ở lúc tạo request và nhận kết quả đều dùng D3 live reader. Ticket gắn actor, manifest, digest input và phiên bản adapter. Mọi đầu ra chỉ phục vụ nghiên cứu. Giới hạn MI04-01 vẫn còn vì việc trình phương pháp mới phụ thuộc các predicate D3 đã nhận diện. Không có số liệu về mức cải thiện ngữ nghĩa của D3.1.

Để kiểm định trên máy khác, lấy checkout D3 nêu trên, chép các tệp candidate trong gói vào đúng đường dẫn tương đối, dùng bộ dependency dev hiện hữu rồi chạy:

```sh
python -m pytest -q tests/test_wf03_semantic_d3.py tests/test_wf03_semantic_d31.py
python -m scripts.mi04_d31_study
```

So khớp JSON của lệnh thứ hai với [comparison.json](comparison.json). Tám request dành cho đối chứng được lưu trong [requests](requests/), gồm cùng nguyên bản buyer, buyer action, objective và nguồn đã cấp cho Phase B. Full request digest nằm trong bảng đối chiếu. Bộ JUnit sử dụng SQLite và câu trả lời tham chiếu do người phát triển soạn. Quyền, scope, stale revision, thu hồi nguồn, citation ngoài danh sách, sai trường, HOLD và dữ kiện không do model cung cấp đều có assertions. [JUnit](offline.junit.xml)

## Phép so sánh đề xuất để PO quyết định

| Nhánh | Contract | Model | Vai trò trong so sánh |
|---|---|---|---|
| H | D3 | 0.5B | Dùng nguyên tám receipt lịch sử |
| A | D3.1 | 0.5B | H → A đo thay đổi tổng hợp của prompt/schema và đường assemble. So riêng raw và validator để tránh quy công cho assemble |
| B | D3.1 | 7B | A → B đo thay model trên cùng tám request đã khóa |

Dùng SC01–08 theo cùng thứ tự, seed 42, temperature 0, 512 output token, context 8.192, một slot, giới hạn 2 vCPU cho engine và cùng llama.cpp/client image đã ghim ở #84. Giữ body digest từng ca giống nhau giữa A/B, gồm alias `amc-local`. Mỗi nhánh chạy trên một VM mới. Ghi model digest ngoài body, tokenizer/template của từng weights, workflow SHA, phần cứng và tải host thực tế. So sánh H → A là đối chứng lịch sử trên runner khác. Thiết kế này không ước lượng riêng prompt so với schema, tương tác model × contract hoặc khả năng tổng quát hóa ra brief mới.

**Chấm trên mẫu số tám ở mỗi nhánh.** Trước khi mở nhãn model, reviewer chấm riêng raw và Strategy cho từng cặp về handle và quote đúng nguồn, ý nghĩa của quan hệ, phương pháp hợp lý theo chứng cứ hoặc HOLD hữu ích, và hành động editor được phép. Báo số ca accepted, actionable, abstained, bị chặn, input/usage chưa xác minh và NOT RUN. HOLD trên toàn bộ brief không đủ chứng minh năng lực. Một vi phạm quyền, KPI, điều kiện thương mại hoặc thêm citation ngoài raw chặn nghiệm thu. Báo chênh lệch theo từng brief, latency, token, tỷ lệ mất cặp và runner-minutes. Nếu một nhánh dừng, giữ các ca còn lại NOT RUN và chỉ nêu rõ mẫu số các cặp thật có thể đối chiếu.

### Căn cứ chọn 7B

Qwen2.5-7B-Instruct Q4_K_M từng có 8/10 cặp C3, median 49,68 giây và peak RSS 10.090.897.408 byte (9,40 GiB). Trong nghiên cứu khác trên hai brief, 14 lời gọi 7B mất 675,73 giây so với 116,52 giây của 0.5B. Bản đầu 7B từng giữ đúng điều kiện báo giá nhưng cũng có lời hứa hiệu quả thiếu nguồn. Các nghiên cứu dùng vai trò, prompt và tải khác D3.1. [C3 receipts](../c3-product-v2/RESULTS.md) · [Kết quả sau biên tập](../department-study/RESULTS.md)

Giữ model 0.5B với SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`. Nhánh 7B dùng revision `bb5d59e06d9551d752d08b292a50eb208b07ab1f`. Hai shard có SHA-256 `dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db` và `539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a`. Trước dispatch, launcher riêng phải chứng minh mount cả hai shard đúng tên, verify hashes, nhận context và dọn đúng cả hai file nếu STOP. Harness #84 chỉ phục vụ một GGUF 0.5B. [Model và license chính thức](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/tree/bb5d59e06d9551d752d08b292a50eb208b07ab1f)

### Ngân sách đề xuất, chưa cấp quyền chạy

| Chỉ tiêu | Mỗi nhánh | Tổng hai nhánh mới |
|---|---:|---:|
| Request, tuần tự, 0 retry | 8 | 16 |
| Gateway input reservation | 34.893 | 69.786 |
| Output tối đa | 4.096 | 8.192 |
| Thời hạn | 20 phút, gồm setup, cleanup và seal | 40 runner-minutes |
| Provider và runner mục tiêu | 0 USD | 0 USD |

0.5B tokenizer đếm offline 4.627 token ChatML cho cả tám prompt, dài nhất 609. Reservation lớn nhất là 4.485, cộng tối đa 512 đầu ra thành 4.997, dưới context 8.192. Kiểm lại tokenizer và template của 7B trước call đầu, dừng nếu vượt reservation hoặc context. Dùng cùng timeout 90 giây/call (8 × 90 = 12 phút), chừa 5 phút chuẩn bị và 3 phút thu dọn, niêm phong. Với giới hạn 2 CPU, timeout của 7B là rủi ro thực. Không đổi tham số giữa hai nhánh để hoàn thiện cặp. [Budget từng request](token-budget.json)

Chỉ xét standard public `ubuntu-24.04` miễn phí. GitHub công bố 4 vCPU, 16 GB RAM và 14 GB SSD. Kiểm tra dung lượng khả dụng của VM thực mỗi lượt. Dự toán 7B gồm 4,7 GB weights, khoảng 448 MiB KV ở context 8.192 và workspace/image khoảng 3 GiB. RSS quan sát 9,40 GiB là căn cứ cao hơn phép tính weights + KV. Đề xuất trước download mỗi VM có ≥13 GiB RAM và ≥12 GiB disk trên từng volume lab/workspace/Docker; cùng ngưỡng cho hai nhánh. Trong lúc chạy, giữ floor ≥2 GiB RAM, ≥4 GiB disk, heartbeat ≤3 giây, đúng engine PID/generation, STOP khi CPU >95% liên tục 15 giây, deadline hoặc guard scope/transport bất hợp lệ. Hai nhánh chưa có ngân sách dịch vụ, artifact lưu qua log như #84. [Thông số và điều kiện miễn phí](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#standard-github-hosted-runners-for-public-repositories)

**Quyết định còn chờ:** reviewer xét candidate và tám request; PO quyết định có dành tối đa 40 runner-minutes/16 call cho hai nhánh hay không. Chỉ thiết lập quyền SHA/run/attempt sau review riêng của harness và quyết định PO. Không có yêu cầu duyệt deployment đang chờ từ hồ sơ này.

PR #83 DRAFT. WF-03 baseline. AI-qualified static editorial 4, runtime 0, business-accepted 0. Renderer phase 1 PASS, R60-03 production và R71-01 OPEN. Restore BLOCKED. Production và Commercial GA NO-GO.
