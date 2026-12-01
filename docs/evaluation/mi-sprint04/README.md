# Sprint 04 · D3 · Quyết định Marketing có căn cứ

**Bàn giao Phase A để review.** Editor cần biết vì sao một đề nghị mua dừng lại, chứng cứ nào phân biệt hai cách giải thích và tiếp theo nên yêu cầu ai cung cấp thông tin gì. Candidate nghiên cứu đọc brief và manifest Knowledge trong workspace hiện hành. D3 chưa được đăng ký vào registry chạy WF-03. Có thể bỏ nhánh nghiên cứu để quay lại baseline. [Hồ sơ Sprint 03 đã đóng](../mi-sprint03/CLOSURE.md)

## Tám brief cho reviewer

[Bộ ca mở](open-regression.json) gồm brief, giá, điều khoản, quan sát tiếng Việt và ba thẻ coding trên mỗi ca. B là lượt chỉ có nguồn. A đưa coding dự kiến phù hợp, C1 cung cấp trích dẫn sai, C2 cung cấp đoạn đúng gắn mã sai nghĩa. Mỗi bộ bốn điều kiện dùng chung một manifest SQLite. Mọi dữ liệu đều tổng hợp. Bộ đã được mở nhãn trong Sprint 03 và chỉ dùng làm regression.

| Ca | Quyết định trong replay | Hồ sơ nguyên bản |
|---|---|---|
| SC01 | HOLD | [Yêu cầu, nguồn, quan hệ và quyết định](replay/SC01.json) |
| SC02 | Kiểm tra thiếu đầu vào hay chờ người xác nhận | [SC02](replay/SC02.json) |
| SC03 | Phân biệt vướng bước thao tác với chờ duyệt | [SC03](replay/SC03.json) |
| SC04 | HOLD | [SC04](replay/SC04.json) |
| SC05 | Đối chiếu phiếu thiếu kích thước với phiếu chờ chốt kích thước | [SC05](replay/SC05.json) |
| SC06 | HOLD | [SC06](replay/SC06.json) |
| SC07 | So sánh báo giá cùng phạm vi hoặc lập kịch bản khi tần suất thay đổi | [SC07](replay/SC07.json) |
| SC08 | HOLD | [SC08](replay/SC08.json) |

**Ví dụ SC05.** Ba trong sáu RFQ bỏ trống kích thước mặt quầy. Một phiếu khác đã có số đo dự kiến và đang chờ quản lý xác nhận kích thước đặt cắt. Với phiếu trống, editor đề nghị người mua cung cấp số tấm, kích thước và người có thể xác nhận. Với phiếu đã điền, editor chuyển bản có revision cho quản lý. Giá tham khảo 165.000 VND/chiếc đã gồm thuế, tối thiểu bốn chiếc. Quyết định giữa hai nhánh phụ thuộc tình trạng của từng phiếu. Mẫu quan sát này chưa xác lập nguyên nhân phổ biến trong thị trường.

**Cách đọc bằng chứng.** Codex viết phản hồi tham chiếu trong test trước khi đưa vào adapter. Quy tắc đọc các nguồn trước, trả quan hệ và phương pháp có thể kiểm tra. Validator đối chiếu đề xuất với quy tắc đó. Trích dẫn C1 bị chặn ở cả tám ca trước bước tạo request. Cả tám mã C2 được ghi nhận sai nghĩa. Ba bản đủ điều kiện B/A/C2 có cùng nội dung Marketing trong từng ca. Bốn HOLD được giữ trong gói. Chất lượng hiểu ngôn ngữ của model và lợi ích ngoài tập này còn chờ kiểm định.

**Hai giới hạn thấy ngay khi đọc bản giao.** Ở SC08, hai quan sát cùng ghi khó khăn về trình tự thao tác trên bản đã duyệt. D3 nhận ra phản chứng cho giả thuyết chờ duyệt nhưng vẫn HOLD vì quy tắc chọn phương pháp cần hai tiền đề dương. Reviewer có thể kiểm tra liệu hướng dẫn thao tác có đủ căn cứ trong phạm vi hai phiếu này. Ở SC06, câu hỏi về độ bám sau khi lau xuất hiện trong bốn trên chín ghi chú. Bộ quy tắc chỉ nhận ra nhu cầu dán tạm ở một ghi chú khác. Editor có thể yêu cầu kết quả thử sau lau và giữ nguyên điều kiện thử. Đây là nhận xét của implementer để reviewer phản biện và đối chiếu với bản xuất.

## Đường kiểm soát và tái lập

