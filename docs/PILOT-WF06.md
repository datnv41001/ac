# WF-06 · Chuẩn bị một lần đánh giá nghiệp vụ

**MS193 · AD-32 · Trong lab.** Chưa có lệnh công việc cho H801. Mẫu này dùng để chuẩn bị và diễn tập với dữ liệu giả. Không nhập hồ sơ khách hàng, danh tính, đơn giá nội bộ hoặc khóa vào Git. Xem [lộ trình](AMC-ROADMAP.md) và [phần K](AMC-MASTER-INSTRUCTIONS.md#k-kiểm-thử-đánh-giá-ai-và-nghiệm-thu).

## Kiểm kê

| Tài liệu xác minh được | Công dụng và phần chưa xác nhận |
|---|---|
| [Phiếu chấm 10 mục](evaluation/guide-qualification/quality/RUBRIC.md) và [quy trình người đánh giá](evaluation/guide-qualification/quality/PRACTITIONER.md) | Chấm đúng phiên bản Guide. Cần người đánh giá được chỉ định, thiết bị và quan sát thực tế. |
| [Bảng chi phí 06](evaluation/mi-sprint01/cost/06-CHI-PHI.xlsx), [ca tính mẫu](evaluation/mi-sprint01/cost/cost-tests.json), [manifest](evaluation/mi-sprint01/SPRINT-MANIFEST.json) | Có mẫu trống, chưa xác nhận bằng Excel desktop hoặc đơn giá thực tế. |
| [Bộ 00–05 của WF-03](evaluation/mi-sprint01/r1/00-KE-HOACH.md) | Tài liệu rà soát WF-03. Chưa xác minh được bộ 00–05 riêng đã duyệt cho H801 trong cây tài liệu. |
| [Phiếu đối chứng C3](../tests/evaluation/c3/pilot-form.json) | Mẫu giả lập có mốc thời gian và chi phí. Cần liên kết với lần dùng cụ thể của WF-06. |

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
