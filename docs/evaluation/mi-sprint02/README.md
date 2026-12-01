# WF-03 Sprint 02 · lựa chọn phương pháp nghiên cứu

**Quyết định chờ ChatGPT:** câu hỏi mới có giúp editor biết nên hướng dẫn người vận hành hay đề nghị kiểm tra tương thích trước khi hứa với khách? Xem [hai ví dụ shadow có diff thật](SHADOW.md) và [bốn ca hồi quy với nhận xét cũ và mới](archive-regression.json).

## Quyết định đã khóa

[Receipt reviewer](REVIEW-RECEIPT.json) liên kết từng unit với bản r1, digest và sáu điểm đã cấp. Tile 12/12, Delivery 11/12, Counter 11/12, Check 12/12. Cả bốn PASS static editorial. Bản sửa MI01-01 thuộc candidate cho editor đọc; nó giữ nguyên cả điểm Counter-r1 và nguyên văn r1. AI-qualified static editorial **4**, AI-qualified runtime **0**, business-accepted **0**. [PR #80 đã merge](https://github.com/datnv41001/ac/pull/80) · [Rubric](../mi-sprint01/r1/04-CHATGPT-QUALIFICATION.md)

## Counter trước và sau

| Bằng chứng hoặc quyết định | Nội dung |
|---|---|
| S2 · quan sát | Hai trong bốn ghi chú demo tổng hợp nhắc đến việc đổi định dạng nhãn giữa ca. Không có số đo thời gian và chưa biết nguyên nhân. |
| S1 · điều kiện | Máy có thể in mẫu từ tệp văn bản được cung cấp, có cuộn mẫu tại quầy. Demo cần hẹn trước. Khả năng tương thích và thông lượng chưa được bảo đảm. |
| Sprint 01 | Đối chiếu nhu cầu xem bản in với vướng mắc xếp lịch. Điều kiện “cần hẹn” có thật nhưng S2 chưa chứng minh lịch hẹn cản trở quyết định. |
| Sprint 02 | Hỏi người vận hành về lần đổi định dạng gần nhất, đầu vào đã dùng, bước họ dừng và điều gì còn cần xem hoặc thử. Nếu cấu hình đã được xác minh mà người dùng vướng ở trình tự thao tác, editor chuẩn bị walkthrough. Nếu người dùng hiểu thao tác nhưng chưa biết đầu vào có tương thích, chuyển người có thẩm quyền xác minh mẫu và cấu hình. Tín hiệu chưa phân biệt được thì HOLD. |

Candidate dùng tổ hợp **hành động mua trong brief × loại quan sát × loại điều kiện thương mại**. Người chuẩn bị fixture mã hóa span quan sát và điều kiện theo hai trục riêng trước khi chạy. Code kiểm digest của phiếu mã hóa, binding với manifest/brief và trích đoạn thực tế trước khi chọn cách hỏi. Một keyword trong tên sản phẩm hoặc câu hẹn không chọn được phương pháp. Chất lượng mã hóa ngữ nghĩa vẫn cần reviewer kiểm; digest chỉ xác minh nội dung đã khóa. Hiện chỉ có hai họ phương pháp, với wording tiếng Việt và tiếng Anh. Tổ hợp lạ, thiếu mã hóa hoặc căn cứ không khớp trả HOLD.

## Chạy và đọc shadow

Từ thư mục gốc với môi trường phát triển của AMC:

```console
python -m scripts.wf03_shadow_regression --check docs/evaluation/mi-sprint02/archive-regression.json
python -m pytest -q tests/test_wf03_shadow.py tests/test_wf03_decision_candidate.py
```

Để xuất hai ví dụ mới khi chạy test SQLite, đặt `AMC_MI02_SMOKE_DIR` đến một thư mục evidence trống nằm ngoài Git. Mỗi lần dựng fixture tạo revision/ID mới. Hai nhánh trong **cùng** lần dựng phải có cùng ID, digest, quyền và nghĩa vụ nguồn. [JUnit](focused.xml) · [Manifest và kết quả](MANIFEST.json)

**Đường đọc cho editor.** Hàm `compare_manifest` trong [mã shadow](../../../scripts/wf03_shadow.py) nhận workspace đã được xác thực, manifest, digest và brief. D0 gọi trực tiếp composer Studio chuẩn với 0 role replies. D1 dùng cùng cấu trúc và cùng các nhóm Studio, chỉ thay câu hỏi, giả thuyết và phân tích Research. Mỗi claim đi cùng handle, revision/digest nguồn và qualifier. Measurement hiển thị contract còn hiệu lực hoặc trạng thái chưa có primary. Phiếu phân tích không được tạo Content, giao việc hay xuất bản.

**Giới hạn tích hợp.** Hai ca SQLite kiểm khác client trong cùng tenant (404), digest cũ (409), đọc lại sau khi thu hồi nguồn (409), toàn vẹn KPI, HOLD và diff. Shadow hiện chạy trong công cụ nội bộ; editor có thể đọc bản xuất. Trước khi nối UI hoặc luồng handoff thật, phải kiểm trên PostgreSQL việc thu hồi source/mandate hoặc hạ quyền editor chồng lấn với lúc đọc/chuyển giao, cả thứ tự commit trước/sau. Phải dựng lại workspace theo người dùng và scope hiện hành, kiểm revision/digest nguồn, biểu mẫu, quyền nhận và quyết định ngay tại transaction handoff. Chặn nếu dữ liệu đã đổi khi tab còn mở. Hash phiếu mã hóa phải lấy từ commitment thuộc evaluator ở server; giá trị do trình duyệt gửi lên không cấp thẩm quyền. Rollback bằng cách ngừng gọi công cụ shadow.

## Bàn giao holdout cho reviewer

**Code đã đóng băng ở `fb3e06f792ab3c81a204a460c2ce9bdea52766bc`** trước khi nhận bất kỳ brief holdout nào. D0 dùng runtime tại main `c4e09f500a4c7798d88aa3f534ad0687fd50494a`; candidate giữ nguyên cây app/catalog/migrations. Bốn packet RS-01 dùng nguồn lưu trữ, không thỏa schema manifest hiện tại. Hai ca bench-gauge/bin-divider là ví dụ phát triển có manifest hợp lệ. Cả sáu đều loại khỏi holdout.

1. Reviewer/custodian chuẩn bị 12 brief mới, ba bối cảnh mua × bốn, cân bằng có/không primary theo [HOLDOUT và RS-02](../mi-sprint01/HOLDOUT.md). Giữ kín đáp án, arm map và phân bổ. Chốt digest của fixture/gold, card mã hóa, trật tự xem và rubric trước khi tạo đầu ra. Tách người/môi trường giữ khóa khỏi người làm candidate khi có thể. Ghi cả trường hợp không đạt quy tắc đầu vào.
2. Với từng brief tổng hợp, tạo manifest đúng quy trình hiện có, ghim scope, task, revision, nguồn, mục đích dùng và KPI. Card mô tả hành vi quan sát được và điều kiện được ghi trong nguồn, kể cả trường hợp thiếu hoặc mâu thuẫn. Cấm đưa cách giải thích ưu tiên, đáp án hoặc kết quả chấm vào card. Cho cả hai nhánh cùng input và cùng coding đã khóa. Lấy digest cam kết qua kênh evaluator riêng. Giữ lần xuất đầu tiên, cả HOLD, timeout, lỗi và missing.
3. Gọi `compare_manifest` trên cùng manifest. Hàm `reviewer_views` tạo hai bản trái/phải theo thứ tự đã phân công, 6/6 mỗi phía. Chỉ chuyển hai bản này cho người chấm trước khi khóa điểm. Giữ diff và nhãn D0/D1 cho bước mở khóa. Nội dung có thể làm lộ nhánh qua cách viết; ghi nhận nếu reviewer suy ra được.
4. Từng ca ghi số nghĩa vụ giữ/mất/sai; nguồn, quyền, KPI; điểm research 0–2; trường cần sửa kèm span; mục đích và tính hữu ích của quyết định. Báo cả hòa và HOLD có căn cứ. Một ChatGPT reviewer tạo kết quả **exploratory**. RS-02 vẫn giữ hai phiếu độc lập và các gate đã khóa cho thử nghiệm D/A/C riêng. Đến thời điểm bàn giao có **0/12 holdout thực thi**.

Workbook chi phí giữ bản đã kiểm ở Sprint 01. Restore ADR được chấp thuận làm hướng nghiên cứu; thời điểm hiệu lực thu hồi quyền tiếp tục theo contract đang chạy. Restore BLOCKED, R71-01 OPEN. WF-03 giữ baseline, Production và Commercial GA NO-GO.
