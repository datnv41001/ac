# WF-06 · Chuẩn bị một lần đánh giá nghiệp vụ

**MS200 · AD-32 · Trong lab.** Chưa có lệnh công việc cho H801. Mẫu này dùng để chuẩn bị và diễn tập với dữ liệu giả. Không nhập hồ sơ khách hàng, danh tính, đơn giá nội bộ hoặc khóa vào Git. Xem [lộ trình](AMC-ROADMAP.md) và [phần K](AMC-MASTER-INSTRUCTIONS.md#k-kiểm-thử-đánh-giá-ai-và-nghiệm-thu).

## MS200 · Đối chiếu căn cứ của 16 dòng

Mở **Sổ 06** để xem chi phí theo trạng thái và địa chỉ ô của từng bản. Bản 1 dùng G17 và G29, bản 2 dùng G21 và G29, bản 3 dùng G22 và G29 trong ví dụ. Chỉ in địa chỉ ô, không in mã căn cứ riêng tư.

Sổ MS199 chỉ có `terms`, `lines`, `summary` vẫn kiểm được bằng `--require-ledger`. Để kiểm căn cứ, thêm `ledger06.rows` từ nguồn độc lập và dùng `--require-basis`. Công cụ luôn kiểm phần này nếu có. `--workbook-06` bắt buộc đủ `rows`, kể cả khi tổng tiền đã khớp.

- Mỗi địa chỉ G15–G24, G27–G31 và G35 có một `basis_id` riêng. Khi kiểm bảng, từng mã phải trùng chính xác với ô tương ứng. Hai dòng không dùng chung mã, kể cả khác kiểu chữ hoặc khoảng trắng tương đương.
- G15–G24 còn có `rate_vnd` là VND/giờ và `minutes` là bảng từ `evidence_id` đến số phút công. Tổng phút từng dòng phải khớp cột C, đơn giá khớp cột D. Một chứng từ được chia qua nhiều dòng, một dòng có thể chứa nhiều chứng từ. Cộng tích phút và đơn giá theo từng chứng từ trước khi so với 60 lần tiền công. Không làm tròn riêng từng dòng. Dòng trống dùng `{}`. Chứng từ chỉ ghi chờ hoặc toàn số 0 cần đúng một liên kết 0 phút.
- G29 có thêm `receipts` liệt kê đúng một lần từng `evidence_id` phát sinh phí tính toán hoặc nhà cung cấp. Một dòng có thể gộp phí của nhiều bản. Các dòng chi khác và G35 chỉ có `basis_id`, kể cả khi bằng 0.
- Thử đổi mã G35 thành mã G17 để xem lỗi `ledger06.basis`. Khi số phút hoặc tiền công trên chứng từ bị lệch, kiểm lỗi `ledger06.allocation`. Không tự tạo căn cứ còn thiếu. Nếu hai nguồn cùng bị sửa nhất quán, công cụ này không thể xác thực tính thật của chứng từ.

### Chạy ví dụ WF-06 với sổ 06

Chạy từ gốc kho trong Bash với dữ liệu giả. Lệnh đầu tạo ca mẫu. Lệnh thứ hai kiểm sổ JSON. Chỉ chạy lệnh cuối sau khi điền bản sao [mẫu 06](evaluation/mi-sprint01/cost/06-CHI-PHI.xlsx) và lưu ngoài kho.

```bash
python -X utf8 -m scripts.pilot_chain --example-multi --require-basis > ../wf06-200.json
python -X utf8 -m scripts.pilot_chain --require-basis < ../wf06-200.json
python -X utf8 -m scripts.pilot_chain --workbook-06 ../06-demo.xlsx --html < ../wf06-200.json > ../wf06-200.html
```

Với dự toán sửa hoặc kiểm trước bàn giao, thêm cùng cờ `--check-plan` hoặc `--check-handoff` ở cả hai bước tạo và kiểm mẫu. Bản đang chờ kiểm bàn giao chưa tính phí, các bản QA đã giữ vẫn tính phí. Cần ít nhất một dòng phí của bản trước để đối chiếu.

Ngoài ca mẫu, lập `ledger06` độc lập. Khi có trường này hoặc cờ kiểm sổ, công cụ kiểm cả QA. `terms` phải khớp `order.terms`. Trong `lines`, mỗi chứng từ đã ghi ở mọi phiên bản có đúng một dòng gồm `cost_id` (mã chứng từ), `evidence_id`, `parent`, `version`, `work_minutes`, `wait_minutes`, `human_cost_vnd`, `compute_cost_vnd`, `provider_cost_vnd`. Không cộng dự toán. Nếu thiếu, trùng, thừa hoặc sai liên kết hay số liệu, đối chiếu thất bại.

### Điền bản sao cho ca mẫu

Giữ đúng một trang `Chi phí`, toàn bộ nhãn, công thức và `B4 = 90`. Tệp `.xlsx` tối đa 2.000.000 byte. Chỉ nhập các ô dưới đây. Dùng số nguyên không âm tối đa 15 chữ số và mã văn bản dài 1–256 ký tự, không có ký tự ẩn hoặc khoảng trắng ở hai đầu.

| Ô | Cách điền |
|---|---|
| B3, B5, B6 | Mã lệnh và phiên bản dạng `id/order_revision`, trần phút từ 1 đến 90 và trần VND. Ca mẫu dùng `demo-order/1`, `30`, `30000`. |
| C15:D24 | Ghi phút làm thực và VND/giờ trên cả 10 dòng. Ví dụ điền lần lượt `8` và `60000` ở dòng 17, `6` và `50000` ở dòng 21, `12` và `55000` ở dòng 22. Các dòng còn lại điền cả hai ô bằng `0`. |
| E27:E31 | E29 gộp phí tính toán và nhà cung cấp, bằng `2500` trong ca mẫu. Bốn ô khác phải bằng `0`. |
| G15:G24, G27:G31 | Ca mẫu dùng `demo-row-15` ở G15, tương tự theo số dòng cho các ô còn lại, kể cả dòng bằng 0. B15:B24 và B27:B31 có thể để trống. |
| A35:G35 | A35, D35, G35 cần mã tài sản, cơ sở phân bổ và mã chứng từ. Ví dụ dùng `demo-v1`, `khong-phan-bo`, `demo-row-35`. B35 và C35 phải bằng `0`. Giữ nguyên E35 và F35. |

Công cụ bỏ qua kết quả công thức lưu sẵn và tự tính để so với bảy trường của `summary`. Ngoài B3, B5, B6 và E29, ca mẫu có `B7` = 26 phút làm, không tính chờ, `F15_F24` = 24.000 đ tiền công (tổng tích phút × đơn giá giờ chia 60 phải tròn đồng), `B8` = 26.500 đ tiền công cộng E29.

Kết quả mẫu có 3 dòng, QA giữ 14.500 đ, Sales trả 0 đ và bản đã dùng 12.000 đ. Chỉ khi kiểm thêm tệp thành công mới có `workbook_checked: true`. Với lỗi `ledger06.workbook`, kiểm lại mẫu, các dòng bằng 0, mã căn cứ và bảy trường tổng hợp. Việc khớp số liệu không xác minh chứng từ gốc hay cho phép mở pilot.

Số dòng trong `ledger_location` tính từ 1 theo thứ tự sổ JSON. Nếu thiếu hẳn chứng từ, chỉ báo phiên bản. Khi có sai lệch, dừng và ẩn số tiền, không in mã chứng từ. Công thức khác mẫu, công thức dùng chung do trình soạn thảo chuyển đổi, chi phí phân bổ và số thập phân không thuộc phạm vi nhập của MS200. Chỉ dùng bản sao cục bộ có nguồn tin cậy. Không mở dữ liệu thật.

## MS198 · Khi QA giữ bản sửa lần nữa

Bản 1 thiếu điều kiện ở tiêu đề. Bản 2 sửa tiêu đề nhưng QA giữ vì lời kêu gọi hành động chưa đúng. Bản 3 sửa nốt lỗi đó. Hai lần giữ đã tốn 14 phút và 14.500 đ. Bản 3 dự toán 12 phút và 12.000 đ. Chỉ sau khi xác nhận dùng và ghi phí, tổng thực tế mô phỏng mới là 26 phút và 26.500 đ.

Trong Bash, tạo rồi kiểm từng thời điểm độc lập. Thêm `--html` vào lệnh bên phải để đọc báo cáo thay cho JSON.

```bash
python -X utf8 -m scripts.pilot_chain --example-multi --check-plan | python -X utf8 -m scripts.pilot_chain --check-plan
python -X utf8 -m scripts.pilot_chain --example-multi --check-handoff | python -X utf8 -m scripts.pilot_chain --check-handoff
python -X utf8 -m scripts.pilot_chain --example-multi --require-qa | python -X utf8 -m scripts.pilot_chain --require-qa
```

- Nếu tiếp tục giữ, `recheck.decision` là `hold`. Mỗi lỗi cũ cần bằng chứng mới, với `verified` nếu đã sửa hoặc `pending` kèm `carry_to` trỏ tới số lỗi trên phiếu kế (từ 1). Hai lỗi không được dùng chung một đích. Giữ nguyên mã lỗi, trường, nguồn, trích đoạn, nội dung quan sát và yêu cầu. Đoạn sai phải còn ở cả hai bản, đoạn yêu cầu chưa có.
- Khi đó cả dòng phí và lệnh sửa mới trỏ tới `recheck.id`. Lệnh thêm `recheck_digest` tính trên toàn biên nhận. Chỉ lập dự toán nếu chuỗi đầy đủ và đủ hạn mức. Không cộng dự toán vào phí đã ghi.
- Khi QA duyệt, các phiếu bị giữ cùng ghi nhận số bản giải quyết trong báo cáo. Các bản tiếp theo trong cùng lệnh phải giữ đoạn đã xác minh, kể cả sau khi Sales trả. Nếu lỗi quay lại, dừng đối chiếu với mã `regression`. Đây là so khớp văn bản, việc đổi cách diễn đạt cần QA đánh giá lại.

## MS197 · Từ lỗi QA đến bản sửa trước Sales

Dùng Python trong môi trường phát triển. Chạy từ gốc checkout bằng Bash hoặc cmd.exe. Mẫu hoàn toàn mô phỏng, lưu bên ngoài Git.

```sh
python -X utf8 -m scripts.pilot_chain --example-repair --check-plan > ../du-toan-sua.json
python -X utf8 -m scripts.pilot_chain --check-plan < ../du-toan-sua.json
python -X utf8 -m scripts.pilot_chain --example-repair --check-handoff > ../ban-sua.json
python -X utf8 -m scripts.pilot_chain --check-handoff --html < ../ban-sua.json > ../duyet-lai.html
python -X utf8 -m scripts.pilot_chain --example-repair --require-qa > ../da-dung.json
python -X utf8 -m scripts.pilot_chain --require-qa < ../da-dung.json
```

**Kết quả mẫu.** QA giữ bản 1 vì tiêu đề thiếu điều kiện sử dụng. Chi phí đã ghi là 8 phút và 8.500 đ. Chưa có bàn giao, phản hồi hay xác nhận dùng của Sales ở bản 1. Bản 2 bổ sung cụm “khi bàn giao ca”. Mở dòng **Sửa lỗi bản 1 → 2** trong báo cáo để xem từng lỗi. Đổi `recheck.resolutions[0].decision` của bản 2 thành `pending` để thử trường hợp bị giữ.

| Bước | Bằng chứng cần kiểm |
|---|---|
| Giữ bản | Giữ nguyên `qa_form` có quyết định `hold` hoặc `revise` và danh sách `findings` theo thứ tự ban đầu. Mỗi lỗi ghi trường cần sửa, trích đoạn cũ trong `observed` và đoạn cần có trong `expected`. Dòng phí trỏ vào phiếu này. Bản bị giữ không có `handoff`, `sales` hay `use`. |
| Cấp lại | Sau ghi phí, người duyệt nghiệp vụ của lệnh công việc ghi `repair_order` với quyết định `authorize_repair`, đúng bản cũ, mã phiếu cha, mã băm toàn phiếu và số bản tiếp theo. Dự toán và biên nhận Studio mới cùng trỏ tới lệnh sửa. |
| Kiểm bản sửa | Chấm lại 10 mục. QA độc lập với người tạo ghi `recheck` sau khi khóa phiếu mới, trước hạn và trước bàn giao. Biên nhận gắn mã lệnh sửa, mã băm lệnh sửa, mã băm phiếu mới và đúng phiên bản. Mỗi dòng `resolutions` trỏ tới số thứ tự lỗi trên phiếu cũ (từ 1), đúng trường và mã bằng chứng riêng. |
| Bàn giao | Chỉ khi toàn bộ lỗi được xác minh, bản sửa đạt QA, còn trong hạn mức, quyết định duyệt lại là `approved` và `handoff_ready=true`. Lúc hậu kiểm, `handoff.parent` phải trỏ vào `recheck.id`. Bản QA giữ vẫn có quyết định và chi phí gốc. |

Mỗi lệnh và biên nhận có mã riêng, mốc có múi giờ và phiên bản đầy đủ. [Hàm tạo mã băm](../scripts/pilot_repair.py) dùng SHA-256 trên JSON UTF-8 sắp khóa, không khoảng trắng phân cách. Mã băm để đối chiếu dữ liệu, không xác thực người ký. Khi kiểm trích đoạn, công cụ chuẩn hóa kiểu chữ và khoảng trắng, kiểm đoạn cũ đã thay bằng đoạn mới trong chính trường đã sửa. Chỉ đổi nhật ký, trường khác hay siêu dữ liệu ẩn không đủ căn cứ.

**Điều kiện dừng.** Mã 0 ở bước dự toán sửa cùng `repair_plan_ready=true` chỉ cho biết dự toán phù hợp. Lúc đó `qa_passed=false`. Cần kiểm riêng bằng `--check-handoff` trước Sales. Lỗi nguồn, lộ dữ liệu, thao tác không an toàn hay thiếu nghĩa vụ bắt buộc không được xử lý bằng lệnh sửa thông thường. Bản đã gửi Sales khi QA chưa đạt không thể hợp thức hóa hồi tố. MS197 kiểm từng cặp giữ và sửa liền nhau. Nếu bản sửa vẫn còn lỗi, tiếp tục giữ và lưu đủ hồ sơ. Đây là công cụ kiểm ngoại tuyến. Chưa có quyết định mở thử nghiệm H801 hoặc thay đổi quyền giao dịch.

## MS196 · Kiểm QA trước bàn giao Sales

Công cụ ngoại tuyến chỉ kiểm ca mô phỏng. Chạy bằng Bash hoặc cmd.exe từ gốc checkout trong môi trường phát triển. Lưu phiếu bên ngoài Git.

```sh
python -X utf8 -m scripts.pilot_chain --example --check-handoff > ../truoc-sales.json
python -X utf8 -m scripts.pilot_chain --check-handoff < ../truoc-sales.json
python -X utf8 -m scripts.pilot_chain --check-handoff --html < ../truoc-sales.json > ../qa.html
python -X utf8 -m scripts.pilot_chain --example --require-qa > ../sau-sales.json
python -X utf8 -m scripts.pilot_chain --require-qa < ../sau-sales.json
```

**Trước bàn giao** dùng `--check-handoff`. Chỉ khi mã thoát bằng 0 và `handoff_ready=true` thì bản cuối đủ điều kiện mô phỏng. Kết quả này chưa ghi nhận Sales đã dùng. Các bản trước đều phải có quyết định trả sửa. Bản cuối chỉ gồm `guide`, `estimate`, `qa`, `qa_form`. Chưa tính chi phí dự toán vào thực ghi. Trường `complete` vẫn là `false` và số phút tiết kiệm vẫn trống.

**Hậu kiểm** dùng `--require-qa` cho phiếu đã dùng. Để kiểm lịch sử khi lập dự toán mới sau trả sửa, dùng thêm `--check-plan` khi đã có bản trả. Phiếu có bất kỳ `qa_form` nào tự bật kiểm đủ mọi bản, lệnh và hai nguồn. Phiếu MS194–195 cũ chỉ phục vụ kiểm lịch sử, không cấp kết quả đủ điều kiện bàn giao. Bàn giao mới trỏ `handoff.parent` vào mã phiếu QA, phiếu QA trỏ `parent` vào biên nhận duyệt Studio của đúng bản.

### Cách đọc 10 mục

Dùng [phiếu gốc](evaluation/guide-qualification/quality/RUBRIC.md) và [quy trình đánh giá](evaluation/guide-qualification/quality/PRACTITIONER.md). Mỗi `qa_form` mang mã riêng, `rubric=WF-06/10/v1`, phiên bản đầy đủ, thiết bị, ngôn ngữ, người duyệt độc lập khớp biên nhận, quyết định và lý do. Trong mẫu `criteria` có tám khóa theo thứ tự sau.

| Mục | Nội dung |
|---|---|
| 1–2 | `context` hoàn cảnh và mục đích, `sequence` trình tự và định dạng |
| 3–4 | `accuracy` căn cứ P1, `qualifiers` điều kiện áp dụng |
| 5–6 | `audience` đúng đối tượng, `cta` hành động tiếp theo |
| 7–8 | `display` hiển thị trên thiết bị, `traceability` truy nguồn |
| 9 | `edits` đối chiếu bản trước với bản đã duyệt. Ghi trường, loại, lý do, số bản của từng sửa. Đếm riêng lần sửa, trường và lần lưu. |
| 10 | `started_at`, `minutes`, `reader`, `decision`, `reason` ghi công soạn, QA, chờ và quyết định. Khi có quan sát, ghi riêng thời gian đọc, làm và kết quả. |

Mỗi mục 1–8 có mã căn cứ riêng và lý do. Hai cột QA và người đọc nhận điểm nguyên 0, 1, 2 hoặc `null` khi chưa quan sát. Mặc định chưa quan sát người đọc. Khi có lượt đọc, ghi sau duyệt Studio và trước khi khóa phiếu. Lỗi thực hiện của người đọc được báo riêng. Với phép kiểm lab này, điểm QA 0 hoặc chưa quan sát giữ lại bản để xem xét. Không cộng điểm. Chỉ `approved` mới qua, còn `hold`, `revise`, `rejected` đều giữ lại.

**Lỗi chặn** trong `findings` có mã `fact`, `steps`, `qualifier`, `cta`, `source`, `disclosure` hoặc `unsafe`. Mỗi lỗi ghi `field`, `source`, `excerpt`, `expected`, `observed`, `verifier`. Một lỗi là đủ chặn dù tám điểm QA đều đạt 2. Phải xác nhận cả nguồn, CTA và từng nghĩa vụ theo bản duyệt. Đổi `decision` của bản cuối thành `hold` để thử. Báo cáo giữ số đã ghi khi phát hiện lỗi nghiệp vụ, không công nhận tiết kiệm khi QA chưa đạt. Phiếu sai cấu trúc hoặc sai bằng chứng ẩn toàn bộ tổng. Mã 1 khi bị chặn, 2 khi đầu vào không đọc được.

Kết quả chỉ đối chiếu bản ghi cung cấp. Chưa xác thực chữ ký, sự đầy đủ của nguồn gốc hoặc bản nháp đầu nếu chỉ có mã băm. Công cụ không gửi dữ liệu, không khóa API Sales thật và không cấp lệnh H801.

## MS195 · Kiểm lệnh và hạn mức từng lần sửa

Dùng Python trong môi trường phát triển. Chạy từ gốc checkout bằng Bash hoặc cmd.exe. Lưu dữ liệu ngoài Git. Các quyết định và số liệu trong mẫu hoàn toàn giả lập.

```sh
python -X utf8 -m scripts.pilot_chain --example --check-plan > ../ke-hoach.json
python -X utf8 -m scripts.pilot_chain --check-plan < ../ke-hoach.json
python -X utf8 -m scripts.pilot_chain --example --require-order > ../ket-thuc.json
python -X utf8 -m scripts.pilot_chain --require-order --html < ../ket-thuc.json > ../ket-thuc.html
```

**Trước khi làm** dùng `--check-plan`. Phiếu có `plan` và danh sách `editions` rỗng hoặc chỉ chứa các bản đã trả sửa và ghi chi phí. Công cụ so dự toán với số dư, giữ riêng chi phí đã ghi và để trống số phút tiết kiệm. Khi Sales đã xác nhận dùng, không nhận kế hoạch mới. Trong mẫu, sau bản đầu còn 22 phút và 21.500 đ. Đổi hai số của `plan` thành 23 phút và 22.000 đ để thấy vượt 1 phút và 500 đ.

**Sau khi dùng** kiểm bằng `--require-order`. Bỏ `plan`, đưa dự toán của lần đó vào `estimate` của bản tương ứng. Mỗi dòng `costs` cần một mã căn cứ `evidence_id` riêng, kể cả khi không mất tiền. Chi phí cả hai lần là 28.500 đ và 27 phút công. Với trần mô phỏng 30.000 đ và 30 phút, còn 1.500 đ và 3 phút. Phút chờ ghi riêng.

- `order.state` phải là `approved`. `order.terms` gồm toàn bộ trường của `scope`, `workflow`, mã lệnh `id`, số bản lệnh `order_revision`, `run_id`, `document_id`, `order_digest`, hạn `expires_at`, trần `limit_minutes` (1–90 theo [mẫu 06](evaluation/mi-sprint01/cost/cost.mjs)) và `limit_vnd` (số nguyên không âm). Hết một trong hai hạn mức thì dừng cấp việc mới.
- `order.approvals` gồm `project`, `business`, `source` cho chủ dự án, chủ nghiệp vụ và chủ nguồn P1. Mỗi người khác nhau, tách biệt với người tạo, QA và Sales. Mỗi quyết định và dự toán giữ nguyên bản sao `terms`. Khi sửa phạm vi hay trần cần phê duyệt lại.
- Dự toán gắn với người tạo, phiên bản, mã trả lại trước đó hoặc `null` cho lần đầu. Thời điểm dự kiến bắt đầu có múi giờ, sau hoặc cùng lúc duyệt và ghi phí bản trước, trước hạn. Kiểm chuỗi đến dòng chi phí cuối cùng. So theo thời điểm trong phiếu để có thể tái hiện, không dùng đồng hồ máy để cấp quyền.
- Thêm `--require-sources` khi có bản ghi nguồn độc lập. Phải nhận RFQ trước hoặc cùng lúc bắt đầu bản đầu. Khi chưa có Guide, `guides_checked` bằng 0 và chỉ đối chiếu RFQ. Dùng `--html` ở cả hai bước để xem báo cáo.

**Đọc kết quả.** Mã 0 khi đạt phép kiểm, kể cả khi đã dùng vừa đủ trần (`exhausted`). Mã 1 khi dữ liệu sai hoặc vượt giới hạn. Nếu sai bằng chứng, ẩn số liệu. Nếu đủ bằng chứng nhưng vượt, giữ số dư có dấu và chỉ ra vi phạm trong `budget.issues`, kể cả dự toán cũ vượt dù thực ghi thấp. `complete` phản ánh việc đã xác nhận dùng, không biểu thị quyền chi. Mã 2 khi JSON hoặc tham số không hợp lệ. Phiếu MS194 thiếu lệnh chỉ dùng được ở chế độ cũ.

Công cụ chỉ đối chiếu các bản ghi được cung cấp. Không xác thực chữ ký hay phát hiện hồ sơ bị thay đồng bộ, không giữ chỗ ngân sách, không ghi lệnh hoặc cấp quyền cho H801.

## MS194 · Đối chiếu bản hướng dẫn WF-06 từ lúc duyệt đến khi Sales sử dụng

Chỉ dùng dữ liệu mô phỏng. Công cụ chạy ngoại tuyến, không gửi dữ liệu và không ghi quyết định nghiệp vụ.
Một phiếu hợp lệ cho thấy các bản ghi khớp nhau. Kết quả không xác nhận người thật đã dùng tài liệu hay đã nghiệm thu.

### Chạy thử từ thư mục gốc của dự án

Trong `cmd.exe` hoặc Bash, ba lệnh sau tạo phiếu mẫu, kiểm tra phiếu rồi xuất báo cáo để mở bằng trình duyệt.

```sh
python -X utf8 -m scripts.pilot_chain --example > ../wf06.json
python -X utf8 -m scripts.pilot_chain < ../wf06.json
python -X utf8 -m scripts.pilot_chain --html < ../wf06.json > ../wf06.html
```

Bản 1 bị trả lại, mất 8 phút làm, 3 phút chờ và 8.500 đ. Bản 2 đã được dùng, mất 19 phút làm, 2 phút chờ và 20.000 đ.
Cả hai bản tốn **28.500 đ**. So với 35 phút làm thủ công, người làm tiết kiệm **8 phút** (35 − 27). Báo cáo ghi riêng 5 phút chờ.
Tổng gồm 27.000 đ nhân công, 1.500 đ tính toán và 0 đ nhà cung cấp. Số phút tiết kiệm âm nghĩa là tốn thêm thời gian.

### Chuẩn bị một phiếu JSON

- Đặt `workflow` là `WF-06`, `synthetic` là `true`, `manual_minutes` là số nguyên dương và sắp `editions` theo thứ tự gửi, ít nhất một bản.
- `scope` gồm đúng `tenant_id`, `campaign_id`, `case_id`, `source_revision`, `rfq_id`, `rfq_revision`, `rfq_receipt`, `recipient`. Số phiên bản yêu cầu báo giá `rfq_revision` phải là số nguyên dương.
- Mỗi `guide` gồm đúng `run_id`, `document_id`, `order_digest`, `content_digest`, `revision`, `qa_receipt`. Giữ nguyên ba trường đầu qua các lần sửa. Hai mã băm dài 64 ký tự từ 0–9 và a–f. Số nguyên dương `revision` tăng sau mỗi lần sửa.
- Mỗi sự kiện có `id` riêng, `at` có múi giờ và không lùi, `version` gộp đúng các trường và kiểu dữ liệu của `scope` và `guide`, cùng `parent` trỏ tới mã sự kiện trước.
- Theo thứ tự `qa` → `handoff` → `sales`, người duyệt xác nhận `approved` với mã `qa_receipt`, rồi bàn giao cho `recipient`. Người tạo, người duyệt và người nhận phải tách biệt trong toàn bộ phiếu.
- Người nhận ghi quyết định và lý do `reason`. Nếu `returned`, bỏ hẳn `use` và thêm bản sửa. `qa.parent` của bản sửa trỏ đến mã `sales` trả lại. Bản đầu dùng `null`.
- Chỉ bản cuối được `accepted`. Chính người nhận xác nhận `use` với `confirmed` bằng `true`, `evidence_id` riêng và `action` là `counter_guide`, `quote_support` hoặc `product_explanation`.
- Mỗi bản có ít nhất một dòng `costs`, trỏ đến `sales` nếu bị trả lại hoặc `use` nếu đã dùng. Ghi người nhập `recorder` và năm số nguyên không âm `work_minutes`, `wait_minutes`, `human_cost_vnd`, `compute_cost_vnd`, `provider_cost_vnd`.

Khi kiểm tra, mã thoát `0` nghĩa là đủ dữ liệu. Với mã `1`, xem `errors` trong kết quả JSON rồi sửa phiếu. Công cụ ẩn toàn bộ số liệu khi có lỗi.
Mã `2` báo đầu vào không phải một đối tượng JSON hợp lệ hoặc có trường trùng tên. Báo cáo HTML không hiển thị mã định danh nguồn.

### Kiểm chéo với bản ghi nguồn trong lab

Mẫu mặc định chỉ kiểm tính nhất quán nội bộ (`sources_checked=false`). Để kiểm chéo, thêm đối tượng `sources` gồm `guides` (danh sách bản đã duyệt do Studio trả về theo thứ tự gửi) và `sales` (biên nhận nhận RFQ từ bàn Sales). Chạy trong môi trường phát triển đã cài các thư viện ứng dụng.

```sh
python -X utf8 -m scripts.pilot_chain --require-sources < ../wf06-sources.json
```

Khi có `sources`, công cụ luôn kiểm lại nội dung hiển thị, yêu cầu công việc, mã duyệt, chiến dịch, yêu cầu báo giá, người nhận và thời điểm nhận RFQ trước khi bàn giao Guide. Cờ trên buộc phải có cả hai nguồn. Nhận RFQ, chấp nhận Guide và xác nhận dùng là ba sự kiện riêng. Hai nguồn chưa đủ để xác thực độc lập cùng tổ chức, cùng nguồn P1 hay danh tính người ký. Giữ tệp thử ngoài Git. Công cụ không truy vấn máy chủ, không cấp quyền và không gửi dữ liệu.

## Kiểm kê

**MS200 · AD-32.** Đã đối chiếu các tệp trong Git với [phần K](AMC-MASTER-INSTRUCTIONS.md#k-kiểm-thử-đánh-giá-ai-và-nghiệm-thu). H801 vẫn ở trạng thái `WORK_ORDER_PENDING`. Bằng chứng mô phỏng chỉ dùng trong lab, tối đa L3. Production và Commercial GA vẫn NO-GO.

| Mức và việc cần chuẩn bị | Tài liệu hiện có | Ai quyết định và còn thiếu gì |
|---|---|---|
| L4 · Bộ 00–06 | [00](evaluation/mi-sprint01/r1/00-KE-HOACH.md), [01](evaluation/mi-sprint01/r1/01-KIEM-KE.md), [02](evaluation/mi-sprint01/r1/02-NANG-LUC-VA-TAI-SU-DUNG.md), [03](evaluation/mi-sprint01/r1/03-WF03-STUDIO.md), [04](evaluation/mi-sprint01/r1/04-CHATGPT-QUALIFICATION.md) và [05](evaluation/mi-sprint01/r1/05-RESTORE.md) thuộc hồ sơ rà soát WF-03. [Bảng 06](evaluation/mi-sprint01/cost/06-CHI-PHI.xlsx) là mẫu trống. Phiếu bên dưới dành cho đợt mới. | Chưa xác minh được bộ 00–05 riêng đã duyệt cho H801. Chủ nghiệp vụ xác nhận nhu cầu, lô hàng, ca làm và người nhận. Chủ nguồn cấp quyền P1. Cần trình chủ dự án duyệt lệnh, công và tiền theo [XD-03](AMC-DECISION-PACKAGES.md). |
| L4 · Kịch bản đa ngành | [Lộ trình P09–P10](AMC-ROADMAP.md) nêu sản xuất B2B, dịch vụ theo lịch và thuê bao. | Chủ nghiệp vụ từng ngành chọn tình huống, đầu vào và việc Sales cần làm. Chưa có kết quả so sánh cùng loại việc giữa các ngành. |
| L4 · Người dùng, người nghiệm thu và chất lượng | [Phân vai](evaluation/guide-qualification/quality/PRACTITIONER.md), [phiếu chấm 10 mục](evaluation/guide-qualification/quality/RUBRIC.md) và [mẫu lời mời](evaluation/department-study/PILOT-ABCD/INVITATION.md). | Chủ nghiệp vụ chỉ định người dùng và người nghiệm thu. QA độc lập chấm đúng bản, giữ lại mọi lỗi chặn. Cần Sales xác nhận lần dùng và người có thẩm quyền ký nhận cùng phiên bản. |
| L4 · Công và chi phí toàn hành trình | [Phiếu C3](../tests/evaluation/c3/pilot-form.json), [ca tính mẫu](evaluation/mi-sprint01/cost/cost-tests.json), [danh mục tệp](evaluation/mi-sprint01/SPRINT-MANIFEST.json) và [công cụ WF-06](../scripts/pilot_chain.py). | Người quan sát lấy phút thủ công trừ tổng phút làm của mọi lần thử, giữ số âm và ghi chờ riêng. RevOps cần đơn giá đã duyệt, chứng từ kể cả lần sửa, chi phí phân bổ và bản điền lưu bằng Excel thực tế. |
| L5 · Triển khai, hỗ trợ và bảo mật | [Máy chủ thử](SERVER.md), [hỗ trợ trong sandbox](SUPPORT-OPERATIONS.md), [mô hình đe dọa](AMC-THREAT-MODEL-STAGE3.md) và [cổng phát hành](SECURITY_AND_GA_BLOCKERS.md). | Chủ vận hành và bảo mật cần kiểm quyền, xử lý sự cố, tải, lỗi và chi phí kết xuất (R60-03). Chủ dự án quyết định triển khai riêng theo XD-05. |
| L5 · Sao lưu, phục hồi và lùi bản | [Sao lưu mã nguồn](AMC-AUTO-DEV-BACKUP.md), [quyền sau phục hồi](evaluation/bounded-operations/RESTORE.md) và [hướng dẫn quay lui](SERVER.md). | Chủ vận hành cần diễn tập phục hồi dữ liệu độc lập và lùi bản. R71-01 còn mở. Trước khi cho chạy lại phải đối soát cả quyền bị rút từ sau mốc sao lưu tới lúc chuyển hệ thống. |
| L6 · Giấy phép và giá trị thương mại | [Tình trạng giấy phép](../LICENSE-STATUS.md), [báo giá thử](COMMERCIAL-QUOTES.md) và [cách tính hiệu quả](PRODUCT_MISSION.md#chứng-minh-giá-trị-kinh-tế). | Chủ dự án và người phụ trách pháp lý rà quyền phân phối. RevOps so tổng chi phí trên mỗi việc được nhận với cách làm thủ công. Chưa có việc được nhận thì để trống tỷ số. Chủ dự án chọn phương án thương mại và quyết định phát hành riêng. |

Trong khi chờ quyết định, có thể diễn tập bằng dữ liệu giả, kiểm lại liên kết chứng từ và chuẩn bị đối chứng từng ngành. Lưu hồ sơ cá nhân và chứng từ thật ngoài Git trong nơi được cấp quyền.

## Phiếu chuẩn bị 00–06

Dùng một mã phiếu duy nhất. Lưu chứng từ thật ở nơi có quyền truy cập phù hợp. Bảng này là mẫu điền độc lập cho đợt mới. Mỗi mục cần người xác nhận và ngày xác nhận.

| Mục | Người chịu trách nhiệm | Nội dung cần lưu |
|---|---|---|
| 00 · Phạm vi | Chủ nghiệp vụ và chủ dự án | Mã phiếu, ngành, nhu cầu, sản phẩm/lô, ca làm, người dùng, hạn, dữ liệu được phép, trần công và tiền, điều kiện dừng. Thiếu quyết định thì giữ chờ. |
| 01 · Nguồn | Chủ nguồn | Mã nguồn P1, quyền sử dụng, phiên bản, hiệu lực, nội dung được dùng và thông tin cấm công bố. |
| 02 · Đối chứng | Người quan sát | Cùng nhiệm vụ, người có chuyên môn tương đương, thời gian thủ công từ đầu, cách ghi thời gian chờ, số lỗi và cách chấm ẩn danh. |
| 03 · Sản phẩm | Marketing | Mã yêu cầu, phiên bản bản thảo và bản sửa, tác giả, căn cứ từng tuyên bố, thời gian biên tập. |
| 04 · Duyệt | QA độc lập | Phiên bản khớp, 10 mục chấm, lỗi nghiêm trọng, quyết định và bằng chứng. Khi sửa nội dung phải duyệt lại. |
| 05 · Tiếp nhận | Sales và người quan sát | Phiên bản thực dùng, người nhận, hành động, lúc dùng, lý do trả hoặc nhận, thời gian sửa và bằng chứng. Không tự ghi nhận thay người dùng. |
| 06 · Đo lường | RevOps | Phút thủ công và phút làm thực cùng phạm vi, thời gian chờ riêng, tiền nhân công, tính toán và nhà cung cấp tách biệt, số lần chạy lại. Đối chiếu workbook. |

## Kiểm tra nhanh ngoại tuyến

Chạy từ gốc checkout. Dùng JSON UTF-8. Mỗi mã chỉ là bí danh. `source_revision` tham chiếu bản P1. Hai trường phiên bản duyệt và sử dụng phải trùng với phiên bản sản phẩm. Mẫu hoàn toàn giả lập sau kiểm tra cả trường hợp không phát sinh phí nhà cung cấp.

```json
{
  "workflow": "WF-06",
  "source_revision": "demo-P1-v2",
  "artifact_revision": "demo-v3",
  "creator": "demo-editor",
  "reviewer": "demo-qa",
  "recipient": "demo-sales",
  "reviewed_revision": "demo-v3",
  "used_revision": "demo-v3",
  "use_confirmed": true,
  "manual_minutes": 35,
  "work_minutes": 27,
  "human_cost_vnd": 27000,
  "compute_cost_vnd": 1500,
  "provider_cost_vnd": 0
}
```

Với đường dẫn phiếu bên ngoài kho, chạy trên PowerShell bằng `Get-Content -Raw -Encoding UTF8 $file | python -X utf8 scripts/pilot_evidence.py` hoặc trên Bash bằng `python -X utf8 scripts/pilot_evidence.py < "$file"`. Chỉ xuất tên trường thiếu hoặc sai, số phút tiết kiệm và chi phí ba nhóm đã nhập. Phiếu trên cho 8 phút và 28.500 đ. Giữ phút âm khi tốn công hơn. Số liệu thiếu trả `null` cho phép tính liên quan. Không điền 0 cho khoản chưa đo.

Mã thoát 0 khi các trường kiểm tra nhất quán, 1 khi cần bổ sung, 2 khi đầu vào sai định dạng. `complete` chỉ phản ánh trường đã nhập. Công cụ không xác minh danh tính, chữ ký, quyền nguồn, tính thật của chứng từ hay quyết định nghiệp vụ. Không dùng kết quả này để mở pilot, nghiệm thu hoặc phát hành.

## Việc còn lại trước khi mở rộng

- L4 cần người sử dụng và người đánh giá được chỉ định, nguồn P1 được cấp quyền và lần dùng được xác nhận. Lặp lại theo từng ngành và so công, chi phí với cách làm thủ công.
- Với L5–L6, chủ vận hành phải kiểm hỗ trợ, quyền, khả năng triển khai, sao lưu và phục hồi độc lập, lùi bản, tải và chi phí. Chủ dự án xác nhận giấy phép và phương án thương mại hóa theo [cổng phát hành](SECURITY_AND_GA_BLOCKERS.md).