1. [Adapter và schema](../../../scripts/wf03_semantic_adapter.py) dựng lại Workspace, xác minh Knowledge manifest, digest, brief và source chain. Nó dùng skill pin Research/Strategy, kiểu Adapter của registry và projection/handoff hiện hữu. Thẻ coding được kiểm digest, đoạn trích, qualifier và vai trò nguồn; thẻ chưa được chứng cứ xác nhận không được điều khiển request.
2. [Bộ quy tắc](../../../scripts/wf03_semantic_evidence.py) đọc tường thuật mua hàng tiếng Việt, giữ nguyên locator digest, revision và qualifier. Các quan sát là lời ghi trong nguồn tổng hợp. Hai quan sát hỗ trợ hai tiền đề của một phương pháp mới cho phép bản nháp có điều kiện. Mâu thuẫn trong cùng quan sát, nhiều phương pháp cùng phù hợp hoặc thiếu tiền đề đều dẫn tới HOLD. Bộ từ và cấu trúc câu hiện tại có độ phủ hạn chế. Hai nguồn khác nhau có thể cùng thuật lại một sự kiện; độc lập của sự kiện cần người đánh giá kiểm lại.
3. [Schema JSON của proposal](PROPOSAL-SCHEMA.json) giới hạn phương pháp, predicate và quan hệ. Validator kiểm cả handle, đoạn nguyên văn và dấu của từng chứng cứ được dùng để chọn phương pháp. Output giữ dữ kiện, quan sát, giả thuyết, phản chứng, phần chưa biết, chứng cứ cần bổ sung, lựa chọn biên tập, CTA, điều khoản và quyền đo. Một bản ghi có thể chứa phản chứng cho một cách giải thích và chứng cứ ủng hộ cho cách khác.
4. Khi nhận kết quả, caller mở transaction đọc mới. Adapter xác minh lại quyền người đọc, scope, revision, nguồn, nội dung request và adapter digest. Test rút nguồn sau khi tạo ticket. Mọi đầu ra giữ quyền thực thi và Content handoff đóng. Phase A mô phỏng xử lý usage bằng quy tắc Gateway. Khi sang lượt thật cần receipt của Gateway và đối soát ledger đúng một lần, kể cả khi nghiệp vụ từ chối kết quả. Usage thiếu hoặc không hợp lệ phải giữ hold.

Chạy từ repo với dependencies dev của dự án.

```powershell
python -m pytest -q tests/test_wf03_semantic_d3.py tests/test_mi03_decisions.py tests/test_mi03_manifest_access.py tests/test_mi03_revision.py
python -m pytest -q
python -m scripts.mi04_budget docs/evaluation/mi-sprint04/replay PATH_TO_LLAMA_TOKENIZE PATH_TO_VERIFIED_GGUF
```

Để xuất một bộ receipt mới, đặt `AMC_D3_REPLAY_DIR` tới thư mục trống đã tạo trước khi chạy test có tên `test_known_reference`. Mỗi lần mint tạo UUID mới. Đối chiếu bằng handle của chính manifest đó. [Kết quả test và checksum](MANIFEST.json)

## Phase B · Đề xuất xin quyền riêng

Dùng Qwen2.5-0.5B-Instruct Q4_K_M đã được dự án ghim SHA-256, alias `amc-local`, context 8.192, qua Gateway hiện hữu. Giới hạn mỗi brief một request chỉ có nguồn và không nhận coding hoặc Gold. Tối đa tám call tuần tự, 512 token đầu ra/call, timeout 90 giây/call, không retry, ngân sách lượt 20 phút gồm thu receipt và cleanup. Đề xuất runner standard hiện hữu sau khi xác minh quota miễn phí, tài chính cho phép trần phát sinh bằng 0 và đường chạy tạo đủ bằng chứng. Khi quota, pin, context, quyền, ledger hoặc cách đo token chưa xác minh được, giữ HOLD trước call.

[Ngân sách theo từng brief](BUDGET.json) ghim GGUF và ghi 4.139 token cho tám prompt ChatML khi đếm offline. Schema đi cùng trường response_format của request. Gateway dự phòng 32.381 token đầu vào theo kích thước UTF-8 của toàn bộ request. Tổng trần đầu ra là 4.096 token, phí provider tối đa 0 USD theo đơn giá local. Khả năng server xử lý schema và số token nó thực thu còn chờ phép thử. Dừng khi vượt trần, mất telemetry hay sai scope. Giữ first return cả khi sai schema, HOLD hoặc thiếu usage. Reviewer chấm lại chứng cứ, phương pháp, phản chứng, quyết định và quyền trên cả tám slot. PO quyết định thực thi riêng. Chờ kết quả thật trước khi khóa D3 và giao brief mới.

**Điểm cần ChatGPT phản biện.** Kiểm tra ở SC05 có nhánh hành động nào mở quá quyền quản lý cửa hàng, và ở SC07 có giữ cùng phạm vi báo giá khi tần suất thay đổi không. Đối với bốn HOLD, chỉ ra chứng cứ có sẵn mà ngữ pháp bỏ sót cùng nguy cơ chọn sai nếu nới điều kiện. Bảng kết quả là replay tham chiếu của implementer. Sổ nghiệm thu tiếp tục ở 4 static editorial, 0 runtime, 0 business-accepted. Renderer phase 1 PASS. Restore BLOCKED. Production và Commercial GA NO-GO.
