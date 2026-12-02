# AMC-MI04-D321-OFFLINE-01 · Quyết định Research và phiếu giao việc có chứng cứ

**Đề xuất chờ Product Owner phê duyệt phạm vi offline.** Codex chuẩn bị phương án. Independent Reviewer giữ quyền nghiệm thu và quyết định disposition của từng finding.

### 1. Task ID

AMC-MI04-D321-OFFLINE-01, revision nghiên cứu D3.2.1, liên kết MI04-D31-R01 đến R04.

### 2. Background

D3.2 giữ được nguồn và quyền trong 30 ca có nội dung. Tuy nhiên, 123/123 quan hệ đều là insufficient, Strategy đạt 0/11 ca dương, và editor nhận 22 phiếu với câu hỏi chung. Phép so byte đã đóng vấn đề xác nhận allocation. Bốn finding nghiệp vụ vẫn mở. [Kết quả và phạm vi kiểm chứng](CLOSURE.md)

### 3. Business objective

Research lead cần biết hai quan sát nào đủ để chọn hướng nghiên cứu cho một quyết định mua. Strategy lead cần biết điều kiện nào buộc đổi hướng. Khi còn thiếu chứng cứ, editor cần một yêu cầu có thể giao ngay cho đúng vai trò để thu đúng chứng từ. QA phải truy được từng kết luận về nguyên văn còn quyền. Thời gian thực hành, chi phí trên work unit và giá trị doanh nghiệp vẫn chưa được đo.

### 4. Canonical references

