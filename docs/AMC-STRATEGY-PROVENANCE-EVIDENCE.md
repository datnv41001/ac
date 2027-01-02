# AMC · Bằng chứng truy nguồn: từ bản người nhận về kế hoạch đã duyệt

Mức bằng chứng: L3, tích hợp đã xác minh trong phòng lab trên PostgreSQL lab và mô hình trình diễn đã ghim. Không phải nghiệm thu nghiệp vụ (L4), chưa có người dùng thật, chưa có dữ liệu kinh doanh thật.

## Phạm vi và cách đo

- Cây mã: `main` ngày 11/12/2026, sau khi thêm công cụ kiểm chuỗi; commit ghi ở dòng mới nhất của lưu trữ phần A trong [sổ điều hành](AMC-AUTO-DEV-LEDGER.md). Chuỗi được đo là lần chạy hành trình 13:44 của hạng mục AD-02; bằng chứng ở `$W/evidence/AD-02/run6d-2026-12-11T1344/`.
- Công cụ: `scripts/provenance_chain.py` đọc thư mục bằng chứng và cơ sở dữ liệu lab (chỉ đọc), đối chiếu từng mắt xích bằng id và digest thật, ghi biên nhận ở `$W/evidence/AD-03/chain-receipt.json`. Phần đánh giá của công cụ có 12 phép thử trong bộ mặc định (`tests/test_provenance_chain.py`).
- Bộ mặc định trên cây có công cụ này: 614 đạt, 334 bỏ qua, 43 subtest đạt (374.38 s). Log: `$W/logs/AD-03-default-pytest.log`.
- Chạy lại: `set -a; . "$W/lab/auto.env"; set +a; "$PY" -X utf8 scripts/provenance_chain.py --evidence "$W/evidence/AD-02/run6d-2026-12-11T1344" --out "$W/evidence/AD-03/chain-receipt.json"`. Công cụ trả mã 1 khi có mắt xích lệch.

## Chuỗi đã đo

| Bước | Bản ghi | Giá trị |
|---|---|---|
| 1. Bản người nhận | `client_reviews` | id `5ad329e3-33ba-477f-b81f-fd2d5c333881`, phiên bản 1, digest `daf92d387ed1…`; khối kế hoạch: bản gốc 1, digest `e3c055f3b4de…`, 14 ngày |
| 2. Bản đã QA | `deliverables`, lệnh `c3_qa` | tài liệu `8f114fea-7aa2-4c36-81c7-675d3ac1e858`, revision đã duyệt 3 trên 3 lần lưu, digest `daf92d387ed1…`, trạng thái `shared` |
| 3. Lượt tạo | `workforce_runs`, lệnh `c3_queue` | run `02b96d4a-3b98-44f5-a0ba-16a034dc3c80`, 3 checkpoint, 3 lần gọi mô hình (2301 token vào, 273 ra), trọng số `74a4da8c9fdb…`; manifest `e6792726-b5a0-4a86-a8db-eef1a568f075` digest `dfc4e7b9425c…`; release `cf9078f2aa28…` |
| 4. Kế hoạch đã duyệt | lệnh `campaign_plan`, `campaign_plan_approve`, `c3_commission` | kế hoạch `31df0e82-fce0-4c19-a670-aaae7cc70283`, bản gốc 1, digest `e3c055f3b4de…`, trạng thái duyệt `approved` |

Các id và digest rút gọn ở đây; giá trị đầy đủ nằm trong biên nhận của công cụ.

## Mắt xích đã kiểm và còn thiếu

Kết quả: 13 đã kiểm, 3 thiếu, 0 lệch.

