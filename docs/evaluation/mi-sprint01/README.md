# Sprint 01 · WF-03 Research → Strategy

**Quyết định đang chờ ChatGPT:** editor có thể dựa vào nguồn để chọn việc tiếp theo, giữ đúng điều khoản bán và biết lúc nào phải dừng hay chưa? Ghim baseline ở `1595cb7ec0dcc966b661d70ad0cfcf31261c9ceb`. WF-03 hiện hành vẫn là đối chứng. Candidate chạy theo yêu cầu trong công cụ phát triển.

| Đầu ra để đọc | Nguồn gốc và cách chấm |
|---|---|
| [Bốn bản giao nguyên văn, kèm copy và CTA](r1/03-WF03-STUDIO.md) | Codex biên tập TILE-r1, DELIVERY-r1, COUNTER-r1 và CHECK-r1 trên fixture công khai. [Nguồn S1/S2 theo từng case](r1/inputs-RS01.json) · [Replay lịch sử ở hai nhánh](r1/baseline-RS02.json) |
| [Rubric và phiếu quyết định](r1/04-CHATGPT-QUALIFICATION.md) | Chấm riêng 6 mục trên từng revision, dẫn đoạn và nguồn. Ghi rõ lỗi đủ sức làm thay đổi quyết định của editor và số trường cần sửa. [SHA-256 từng revision](r1/MANIFEST.json) |
| [Kế hoạch đã duyệt](r1/00-KE-HOACH.md) | [Tải toàn bộ gói r1 ban đầu](r1/AMC-AI-LED-REVIEW.zip). SHA-256 của ZIP là `b92faa75d86136741dc93a1c5706b3e796fc0e4e6d9a43ac870ee507196a7f7c`. Các trạng thái và số test trong gói phản ánh thời điểm soạn r1. |
| [Phiếu đọc đầu ra của candidate](DECISIONS.md) | [JSON nguyên văn từ CLI](candidate.json). Từng ca có nguồn, điều khoản, quan sát, hai giả thuyết, bằng chứng phân biệt, điều kiện chuyển hướng và trạng thái measurement. Đây là kết quả thực thi code xác định. Bộ phương pháp phỏng vấn do Codex soạn. |

## Những quyết định cần phản biện

| Brief | Việc editor có thể làm với đầu ra | Chỗ còn cần chấm |
|---|---|---|
| Tile | Phân biệt nhu cầu quy đổi ra thùng với nhu cầu người có quyền duyệt hao hụt. Kiểm hai điều kiện trước khi đặt CTA báo giá. | Con số 60 thùng trước hao hụt nằm ở bản biên tập. Candidate giữ dữ kiện và qualifier đầu vào. Chưa có phép tính mua hàng trong candidate. |
| Delivery | Tách việc người mua khai khung giờ nhận hàng khỏi việc Sales xin xác nhận bằng văn bản của hãng vận chuyển. | Ba yêu cầu giao trước trưa trong sáu RFQ vẫn có thể dẫn tới hai hướng xử lý. Hãy chỉ đoạn nào cho phép editor chọn sửa form hay chuyển sang Sales. |
| Counter | Đối chiếu nhu cầu xem mẫu in với trở ngại xếp lịch hẹn. | Giả thuyết xếp lịch có giá trị đến đâu khi hai trong bốn ghi chú nói về thay định dạng? Nếu khả năng tương thích là câu hỏi phân biệt tốt hơn, ghi finding và span. |
| Check | So sánh việc thử nhãn được phép với việc xác minh host trước trial. | Đánh dấu mọi suy diễn từ câu hỏi về nhãn hỏng thành cam kết đọc tốt hơn. Bằng chứng về tỷ lệ lỗi hoặc doanh số hiện còn thiếu. |

## Chạy lại trên máy khác

Từ thư mục gốc của repository với môi trường Python development của AMC:

```console
python scripts/wf03_review_candidate.py --check docs/evaluation/mi-sprint01/candidate.json
python scripts/wf03_review_candidate.py --output candidate-local.json
python -m pytest -q tests/test_wf03_decision_candidate.py
```

CLI đọc các packet RS-01 theo ID và so lại digest. Nhánh `from_manifest` đọc workspace nội bộ qua cơ chế xác minh projection, chain của claim/source, skill Research và các điều kiện handoff hiện có. Fixture SQLite bao phủ cả trường hợp có primary được duyệt và trường hợp chưa có primary. Việc kế thừa định nghĩa đo không cấp quyền thực thi Content, đặt chỉ tiêu hay xuất bản. Bốn định nghĩa trong archive chỉ dùng đối chiếu. Editor cần thu bằng chứng mới trước khi áp dụng quy tắc đổi hướng. Hai tình huống quan sát là quy tắc biên tập đề xuất cho fixture, chưa có giá trị ước lượng cho thị trường.

**Giới hạn về claim.** Candidate dựng lời dẫn từ nguồn đã ghim và phát hiện thay đổi khi kiểm lại bản xuất. Tính đúng của phát biểu trong chính nguồn vẫn cần người review đối chiếu. Bốn phương pháp tiếng Anh được chọn bằng dấu hiệu trong điều khoản. Hai manifest tiếng Việt thử đường quyền và measurement với một phương pháp phỏng vấn chung. Khả năng nghiên cứu trên brief mới, chất lượng copy tự sinh, thời gian tiết kiệm cho editor và tác động kinh doanh chưa được đo.

## Bằng chứng và công việc độc lập

- [Thiết kế holdout mới](HOLDOUT.md) tách hiệu ứng của code xác định khỏi hiệu ứng của hướng dẫn Research. Holdout chưa khóa và chưa chạy. Kết luận chuyên môn và quyết định AI-qualified cần receipt xét trên đúng revision. Số Business-accepted Marketing Work Units vẫn bằng 0.
- [Mẫu chi phí để trống](cost/06-CHI-PHI.xlsx) tách công sửa của Editor và QA, phân bổ bản đầu và cảnh báo vượt trần. [Kết quả 28 ca](cost/cost-tests.json) · [Mã tạo mẫu và chạy kiểm thử bằng Node với thư viện @oai/artifact-tool](cost/cost.mjs). 63 ô nhập để trống, sáu vùng dùng validation STOP. Đã kiểm công thức bằng artifact-tool và đọc XML sau xuất. Chưa kiểm bằng Excel desktop. Chỉ bản trống được dùng để trao đổi công khai.
- [ADR đề xuất cho Restore Authority](RESTORE-ADR.md) trình cách khóa writer, chứng minh đủ scope và chống mất quyết định thu hồi ở phần đuôi journal. Restore BLOCKED, R71-01 OPEN.
- [Kết quả kiểm kỹ thuật và digest](SPRINT-MANIFEST.json). Rollback bằng cách ngừng dùng CLI thử nghiệm. Production và Commercial GA giữ NO-GO.
