"""Run 130: the texts of the item AD-61 that run 130 writes before any code: the 15-field sheet for ledger section 8.
Plain data for r130.py; every number comes in through the arguments (facts computed by r130.py before the sheet is built).
No braces anywhere (Closing's lint refuses them and run 129 had a glued seam from an unfilled placeholder).
"""

LABELS = ["1. Task ID", "2. Background", "3. Business objective", "4. Canonical references", "5. Current baseline commit",
          "6. Scope", "7. Non-scope", "8. Functional requirements", "9. Technical constraints", "10. Acceptance criteria",
          "11. Test requirements", "12. Security requirements", "13. Documentation requirements", "14. Required evidence",
          "15. Stop, rollback, handoff"]


def sheet(AT, DAY, RUN, PREFIX, TITLE, HEADFULL, LOCK, NEXT, NDEC, NSRC, FLOOR_TREE, FLOOR, PG, FPK):
    f0, f1, f2, f3 = FLOOR
    return [
        f"### AD-61 · {TITLE}",
        "",
        f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `AD-61`.",
        "",
        "Ưu tiên theo thứ tự bảng mục 7 (đề xuất G-10 về thứ tự chờ chủ dự án; hạng mục này xếp sau nhóm đã đóng trừ khi chủ dự án đổi). "
        "Phụ thuộc: bốn module của giai đoạn 3 đã đóng (AD-06 đến AD-09 và các phần mở rộng AD-57 đến AD-60), threat model "
        "`docs/AMC-THREAT-MODEL-STAGE3.md` và mục «Dòng thêm bởi AD-19» của ma trận có từ lượt 74 và 75, bảng kiểm kê mã định danh đã ghim "
        "các route của bốn họ module. Rủi ro: một phép thử mới có thể tìm thấy lỗi thật — khi đó ghi ở mục 11 và sửa trong một thay đổi "
        "riêng có ghi ở mục 5 (đỏ trước), không sửa lặng lẽ trong một lượt chạy test; SQLite không có actor nên nhánh tác giả của hai trigger "
        "con trỏ chỉ kiểm được trên PostgreSQL lab; giữ khóa quá hai giờ khi một phần đòi đo đột biến trên lab; phép thử mới dùng fixture hai "
        "nhánh nên số bỏ qua của bộ mặc định có thể tăng (lý do ghi ở trường 11).",
        "",
        "| Trường | Nội dung |",
        "|---|---|",
        f"| 1. Task ID | AD-61. Mỗi lượt của hạng mục lấy khóa với mã `AD-61`; nhãn `{PREFIX}`, `AD-61b` chỉ dùng trong tên log và bằng chứng. "
        f"Lượt {RUN} (`{PREFIX}`) mở hạng mục bằng phiếu này, {NDEC} quyết định thiết kế ở lưu trữ phần B và {NSRC} nguồn ở phần C; chưa viết mã. |",
        "| 2. Background | `AD-19` viết `docs/AMC-THREAT-MODEL-STAGE3.md` cho bốn module của giai đoạn 3 trong sandbox (hỗ trợ sự cố SAA-09, "
        "thương mại AGY-03, thanh toán SAA-05, PR & Influence MKT-14; AD-19 đóng ở mức L3 trong lab ở lượt 22:09 ngày 13/12/2026); mục 7 của "
        "tài liệu đó ghi hai chỗ thiếu còn hạng mục này: T-03 (dòng 139, mức trung bình) và T-06 (dòng 142, mức thấp) — các lớp thứ hai "
        "«được tin theo cách đọc mã, chưa theo phép thử». Hai phép thử từ chối nhảy con trỏ bằng SQL thô đã có (`tests/test_commercial.py`, "
        "`tests/test_influence.py`); nhánh thật sự còn thiếu, đọc từ mã ở lượt mở này: mệnh đề tác giả của hai trigger con trỏ (bản đích tồn tại "
        "nhưng do người khác viết) và việc trigger sự cố ghi đè giờ nhận việc/giờ giải quyết do người gọi đặt. |",
        "| 3. Business objective | Người tiếp quản và người phản biện bảo mật có phép thử cho các lớp đang chỉ được tin theo cách đọc mã "
        "(T-03, T-06 của `docs/AMC-THREAT-MODEL-STAGE3.md`). Tín hiệu xong của hạng mục: mỗi phần có phép thử đạt trên SQLite và PostgreSQL lab, "
        "ghi ở ma trận; mỗi phần gọn trong một lượt. Hạng mục chỉ thêm phép thử và dòng ma trận; không có năng lực sản phẩm mới; không gọi mô hình. |",
        "| 4. Canonical references | `docs/PRODUCT_SPEC_V1.md` dòng 85 (SAA-05), 89 (SAA-09), 97 (AGY-03), 121 (MKT-14); "
        "`docs/AMC-THREAT-MODEL-STAGE3.md` dòng 139 (T-03) và 142 (T-06), mục 6.2 (D-03 dòng 124, D-05 dòng 126); "
        "`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` dòng 13 (dòng 3) và 19 (dòng 8), phần «Dòng thêm bởi AD-19» (dòng 235-250), quy tắc upkeep "
        "dòng 254; `AGENTS.md` «Task Generation Protocol» (dòng 24-42), dòng 60, 69 và 71; sổ: dòng `| AD-61 |` ở mục 7, mục 11 (dòng T-03 và "
        "T-06), mục 5; lưu trữ phần E (phiếu `AD-60` và `AD-59`); `tests/test_body_identifier_inventory.py` (bảng kiểm kê ghim); trợ giúp SQL thô đã có của phép thử: `raw_sqlstate` (một số tệp phép thử của influence và thanh toán) và `raw_update` (chỉ ở `tests/test_influence_execution.py`). |",
        f"| 5. Current baseline commit | `main` tại `{HEADFULL}` (đầu lượt {LOCK} ngày {DAY}); sàn bộ mặc định đo trên cây `{FLOOR_TREE}` "
        f"({f0} phép thử thu thập, {f1} đạt, {f2} bỏ qua, {f3} subtest), bộ đầy đủ có PostgreSQL đo lần gần nhất ở lượt {PG['clock']} trên cây "
        f"`{PG['tree']}` ({PG['passed']} đạt, {PG['failed']} lỗi đã biết của AD-44, {PG['skipped']} bỏ qua); fingerprint runtime `{FPK['fp']}` "
        f"số {FPK['count']} (đọc từ `migrations/registry-runtime.lock.json` bằng script). |",
        "| 6. Scope | Năm phần, mỗi phần một điểm của dòng hạng mục ở mục 7, mỗi phần gọn trong một lượt: "
        "(1) SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt (T-03, mức trung bình): các nhánh mà hôm nay chỉ trigger kiểm — nhảy con trỏ "
        "tới một bản tồn tại nhưng do người khác viết (`sow_pointer` ở `migrations/commercial/001_sow.sql` dòng 59-64; `influence_item_step` ở "
        "`migrations/influence/001_briefs.sql` dòng 114-129) và việc trigger sự cố ghi đè giờ nhận việc/giờ giải quyết do người gọi đặt "
        "(`support_incident_transition` ở `migrations/support_desk/001_incidents.sql` dòng 86 và 91); hai phép thử nhảy con trỏ đã có, phần này "
        "nêu đúng nhánh còn thiếu (mệnh đề tác giả và giờ ghi đè). "
        "(2) Sự kiện audit của một tenant không lộ sang tenant khác cho sự kiện của bốn module (T-06): route liệt kê của tenant B và, trên "
        "PostgreSQL lab, SELECT thô với vai tenant B không đọc được sự kiện nào của tenant A; đối chứng: liệt kê của tenant A còn đủ sự kiện. "
        "(3) Thân phản hồi lỗi của route bốn module (T-06): một lỗi cưỡng bức trên một route module trả một thân chung cho hai tenant, không "
        "traceback, không giá trị gắn, không dòng mới — mở rộng `tests/test_error_response_hygiene.py` với route của bốn module. "
        "(4) Văn bản mang lệnh hoặc thẻ HTML (T-06): văn bản kiểu chỉ dẫn và thẻ HTML gửi qua route ghi của module đi qua và về nguyên văn như "
        "chữ và không tăng quyền gì; kèm một phép thử ghim lời khẳng định của bốn trang (bốn script dưới `app/static/` dùng `textContent`, "
        "không `innerHTML`). "
        "(5) Quét dòng 3 cho mọi route (T-03, mệnh đề ba) — CUỐI, độ rộng là quyết định G-9 của chủ dự án: cách đọc hiện hành của vòng tự động "
        "(phương án B, lưu trữ phần G) là điều một lượt sau làm theo khi đến phần này, trừ khi chủ dự án chọn A (các trường có lý do được thêm "
        "phép thử sau) hay C (ghi «chưa quét» kèm danh sách route) trước đó; kiểm kê route và trường lấy bằng lệnh từ "
        "`tests/test_body_identifier_inventory.py` ở lượt làm phần — phiếu này không kể tên trường hợp route/trường cụ thể nào còn thiếu. "
        "G-10 không là điều kiện của phần nào của AD-61 (nó là chuyện thứ tự hạng mục). Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
        "| 7. Non-scope | Mọi thay đổi tệp dưới `app/`, `migrations/` hay `catalog/` — kể cả việc cho cơ sở dữ liệu tự giữ các giờ do người gọi "
        "đặt hiện nay (`handed_over_at` của brief ở MKT-14, `closed_at` của kỳ ở SAA-05 và `p_now` của `dunning_run`; câu hỏi cho chủ dự án ở "
        "dòng «Chờ chủ dự án», còn quyết thì là đổi migration); đóng các threat T-01, T-02, T-04, T-05, T-07, T-08, T-09 (mỗi threat có hạng mục hoặc dòng riêng); tám "
        "hành trình trình duyệt cần máy chủ đang chạy; quyết định độ rộng G-9; đề xuất G-10; lời gọi mô hình. |",
        "| 8. Functional requirements | Phần một (T-03): (a) commercial và (b) influence — tính chất cần phép thử: một lệnh SQL thô dời con trỏ bản "
        "tới một bản tồn tại do người khác viết thì bị từ chối với sqlstate 42501 (mệnh đề tác giả: `sow_pointer` ở `migrations/commercial/001_sow.sql` "
        "dòng 59-64; `influence_item_step` ở `migrations/influence/001_briefs.sql` dòng 114-129); đối chứng: dời tới bản do chính người gọi viết thì "
        "được nhận; cách dựng «bản do người khác viết» chốt ở lượt viết phép thử và chứng minh bằng đỏ trên bản sao bỏ mệnh đề tác giả; nhánh SQLite: "
        "guard từ chối nhảy tới bản không tồn tại và docstring ghi rõ vì sao mệnh đề tác giả không kiểm được trên SQLite (không có actor). "
        "(c) hỗ trợ — với vai người phụ trách, SQL thô "
        "`UPDATE support_incidents SET status='acknowledged', acknowledged_at='2030-01-01 00:00:00+00'`: được nhận và giờ lưu khác giờ đã đặt vì "
        "trigger ghi đè từ `clock_timestamp()` (`migrations/support_desk/001_incidents.sql` dòng 91); như vậy cho `resolved_at` (dòng 86) sau khi "
        "mọi điều kiện đã xác nhận; đối chứng: acknowledge qua API trả giờ suy từ đồng hồ; nhánh SQLite: chỉ khẳng định mức API (không route nào "
        "nhận trường giờ; mô hình thân `extra=\"forbid\"`) và docstring ghi rõ khác biệt này. Đã đối chiếu bằng lệnh ở lượt mở: trong bốn migration "
        "`001` của bốn module chỉ trigger sự cố hỗ trợ tự ghi giờ từ đồng hồ (dòng 86 và 91); các hàm của migration thanh toán cũng đọc đồng hồ "
        "bên trong hàm (ví dụ `voided_at` và `decided_at` của `invoice_void`), còn `handed_over_at` do ứng dụng đặt lấy từ đồng hồ của cơ sở dữ liệu "
        "(`app/influence.py` dòng 283) và `closed_at` do người gọi đặt, chỉ một lần và không sớm hơn giờ hết kỳ (`tests/test_billing.py` dòng 351-357). Phần hai đến "
        "phần bốn: theo các điểm (2), (3), (4) của trường 6, mỗi khẳng định có một đối chứng dương cùng lần chạy. Phần năm: theo phương án B của lưu "
        "trữ phần G khi đến lượt làm, kiểm kê lấy bằng lệnh từ bảng kiểm kê. |",
        "| 9. Technical constraints | Hạng mục chỉ thêm phép thử và dòng ma trận: không tệp nào dưới `app/`, `migrations/` hay `catalog/` đổi và "
        "không có fingerprint mới (phạm vi fingerprint: `app/`, `migrations/` và `catalog/` trừ `app/static` và tệp khóa, cộng hai tệp "
        "requirements — `migrations/runtime_bundle.py` dòng 19-37; `tests/` nằm ngoài phạm vi). Ruff trên `app`, `tests`, `migrations`, "
        "`scripts`. Phép thử nhắm tới trên SQLite, rồi trên PostgreSQL lab. Bộ mặc định (với `AMC_TEST_PG` không đặt) chỉ khi phép thử mới làm "
        "đổi số của bộ: sàn tăng theo số phép thử mới, lý do ghi ở trường 11 và dòng «Sàn test» của lượt đó. Một lỗi thật mà phép thử mới tìm "
        "thấy được ghi ở mục 11 và được sửa trong một thay đổi riêng có ghi ở mục 5 (đỏ trước), không bao giờ sửa lặng lẽ trong một lượt chạy "
        "test. Mỗi phần ghi dòng ma trận mới kèm lượt và commit (quy tắc upkeep, `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` dòng 254). Không "
        "làm yếu hay xóa phép thử âm nào để lấy xanh. Đo đột biến trên lab trước bộ mặc định ở phần khẳng định một lớp cơ sở dữ liệu. |",
        "| 10. Acceptance criteria | Mỗi phần: phép thử đỏ trên bản sao giảm nhẹ cố ý, xanh trên SQLite và PostgreSQL lab, dòng ma trận "
        "kèm lượt và commit, ruff đạt, sàn không giảm. Phần một: nhánh tác giả của hai trigger con trỏ và giờ ghi đè của trigger sự cố có "
        "phép thử kèm đối chứng. Phần hai: liệt kê của tenant B không có sự kiện nào của tenant A (route và SELECT thô trên lab); đối chứng: "
        "liệt kê của tenant A đủ sự kiện. Phần ba: một thân lỗi chung cho hai tenant trên route bốn module, không traceback, không giá trị "
        "gắn, không dòng mới. Phần bốn: văn bản lệnh và thẻ HTML về nguyên văn như chữ, không tăng quyền; ghim `textContent` của bốn script. "
        "Phần năm: chờ chủ dự án (G-9). Đóng khi đủ năm phần; tối đa L3 trong lab. |",
        "| 11. Test requirements | Fixture `api`, `agency`, `account`, `create` đã có (`tests/agency_fixtures.py`); mẫu hai nhánh: SQLite và "
        "PostgreSQL lab, nhánh lab bỏ qua khi `AMC_TEST_PG` không đặt. SQL thô mỗi câu một lần đọc mã trạng thái (`raw_sqlstate`), một "
        "`UPDATE` sai vai đọc số dòng (`raw_update`). Chạy nhắm tới từng tệp với `AMC_TEST_PG=1` trên lab. Đột biến trên lab trước bộ mặc định "
        "ở phần khẳng định lớp cơ sở dữ liệu. Số đo, log và đột biến ở `$W/evidence/AD-61/`. |",
        "| 12. Security requirements | Không làm yếu cơ chế an toàn và không xóa hay nới phép thử âm để bộ test xanh (mục 3, luật 3 của sổ). "
        "SQLite không có actor: các nhánh đòi bằng chứng tác giả chỉ kiểm được trên PostgreSQL lab, ghi rõ ở docstring của phép thử. Mỗi lỗi "
        "thật mà phép thử mới tìm thấy: ghi ngay ở mục 11, xếp hạng mục và sửa trong một thay đổi riêng có ghi ở mục 5 (đỏ trước), không sửa "
        "lặng lẽ. Hạng mục này không đổi tệp mã nào nên không có bề mặt bảo mật mới; chỉ dùng dữ liệu tổng hợp; không in ENVFILE; không ghi bí "
        "mật vào log, diff hay commit. |",
        f"| 13. Documentation requirements | Mục 0, 7, 8 (phiếu này), 11 và 12 của sổ khi áp dụng; lưu trữ phần A (dòng lượt), phần B ({NDEC} "
        f"quyết định thiết kế của lượt mở), phần C ({NSRC} nguồn), phần D (số đo của các lượt làm phần); ma trận nhận dòng mới kèm lượt và "
        "commit cho mỗi phần; phép thử đọc tài liệu `tests/test_threat_model_stage3.py` giữ mọi dẫn gắn với mã. |",
        f"| 14. Required evidence | `$W/evidence/AD-61/` (mới); `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/tmp/r130.py` (script chốt "
        "của lượt mở). Các lượt sau ghi số đo, đột biến và log của phần mình vào cùng thư mục. |",
        f"| 15. Stop, rollback, handoff | Dừng khi sắp quá hai giờ giữ khóa: commit phần đã xanh, ghi phần còn lại ở trường này, giữ "
        f"IN_PROGRESS; hoàn nguyên bằng `git checkout`. Chờ chủ dự án: G-9 (độ rộng của phần năm) và câu hỏi các giờ do người gọi đặt "
        f"(`handed_over_at`, `closed_at`, `p_now`). Bàn giao từ lượt mở {RUN}: lượt {NEXT} lấy khóa bằng mã `AD-61`: ở đầu lượt có review quản trị lần thứ 16 "
        f"và lần rà 32 lần thứ tư, rồi viết phần một theo trường 8, 10 và 11 của phiếu: phép thử cháy trước (đỏ trên bản sao giảm nhẹ), xanh trên "
        f"SQLite và PostgreSQL lab, dòng ma trận, ruff, bộ mặc định khi số phép thử đổi. |",
    ]
