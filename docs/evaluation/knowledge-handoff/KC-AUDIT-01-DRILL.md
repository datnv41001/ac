# Biên nhận kiểm tra tiếp quản · 27/11/2026

## Provenance kiểm lại sau #73

| Nguồn có thể kiểm | SHA/tree, quyền và điều đã được ghi nhận |
|---|---|
| Hai lần đọc lịch sử #53 | RESULTS.md, FINAL-53.md, các read log và run receipt cùng thư mục mô tả phiên mới chỉ đọc blob ghim SHA; người vận hành chạy smoke được yêu cầu trong sandbox. Hai checkout lần lượt là `82d5b246` (tree `af0824729e09a3d01581461b79fd83d2b85921e4`) và `56a120cac4bb3f77a4e1fc6fe93298cc838121ea` (tree `3157353f5b7f2e3a46294bb469356643a8a1f28c`). Hồ sơ đánh giá chỉ bao phủ chủ đề và bằng chứng của #53. [Lần đầu](RESULTS.md) · [Lần sau và read log](FINAL-53.md) |
| Candidate #65 lịch sử `3a9d8908fed6bb062cc364f43d79889647075f0d` (tree `a7bebf47e086104cd9491b980dad51599d0ee230`) | PR body sau #66 nhắc transcript ghim candidate này. Phần khác của cùng mô tả và DRILL/MANIFEST trong Git ghi 0 phiên độc lập. Checkout detached tại SHA này và smoke do implementer thực hiện là chứng cứ kiểm cây. Chưa tìm thấy bản trả lời đầu nguyên văn, ID phiên, log quyền/readback, SHA/tree thực đọc và phiếu chấm của một phiên độc lập #65. Không thể suy ra phiên đó thực đọc candidate nào. [DRILL lịch sử](https://github.com/datnv41001/ai-company/blob/3a9d8908fed6bb062cc364f43d79889647075f0d/docs/evaluation/knowledge-handoff/KC-AUDIT-01-DRILL.md) · [MANIFEST lịch sử](https://github.com/datnv41001/ai-company/blob/3a9d8908fed6bb062cc364f43d79889647075f0d/docs/evaluation/knowledge-handoff/KC-AUDIT-01-MANIFEST.md) |
| Phạm vi tìm ngày 30/11 | Đã tra tree và thư mục evidence #65, hồ sơ checkout KC local, mô tả, conversation/review trên GitHub (0 comment, 0 inline comment và 0 review chính thức ở lần đối chiếu), cùng chỉ thị bàn giao liên quan. Chưa xác minh được transcript ngoài các nguồn truy cập này. Independent Reviewer đã chấm KC-01–07 ở mức tài liệu; chưa có căn cứ gán điểm chấm phiên AI cho #65. |
| Candidate tích hợp sau #73 | **NOT_VERIFIABLE.** Chưa khởi tạo phiên hoặc gọi model. Người điều phối chuyển riêng permalink phiếu sáu câu tại head đã ghim; lưu ID phiên mới, quyền thực cấp, SHA/tree thực đọc, câu trả lời đầu, dẫn chứng và lỗi. Người chấm độc lập đối chiếu từng nhóm câu hỏi trước quyết định nghiệm thu. |

**Cold handoff bằng AI mới: NOT_VERIFIABLE.** Chỉ thị yêu cầu một AI không có lịch sử và đồng thời giới hạn chạy inference chỉ cho audit. Tại thời điểm lập biên nhận, chưa có xác nhận riêng cho phép mở phiên mới. Số phiên AI độc lập đã chạy phép thử trên cây này là **0**. Vì vậy không có transcript AI mới, điểm chấm hay kết luận PASS. Phép kiểm dưới đây xác minh phần có thể tái hiện bằng công cụ.

**Checkout thử:** detached `fe61923e7f53a28e215a191491e53f80cbfef000`, tree `39afcde89b4bf5d2e7f449216f24dbc51721b1cd`. Người chạy: Codex đang thực hiện audit, biết ngữ cảnh. Windows, PowerShell 7.6.9, Git 2.49.0.windows.1, gh 2.103.3, Python 3.12.14. Dùng dependencies từ venv local đã có và SQLite in-memory. Cổng health được gọi qua FastAPI TestClient trong process. Thử nghiệm này không đo cài mới dependency, Docker hoặc PostgreSQL.

| Lệnh hoặc phép kiểm | Kết quả quan sát |
|---|---|
| `git worktree add --detach ../kc-cold-01 fe61923e7f53a28e215a191491e53f80cbfef000` | Bản đọc tách biệt đúng commit. |
| `python -m pytest -q -p no:cacheprovider tests/test_research_strategy.py::test_witness_and_terminal_contract --junitxml=<output>/cold-smoke.xml` | 1 đạt trong 1,32 giây. Test kiểm cả manifest hợp lệ và kết quả khi xóa predecessor bắt buộc. |
| `TestClient(app).get('/api/health')` | HTTP 200. status=ok, stage=engineering_bootstrap, environment=local, production_ready=false. |
| Đếm ID duy nhất trong section 3 đặc tả, hai file JSON catalog; đối chiếu P00–P12 | 49 / 37 / 24 và 13 pha. |
| Kiểm đường dẫn và anchor Markdown tương đối trong 7 tài liệu chính sửa đổi cùng báo cáo audit, đọc blob Git | 420 tham chiếu tại checkout thử, 0 lỗi. Kết quả cho commit bàn giao cuối trong gói đối chiếu. Kiểm riêng PR, tag và CI qua GitHub. |
| So diff với main và đối chiếu các dòng cũ theo thứ tự | 9 file tài liệu/template/biên nhận tại checkout thử. Tất cả dòng có nội dung của 7 tài liệu cũ vẫn tồn tại theo thứ tự. Lịch sử bằng chứng trước audit không có diff. |
| Băm ZIP ở proof commit cố định và kiểm CRC từng entry | Khớp SHA-256, số byte và 69 entry của [biên nhận](KC-AUDIT-01-REFS.json). |
| Kiểm tên và mẫu credential có độ đặc hiệu cao trên cây thử | 1.347 file tracked; 0 tên .env/key riêng/bundle PKCS#12 theo danh sách đã kiểm. Một trùng mẫu trong URL bài LinkedIn công khai ở `docs/research/SOURCE_REGISTRY.md:71` (chuỗi “ask-” trong slug). Diff mới có 0 trùng mẫu. |
| Kiểm chứng remote lần bàn giao | `gh pr view`, `gh api`, đối chiếu Git ancestry và so toàn bộ biên nhận trừ timestamp: khớp. |

Kiểm thủ công phần được thêm gồm vai trò chuyên môn, định danh commit, CI, đường dẫn công khai, mô tả fixture và kết quả tổng hợp. Kiểm mẫu không thể chứng nhận mọi binary, toàn bộ lịch sử Git, PII, quyền tái sử dụng hoặc độ kín của benchmark. Chủ dữ liệu và security owner giữ các gate đó. Nếu được duyệt mở phiên mới, chỉ cấp checkout và SHA, giao các câu hỏi trong [quy trình tiếp quản](../../KNOWLEDGE_MAP.md#cold-start), lưu nguyên văn trả lời và kiểm từng dẫn chứng trước khi đổi verdict. [Cold drill #53](FINAL-53.md) là kết quả của SHA lịch sử.
