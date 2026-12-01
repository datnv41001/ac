# Sprint 03 · Nghiệm thu nghiên cứu nội bộ

Independent Reviewer chấp thuận đóng Sprint 03. Verdict D2.1 trên regression nội bộ là PASS_WITH_CONDITIONS, Research 15/16, Strategy 15/16, một chỉnh sửa còn lại ở HO11. Trên tám brief mới, operator đối chiếu đủ 32 receipt, phiếu đã khóa, Gold và allocation.

| Điều kiện (8 brief/nhánh) | Research /16 | Strategy /16 | Material edits | Phương pháp và HOLD |
|---|---:|---:|---:|---|
| A · coding đúng | 14 | 14 | 6 | 7 phù hợp, 1 HOLD đúng kỳ vọng |
| B · không coding | 8 | 8 | 16 | 8 HOLD, 0 tự chọn phương pháp |
| C1 · trích dẫn sai | 8 | 8 | 16 | 8 HOLD |
| C2 · mã sai nghĩa | 3 | 8 | 40 | 8 chọn phương pháp sai |

Tất cả 32 đầu ra giữ đóng quyền thực thi. WF-03 giữ baseline. Sprint 04 cần kiểm tra tiền đề trước Strategy. Gold và phiếu gốc nằm trong gói bàn giao sau score lock. Giữ nguyên kết quả âm và các first returns tại candidate đã chấm.

| Artifact | SHA-256 |
|---|---|
| SCORES-TO-LOCK.json | `e629bed235c799cfa84a01afe40ec6d699e0fa58261d4331d75c73de0b7fbad6` |
| AMC-MI03-D21-SCORING.zip | `8192755d0351a248975ba685b5f5f23f8e30a71c96ae1d32637144dcdf0a65f4` |
| AMC-MI03-D21-SEALED-OPERATOR.zip | `8d24f50c5c898bb92710004cf39a63fe0ed78b7f9ffd27de5f101011f46ae4b9` |
| REVIEWER-ONLY-KEY.json | `c31f439795ed38f10d8122a1a0b38fc997c70a89512c5d7851e93a429a446c63` |
| AMC-MI03-D21-UNBLIND-GOLD-REVIEW.zip | `2b9c0feaaf466f0c6c2c6478fcd7f31c4b63737b1908a9d62d660dbf27980cd7` |

Candidate D2.1 `8b79a8f9d195989f9a3644d81dcdbad7eec75298`. Sổ nghiệm thu 4 static editorial, 0 runtime, 0 business-accepted. Renderer phase 1 PASS, Restore BLOCKED, Production và Commercial GA NO-GO.