| Mắt xích | Trạng thái | Ghi chú |
|---|---|---|
| Bản người nhận → tài liệu: `deliverable_id` của bản chia sẻ bằng `id` của tài liệu và bằng `deliverable_id` của run | đã kiểm | — |
| Bản người nhận → bản đã QA: digest bản chia sẻ bằng `qa_approved_digest`, bằng digest trong `qa_evidence` và bằng digest tính lại từ tiêu đề và bản xem trước | đã kiểm | — |
| Bản đã QA → quyết định QA: lệnh `c3_qa` nêu đúng tài liệu, run, revision đã duyệt và digest | đã kiểm | — |
| Chữ ký độc lập: quyết định QA chứa chữ ký của cả năm nhóm (ba nhóm nội bộ, hai nhóm cho khách) | đã kiểm | groups signed before the final QA decision |
| Tài liệu → lượt tạo: `workforce_run_id` trong tài liệu bằng `id` của run và bằng `id` trong bằng chứng | đã kiểm | — |
| Lượt tạo → tài liệu: `deliverable_id` của run bằng `id` của tài liệu | đã kiểm | — |
| Lượt tạo → biên nhận xếp việc: lệnh `c3_queue` nêu đúng run, digest manifest, digest release và digest kế hoạch | đã kiểm | — |
| Lượt tạo → kế hoạch: commission trên run nêu đúng `plan_id`, revision và digest của bản đề xuất kế hoạch | đã kiểm | — |
| Kế hoạch → manifest: manifest của commission nằm trong các manifest của bản kế hoạch, cùng digest | đã kiểm | — |
| Kế hoạch đã duyệt: lệnh duyệt nêu đúng `id`, digest, revision và trạng thái `approved` | đã kiểm | — |
| Bản người nhận → kế hoạch: khối `plan` của bản chia sẻ bằng sáu trường công khai của bản kế hoạch, ở cơ sở dữ liệu và trong bằng chứng | đã kiểm | — |
| Biên nhận chia sẻ: lệnh `c3_share` nêu đúng bản chia sẻ, run, tài liệu, revision và digest | đã kiểm | — |
| Lượt tạo gọi mô hình: số checkpoint trên run, trong bằng chứng và số lần gọi kept đều bằng nhau; trọng số bằng trọng số đã ghim | đã kiểm | checkpoints on the run, in the evidence, attempts kept, weights digest |
| Văn bản tới tay khách ← mô hình: không lần được | thiếu | no delivered sentence can be traced to the model when the editor replaced the model's fields |
| Trạng thái run sau khi tài liệu được duyệt và chia sẻ | thiếu | the run keeps awaiting_qa after its document was approved and shared |
| Khách mở được kế hoạch | thiếu | the record names the plan revision; plans are approved by the agency and are not readable by the customer |

## Mắt xích còn thiếu, giải thích

1. **Văn bản tới tay khách không lần về được mô hình.** Bi tập đã thay cả 6 trường do mô hình viết bằng đề xuất tất định của Studio trước khi QA. Chuỗi này chứng minh truy nguồn và bàn giao của một tài liệu, không chứng minh năng lực của mô hình.
2. **Run không phản ánh kết quả.** Tài liệu đã được duyệt và chia sẻ nhưng run vẫn ở `awaiting_qa`. Người lần chuỗi phải đi qua trường của tài liệu, không qua trạng thái run.
3. **Khách không mở được kế hoạch.** Bản chia sẻ nêu id, revision, digest, mục tiêu và thời hạn của kế hoạch, nhưng trang người nhận không có lối mở nội dung kế hoạch. Theo mã, kho kế hoạch chỉ nhận bốn vai trò nội bộ của tenant (owner, admin, editor, viewer ở `app/knowledge_store.py`) nên thành viên có vai trò khác bị từ chối. Mắt xích này công cụ ghi nhận là thiếu cố định; kết luận dựa trên đọc mã và trang đã chụp, chưa có phép thử quyền trong lượt này.
4. **Màn bàn giao nội bộ chưa đủ chuỗi.** Theo mã, khối `provenance` của `GET …/content-handoff` có brief, run, tài liệu, manifest, chữ ký và biên nhận QA, nhưng không có kế hoạch đã duyệt, biên nhận xếp việc và bản người nhận. Reviewer hiện phải dùng công cụ kiểm chuỗi hoặc tra trực tiếp.
5. **Một lần chạy, dữ liệu tổng hợp.** Chỉ một kế hoạch của fixture Hà Nội trên lab; chưa nói được gì về độ ổn định (AD-25) hay ngành khác.

## Thách thức dành cho người phản biện

(1) Toàn bộ bằng chứng do một mô hình, một phiên tạo và tự kiểm; chưa có reviewer độc lập. (2) Model là model trình diễn 0.5B và phần việc của nó đã bị thay hết trước khi bàn giao. (3) Công cụ kiểm chuỗi dùng quyền đọc của danh tính migration trong lab, không phải quyền của một reviewer thật. (4) Hai mắt xích thiếu đầu đo từ dữ liệu thật của lượt chạy; mắt xích "khách mở được kế hoạch" dựa trên đọc mã, chưa có phép thử. Với cả ba mắt xích này, công cụ hiện không thể ghi trạng thái đã kiểm. (5) Chữ ký từng nhóm được kiểm bằng sự có mặt trong quyết định QA, chưa kiểm lại digest tài sản của từng chữ ký ở đây. (6) Bộ PostgreSQL đầy đủ và các kiểm tra nâng cấp chưa chạy lại với lược đồ 27. (7) Chưa có phép thử âm ở cấp SQL cho chính sách chèn khối kế hoạch.

