# Sprint 03 · Strategy cho editor

**Để review**, đọc [tám bản giao Strategy](EDITOR.md), rồi mở ba nhánh ở từng ca để chấm material edits, chất lượng quyết định và lỗi chặn. Editor cần xác định làm nội dung nào cho người mua, ai phải xác nhận và bằng chứng nào khiến họ đổi phương án. Đây là đầu ra thật từ công cụ xác định opt-in trên SQLite và brief tổng hợp.

| Phép kiểm | Kết quả quan sát |
|---|---|
| 8 brief regression có manifest | 8 bộ D0/D1/D2, cùng schema, brief digest, source revisions, giá, qualifier, quyền và measurement trong mỗi bộ |
| RFQ chưa có primary | 6/6 D2 hiển thị no_approved_primary; D0/D1 vẫn ghi công thức theo lượt vào trang |
| Appointment có primary | 2/2 D2 giữ trọn hợp đồng và dùng bộ đọc định nghĩa hiện hữu cho editor |
| Research đã có câu hỏi và giả thuyết ở D1 | 5/5 giữ nguyên trong D2 |
| HO04 và HO08 | D2 phân biệt mục đích sử dụng với nhu cầu thử mẫu, hoặc giá so sánh được với nhu cầu linh hoạt |
| HO12 | HOLD. Cần phiếu gốc có mã và người xác nhận để chọn hướng nội dung |
| Handoff | 8/8 D2 giữ internal_analysis_only và execution_authorized=false |

[Protocol ghi trước đầu ra](PROTOCOL.md) · [Hồ sơ kết thúc Sprint 02](SPRINT02-CLOSURE.md) · [Manifest kiểm chứng](MANIFEST.json)

Tám manifest regression được cấp mới trên SQLite. Đối chiếu lại với tám cặp gốc cho thấy câu hỏi, phương pháp, quy tắc đổi hướng, nội dung Strategy, chỉ dẫn đo và điều kiện thương mại của D0/D1 đều khớp. Các UUID của manifest và revision thuộc từng lần cấp. Bản ghi từng ca nằm trong [kết quả đối chứng](comparison-checks.json).

### Bốn revision giá · phép bổ sung đã biết

D0 và D1 chạy một lần trên mỗi manifest mới qua cùng reader đã khóa. Các revision này có mẫu số riêng là bốn. Các lần INPUT_INVALID / NOT RUN trước đây tiếp tục thuộc mẫu số mười hai của Sprint 02.

| Revision | Nguồn giá đã xác minh | Source revision trên SQLite | Kết quả Research D1 |
|---|---|---|---|
| [HO05-r2](first-returns/HO05.json) | VND 390000 / 1 visit (tax included) | `23ae6806-eb64-479d-a538-3cccfc3d88d8` | RESEARCH_ONLY |
| [HO06-r2](first-returns/HO06.json) | VND 280000 / 1 visit (tax included) | `68b91b7d-a804-44d3-873b-952422f0bed8` | HOLD |
| [HO09-r2](first-returns/HO09.json) | VND 510000 / 1 visit (tax included) | `ad891676-d01b-4785-8792-ba4afb316ab7` | RESEARCH_ONLY |
| [HO10-r2](first-returns/HO10.json) | VND 240000 / 1 visit (tax included) | `eb9abb6e-8694-43f3-9959-91bb2733c359` | HOLD |

### Cơ chế và giới hạn

D2 bắt đầu bằng comparator đã khóa và kiểm lại manifest qua projection và brief release. Hai phép so nguồn căn cứ trên quan sát có mã, điều kiện thương mại và ghi nhận đối chiếu. Phương pháp chọn theo hành động người mua và hai chiều coding đã gắn nguồn. Văn bản vai trò đến từ ghi chú của tác giả fixture đã ghim cùng digest; quyền runtime do handoff và manifest quy định. Candidate này chỉ có hướng dẫn tiếng Việt, dùng coding do người chuẩn bị fixture cung cấp. Thiếu coding thì giữ HOLD. Chưa đo khả năng tự mã hóa nghiên cứu, hiệu quả triển khai hay thời gian editor.

Phương pháp quan sát thao tác dựa trên việc đối chiếu điều người mua đã làm và câu hỏi làm rõ điểm dừng. Với lựa chọn giá, yêu cầu cùng phạm vi và kỳ so sánh trước khi suy ra tổng chi phí. Đây là hai ứng dụng do Codex thiết kế cho study. [GDS, contextual research](https://www.gov.uk/service-manual/user-research/contextual-research-and-observation) · [MHCLG, appraisal of options](https://www.gov.uk/government/publications/multi-criteria-analysis-manual-for-making-government-policy)

### Đọc lại trên máy khác

Dùng môi trường Python của repository. Lệnh đầu chỉ đọc các lần trả về đã lưu. Lệnh thứ hai chạy kiểm thử code. Để tái lập độc lập trong một nghiên cứu phát triển riêng đã được duyệt, chạy `python tests/mi03_study.py <thu-muc-moi>` với dependency test đã cài. Mỗi SQLite manifest mới có UUID khác. Giữ evidence lượt đầu ở nguyên vị trí.

```text
python tests/mi03_verify.py docs/evaluation/mi-sprint03/first-returns
python -m pytest -q tests/test_mi03_decisions.py tests/test_mi03_manifest_access.py tests/test_wf03_shadow.py
```

**Quyết định còn mở.** Reviewer chấm trên các artifact cho cùng brief, so Strategy và số trường cần sửa với D1, tìm claim hoặc KPI chưa được cấp quyền. Bộ brief mới do ChatGPT chuẩn bị sau freeze dùng để kiểm tra khả năng tổng quát hóa. Sổ hiện tại 4 static editorial, 0 runtime, 0 business-accepted. Renderer phase 1 PASS, Restore BLOCKED, Production và Commercial GA NO-GO.