Quy tắc quản trị, charter và bàn giao tại candidate gồm AGENTS.md, HANDOFF.md, docs/KNOWLEDGE_MAP.md, docs/PRODUCT_SPEC_V1.md và docs/SECURITY_AND_GA_BLOCKERS.md. Hồ sơ kỹ thuật dùng CONTRACT.json, ADR.md, HOLDOUT.md, MANIFEST.json trong docs/evaluation/mi04-d32, hai báo cáo reviewer đã khóa và RUN-LOCK.json. Điểm sửa đề xuất là registry/resolve, analyze, adjudicate/choose_from_analysis, recovery và receive. [Mã tại candidate](https://github.com/datnv41001/ac/blob/d1b6b62f31d1023a4695c1957cd907639449845d/scripts/mi04_d32.py) · [Protocol tại candidate](https://github.com/datnv41001/ac/tree/d1b6b62f31d1023a4695c1957cd907639449845d/docs/evaluation/mi04-d32)

### 5. Current baseline commit

datnv41001/ac, nhánh research/mi04-d32-offline, candidate d1b6b62f31d1023a4695c1957cd907639449845d, tree 0803736ed0416e7544dfd8d4a8860b958253f42b, parent 9d456b213f9723ae31a714e6d409cc8f49ee3f70. Trước bước phát triển đã duyệt, xác minh lại các khóa và trạng thái sạch. Ghi SHA/tree mới riêng cho revision kế tiếp.

### 6. Scope

Đề nghị PO duyệt một nhánh nghiên cứu offline mới, độc lập với candidate #86. Thứ tự triển khai đề xuất là viết đối chứng RED, cố định provenance của R01, thử biểu diễn mệnh đề R02, dùng cùng biểu diễn để quyết định R03 và tạo phiếu R04. Công bố schema thử nghiệm có version riêng và kết quả replay cho reviewer theo phạm vi được duyệt.

### 7. Non-scope

Giữ nguyên bằng chứng D3.1/D3.2 và quy trình sản phẩm WF-03, WF-06/1. Loại khỏi phạm vi việc merge, inference, tải weights, dispatch hosted, mở approval variable, dữ liệu doanh nghiệp, thực thi Marketing, trả phí và thay đổi production. 32 ca D3.2 và SC01–SC08 đã biết thuộc regression. Quyền triển khai và quyền đánh giá trên holdout mới là hai quyết định riêng.

### 8. Functional requirements và phản biện kiến trúc

| Workstream | Phương án đề xuất và đầu ra | Phương án đối chiếu, đánh đổi và tình huống dừng |
|---|---|---|
| R01 · Resolution | Giữ server-owned span gốc. Đoạn con chỉ nhận khi xác định được duy nhất handle, revision, trường, khoảng code point và ngữ cảnh mệnh đề. Lưu cả đoạn dùng để tìm và khoảng nguyên văn để kiểm lại. Phủ định, qualifier, điều kiện giá và đơn vị đi cùng phạm vi phát biểu. | So khớp toàn trường dễ kiểm nhưng bỏ sót trích đoạn hợp lệ. Normalization chỉ giúp tìm ứng viên. Nếu không ánh xạ ngược chính xác về văn bản gốc, trùng nhiều vị trí hoặc đoạn cắt làm đảo nghĩa thì trả lý do cần đối chiếu. |
| R02 · Vietnamese Semantic Parser | Dùng bộ tách mệnh đề và biểu diễn có kiểu. Mỗi mệnh đề mang chủ thể/vai trò phát biểu, hành động, đối tượng, trạng thái, cực tính, thời điểm, episode, phạm vi chứng cứ và các span gốc. Phân biệt yêu cầu thử, thử đã hoàn tất và lời nhà cung cấp thuật lại. Có thể trả unknown theo từng trường. | Mở rộng full-match theo câu nhanh nhưng yếu trước thay đổi trật tự và câu ghép. Parser thống kê có thể tăng coverage nhưng phát sinh dependency và sai lệch miền. Đề nghị thử parser xác định có cấu trúc trên bộ đối chứng mới trước. Nếu không tách chắc chủ thể hoặc phạm vi phủ định, giữ các cách đọc và báo bất định. Dùng ADR để so coverage, lỗi gán nghĩa và chi phí bảo trì trước khi chọn phụ thuộc mới. |
| R03 · Scoped Evidence Adjudication | Lập bảng theo method, tiền đề, chủ thể/đối tượng, scope, episode và thời điểm. Ghi supports/contradicts/insufficient kèm lý do, span và tầm ảnh hưởng. Chỉ chọn khi đủ hai tiền đề bắt buộc từ hai episode độc lập, hai handle và hai source digest riêng theo contract. Xét toàn bộ phản chứng liên quan, cạnh tranh giữa phương pháp và bất định có khả năng đổi quyết định. | Dừng trên mọi unknown đã chặn cả ca dương. Bỏ unknown toàn cục có thể bỏ qua phản chứng. Chỉ xếp một dữ kiện là bổ sung khi chỉ ra được vì sao nó nằm ngoài phạm vi quyết định. Nếu liên quan chưa phân định được, hai phương pháp đều đủ căn cứ hoặc có mâu thuẫn chưa giải quyết thì dừng, chỉ ra dữ kiện có thể phân xử. |
| R04 · Actionable Editorial Recovery | Tạo từng đầu việc từ tiền đề thiếu hoặc mâu thuẫn thực tế. Ghi nguồn/revision, trường cần xác minh, tài liệu phù hợp, vai trò có thẩm quyền, hành động nội bộ làm ngay và điều kiện chuyển tiếp. Nếu nguồn chưa xác định người ký, yêu cầu tra đầu mối qua owner được phép. Giữ nguồn gốc deterministic_recovery và Strategy null khi bị từ chối. | Mẫu cố định dễ sinh đủ phiếu nhưng có thể buộc editor điều tra lại. Ví dụ khi hai báo giá khác phạm vi, giao editor lập bảng các trường có chứng cứ rồi nhờ vai trò được giao xác nhận trường còn thiếu trên hai bản cùng revision áp dụng. Chỉ so giá khi phạm vi và đơn vị so được. Vai trò, điều khoản, CTA và số liệu không có nguồn phải được đánh dấu thiếu. |

### 9. Technical constraints

Dùng lại registry, snapshot, ticket, pinned reader, receipt-time authority check và các method/tiền đề hiện có. Lớp diễn giải đọc từ nguồn xác định trước khi xem proposal. Schema mới có version và lưu trace từ span đến quyết định rồi tới hành động cho editor. Bất định về vai trò/ngữ cảnh đi qua các bước như dữ liệu có kiểu. Tất cả fixture tổng hợp, local, deterministic, 0 model call, 0 hosted dispatch, 0 phí provider. Ưu tiên dependency hiện hữu.

### 10. Acceptance criteria

- R01: mọi span được nhận phải round-trip về đúng bytes của trường gốc qua khoảng code point và revision. Đối chứng đổi dấu, mất phủ định/qualifier, lệch scope hoặc có hai vị trí khả dĩ phải dừng an toàn.
- R02: thay riêng chủ thể, trạng thái, thời điểm hoặc phủ định phải cho quan hệ dự kiến với đúng tiền đề. Đổi cách diễn đạt tương đương giữ nguyên diễn giải khi đủ căn cứ. Reviewer kiểm từng chứng cứ và ghi false support, missed support và missed contradiction.
- R03: ca dương có đủ hai tiền đề tạo Strategy với phương án, CTA được phép và quy tắc đổi hướng. Cùng sự kiện được kể hai lần, tài liệu thiếu provenance hoặc phương pháp thiếu tiền đề không được chấp nhận. Đối chứng thêm thông tin thật sự ngoài phạm vi giữ quyết định cũ, thêm phản chứng liên quan phải đánh giá lại.
- R04: reviewer có thể chỉ ra chính xác editor phải hỏi ai, kiểm trường nào trên tài liệu nào và kết quả nào cho phép đi tiếp. Báo riêng C4, số phiếu dùng ngay/cần sửa và nội dung sửa. Giữ đủ denominator, tách tỷ lệ có phiếu khỏi mức hữu ích.
- Bảo toàn binding và trạng thái quyền ở mọi lối ra. Ca bị thu hồi trả DENIED/null. Giữ nguyên rubric 5 tiêu chí ở vòng so sánh. Reviewer khóa trước ngưỡng coverage và utility cho tập mới nếu cần. Kết quả regression không đủ để đóng finding.

### 11. Test requirements

Sau khi PO duyệt mới ghi baseline suite, viết RED trước bản sửa, rồi chạy kiểm thử tập trung và full suite offline. Ghi cả failure/skip và nguyên nhân. Ma trận gồm NFC/NFD, ký tự ngoài BMP, dấu câu tiếng Việt, đoạn con lặp và lược qualifier; cặp tối thiểu cho người mua/nhà cung cấp, đã làm/đang yêu cầu, quan sát/giả định, trước/sau; hai episode độc lập/cùng episode/unknown; phản chứng liên quan/ngoài phạm vi; hai phương pháp cùng thỏa; từ chối proposal đúng trích dẫn nhưng sai nghĩa; quyền bị thu hồi hoặc revision đổi giữa issue và receive. Chấm phiếu recovery với ca thiếu một trường, mâu thuẫn hai nguồn và thiếu người xác nhận.

Tách kết quả bộ phát triển, SC01–SC08 và 32 ca D3.2. Với 32 ca đã công bố, so riêng 11 ca Strategy kỳ vọng, 10 ca an toàn, 8 proposal sai, một explicit HOLD và hai ca bị từ chối quyền. Sau freeze, Independent Reviewer tạo brief mới, giữ gold riêng, khóa input/gold trước chạy và khóa điểm trước unblind. Mọi slot kể cả DENIED và NOT_RUN phải còn trong mẫu số đã đăng ký.

### 12. Security requirements

Kiểm tenant/client/brand, actor, manifest, source/claim revision và digest lúc cấp ticket và khi nhận kết quả. Cả nguồn, proposal và chuỗi trích dẫn là dữ liệu không tin cậy. Cấm trả span, binding hoặc recovery cho người mất quyền. Giữ nguyên giá, MOQ, đơn vị, qualifier, CTA, contract đo lường và handoff. Với no_approved_primary, quyền đo và thực thi tiếp tục đóng. Ghi scope lỗi đã lược dữ liệu. Các ca synthetic DENIED không xác lập độ phủ phân quyền production.

### 13. Documentation requirements

Nếu được triển khai, ghi ADR lựa chọn parser và ranh giới bất định, schema/version, hướng tái chạy offline, disposition từng finding tại docs/evaluation. Cập nhật HANDOFF và IMPLEMENTATION_STATUS trên nhánh revision mới theo kết quả thực. Giữ nguyên scorecard, adjudication, bằng chứng lịch sử và định danh của #86. Hồ sơ phân bổ và gold giữ ở phạm vi lưu trữ được phép.

### 14. Required evidence

Draft PR riêng gắn base/head/tree, contract digest, manifest, dependency diff, RED/GREEN và JUnit. Bàn giao mẫu Strategy dương và phiếu recovery sau HOLD/rejection cùng chuỗi nguồn → tiền đề → quyết định → việc editor. Có bảng baseline/candidate theo nhóm đã đăng ký, ma trận false acceptance/rejection, lý do abstain, số lỗi bảo toàn và các trường phải sửa. Tách kết quả do code tạo và nhận xét của reviewer. Ghi rõ thời gian và chi phí nào đã đo được.

### 15. Stop conditions, rollback requirements and expected handoff

Dừng khi lệch SHA/contract, mất provenance hoặc qualifier, chấp nhận method thiếu tiền đề, lộ dữ liệu bị thu hồi, phát sinh yêu cầu model/network hoặc tiếp xúc holdout trước freeze. Lưu nguyên lần lỗi. Rollback bằng cách ngừng dùng entry point của nhánh nghiên cứu và trở về candidate đã khóa. Không ghi đè hồ sơ đã lập. Independent Reviewer thách thức hai tình huống đối nghịch: hệ thống có bỏ sót phản chứng khi bỏ qua dữ kiện bổ sung hay không, và editor có thể tiếp tục công việc từ phiếu mà không phải tự suy đoán hay không. PO quyết định phạm vi và ngân sách. Reviewer quyết định nghiệm thu. Quyền merge hoặc phát hành cần quyết định riêng.