## Đối chiếu bàn giao MS203

Ghi chú ngày 01/01/2027. Giữ nguyên kết quả lịch sử phía trên. Phép thử này dùng tài liệu giả lập, chưa chạy lại với mô hình.

Công cụ đọc `handoff.json` từ kết quả sau khi chia sẻ, rồi kiểm mắt xích `run_state_reflects_result` với hồ sơ đã lưu. Trường `checks` chỉ ra từng điểm cần kiểm. Khi có mâu thuẫn, trạng thái chung là `mismatch` kể cả khi thiếu trường khác. Nếu chỉ thiếu căn cứ, trạng thái là `missing`. Chỉ khi cả bảy trường khớp mới ghi `verified`.

| Trường phản hồi | Nguồn đối chiếu |
|---|---|
| state | Trạng thái bàn giao theo sự kiện đã lưu, mặc định đang chờ nếu chưa có quyết định |
| document.id, run.id | Mã tài liệu và mã lần chạy trong cơ sở dữ liệu |
| sent.review_id, sent.digest | Mã bản chia sẻ và mã băm của bản khách nhận |
| sent.version | Số phiên bản đã gửi |
| sent.revision | Số lần sửa đã duyệt của tài liệu |

Ví dụ, nếu QA từ chối lần đầu, phiên bản gửi số 1 có thể là lần sửa số 2. Sau khi rút lại và gửi bản mới, phiên bản gửi số 2 có thể là lần sửa số 3. Hai số là số nguyên dương và được kiểm riêng. Mã băm giống nhau không thay thế được việc kiểm hai số này. Đây là căn cứ cho lần sửa được duyệt, chưa xác định duy nhất người hoặc thao tác duyệt. Trạng thái lưu của lần chạy vẫn là `awaiting_qa`. Thời điểm hết hạn chưa được truy vấn độc lập khi không có sự kiện.

### Xuất biên nhận

Trong môi trường lab đã được phép, thêm `--summary-only` vào lệnh kiểm chuỗi để chỉ xuất số lượng, tên mắt xích, trạng thái và kết quả kiểm từng trường. Mẫu dưới đây cần cấu hình cơ sở dữ liệu lab như hướng dẫn phía trên.

```sh
python scripts/provenance_chain.py --evidence "$EVIDENCE" --out "$RECEIPT" --summary-only
```

Biên nhận đầy đủ và hồ sơ đầu vào có thể chứa thông tin riêng. Giữ ngoài Git. Mã thoát 1 báo có mâu thuẫn. Mã 0 vẫn có thể còn trường thiếu. Luôn xem số `missing` và từng mắt xích trước khi kết luận. Phép kiểm này không thay đổi quyền hoặc gửi tài liệu. Có thể lùi công cụ về MS202, giữ nguyên bằng chứng và kiểm thủ công ba trường vừa bổ sung.

## Từ kế hoạch đã duyệt tới câu trả lời của khách (AD-39)

Ngày 02/01/2027, mức L3 trong phòng lab, dữ liệu tổng hợp. Hành trình `tests/browser_strategy_chain.py` chạy trên PostgreSQL và Chromium, từ kế hoạch đã duyệt tới lúc khách duyệt bản gửi lần hai, rồi gọi công cụ kiểm chuỗi trên chính cơ sở dữ liệu đó.

Trong các lần chạy này, khách không đọc câu nào do AI viết. Chuỗi cho thấy một kế hoạch đã duyệt đi qua mô hình đã ghim, QA, lần khách trả lại, bản sửa và lần khách duyệt, mỗi hồ sơ nêu đúng hồ sơ kế tiếp.

### Đọc trạng thái nào

Người dùng đọc kết quả của tài liệu: «Đã qua QA, chưa gửi khách», «Đang chờ khách», «Khách trả lại để sửa», «Khách đã duyệt». Danh sách lượt chạy ở Tổng quan và Đội ngũ AI hiện cùng chữ với màn bàn giao. Trước đây hai danh sách này vẫn ghi «Đã chuyển sang QA» sau khi khách đã trả lời.

