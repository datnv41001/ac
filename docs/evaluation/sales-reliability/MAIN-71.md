# Chứng nhận main sau PR #71

**PASS kỹ thuật nội bộ.** Đã kiểm main, head, trial và chín job của candidate trước merge. Merge lúc 19:17:27 ngày 29/11/2026 (UTC+7). Cả 57 blob trong manifest đã được đọc lại qua GitHub tại merge SHA và đối chiếu SHA-256. [PR #71](https://github.com/datnv41001/ai-company/pull/71) · [Lượt CI duy nhất trên main](https://github.com/datnv41001/ai-company/actions/runs/46261488451)

| Đối tượng | SHA |
|---|---|
| Main | `88af810a71363b3a1e06e1ded04dfbc3598c2da7` |
| Parent 1, main trước merge | `3d56073fafeb9d5bd5f39843fc74e11bc378fdab` |
| Parent 2, approved head | `4c404ae2e718d4cc6e5cac0bf4188c49e1c91a0e` |
| Trial đã duyệt | `30d0fc79ba54ef175a3c5bec65dd0d7f1eb9f6e2` |
| Tree chung của head, trial và main | `1f785a489e3f5e9327a915cb9ccb6505e61a9db5` |
| SHA-256 manifest | `4e620cb9edf4b139c2fdd698c5d06617b595a3e10af248d991b3d5f70dfe83be` |

Attempt 1 đạt 3/3 job bắt buộc. Full regression có 836 đạt, 2 skip, gồm đủ 12 ca qualification mới. Guide Chromium đạt 2/2. PostgreSQL nâng 22 baseline lên core v26 và khôi phục khớp 34 bảng, 8 guide cùng authority fence. Ca Sales lịch sử trên Linux đạt trong bộ chung; JUnit chỉ ghi kết quả testcase, không cung cấp mốc sự kiện cho một inquiry. [JUnit](https://github.com/datnv41001/ai-company/actions/runs/46261488451/artifacts/15311425114) · [Ảnh và receipt](https://github.com/datnv41001/ai-company/actions/runs/46261488451/artifacts/15310464913) · [Log PostgreSQL](https://github.com/datnv41001/ai-company/actions/runs/46261488451/job/141341972050)

Job Qwen chạy 474 giây trên runner loopback. Smoke một campaign ghi 4 attempt. Trong nhóm campaign, 35/38 stage đạt ngay lần đầu, 0 runtime retry, 10767 token vào và 3517 token ra. Outcome {"ok": 35, "recipient_revoked": 3}. Có 3 usage chưa xác nhận. Các journal theo run ID ghi 0 USD phí provider; chi phí runner thực trả chưa có số đo. Nhóm campaign, named journal và phép đo hai slot có phạm vi riêng. Optional matched-model đã skip. [Tài nguyên, trạng thái từng job và artifact](main-ci.json)

Bằng chứng này thuộc merge #71. R70-01 vẫn mở; R70-02 và phần checkpoint của R70-03 đã đóng trong phạm vi đã kiểm. R71-01/P2 và R71-02/P3 vẫn mở. Khi cutover Guide, dừng ghi, drain request, thay đủ writer và frontend rồi kiểm approve, return và historical replay trước khi mở lại. Mixed-version rolling deployment, practitioner acceptance, production và Commercial GA chưa được nghiệm thu.