Trạng thái lưu `awaiting_qa` chỉ cho biết bộ xử lý đã giao xong bản nháp. Trạng thái này được giữ vì bộ xử lý, ràng buộc của migration 005 và màn sửa nội dung đang dùng. Công cụ kiểm chuỗi so kết quả của tài liệu, không so trạng thái lưu. `GET …/workforce/runs` trả `outcome` cạnh `state`.

### Ai làm gì trong lần chạy thử

Mô hình chỉ viết bản nháp. Người biên tập, người ký độc lập, người duyệt của agency và khách đều do kịch bản đóng vai. Mỗi bước trong `steps.json` ghi ai làm. Kịch bản thay những trường hệ thống không cho ký và giữ các trường còn lại. `draft-fields.json` ghi từng trường do ai viết, giữ hay thay và lý do. Kết quả này không đo công sức hay chất lượng biên tập.

### Kết quả

| Lần chạy | Mã nguồn | Đã kiểm | Thiếu | Lệch | Theo thiết kế | Trường mô hình viết, được giữ |
|---|---|---|---|---|---|---|
| Máy giả `tests/fixture_model.py` | 656d9245 | 15 | 3 | 0 | 1 | 7 viết, 0 giữ |
| Mô hình đã ghim, lần 1 | a7d42585 | 17 | 1 | 0 | 1 | 7 viết, 1 giữ |
| Mô hình đã ghim, lần 2 | a7d42585 | Dừng ở màn khách, chưa kiểm chuỗi | | | | 7 viết, 1 giữ |
| Mô hình đã ghim, lần 3 | 7c33e538 | 17 | 1 | 0 | 1 | 7 viết, 1 giữ |

Lần 2 dừng vì phép thử tìm một khối chữ, trong khi màn khách còn hiện phần thay đổi so với bản trước. Sản phẩm và mô hình không lỗi. Lần 3 đi hết chuỗi và có biên nhận, nhưng pytest ghi thêm một lỗi khi tắt máy chủ thử vì một kết nối trình duyệt bị ngắt. Máy chủ thử đã được sửa ở 656d9245 và kiểm lại với máy giả. Ba lần gửi cùng yêu cầu và nhận cùng kết quả ở cả ba vai. Các lần này chạy trước khi ghép thay đổi về thứ tự trường của AD-51.

Với máy giả, hai mắt xích về mô hình đã ghim cũng thiếu, đúng như phải có. Mắt xích còn thiếu ở mọi lần chạy là `delivered_text_traced_to_model`.

Với mô hình đã ghim, trường được giữ duy nhất là kênh, một chữ «web» đã có trong phạm vi được duyệt. Sáu trường bị thay vì không có căn cứ (năm trường) hoặc chỉ lặp lại tên sản phẩm (một trường). Mỗi lần chạy gọi mô hình bốn lượt: ba lượt viết bản nháp, một lượt gửi lại yêu cầu cũ đã biết kết quả.

| Mắt xích mới hoặc đổi cách đo | Kiểm gì |
|---|---|
| `provenance_names_the_three_links` | Kế hoạch đã duyệt, biên nhận xếp việc và bản khách nhận trong khối nguồn gốc khớp hồ sơ đã lưu |
| `customer_answer_reaches_the_agency` | Câu trả lời agency đọc được khớp mục khách đã ghi cho đúng phiên bản |
| `model_server_is_the_pinned_one` | Bản dựng, mã ảnh container, mã băm trọng số đọc trong container và một yêu cầu cũ trả đúng kết quả đã lưu |
| `delivered_text_traced_to_model` | Số đoạn do mô hình tự viết có trong bản khách nhận. Chữ chép từ brief hoặc trùng đề xuất của Studio không tính |
| `customer_can_open_plan` | `by_design` khi khách mở được bản gửi, thấy đúng sáu trường công khai và địa chỉ kế hoạch trả 404 với khách, 200 với agency |

### Giới hạn

1. Bản khách nhận do Studio soạn từ dữ kiện đã duyệt, không lấy chữ từ bản nháp của mô hình. Vì vậy `delivered_text_traced_to_model` vẫn là `missing`. Chuỗi chứng minh nguồn gốc và bàn giao, không chứng minh mô hình viết được nội dung cho khách.
2. Một kế hoạch, một ngành, một thị trường. Chưa có người dùng thật.
