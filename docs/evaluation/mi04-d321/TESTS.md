# Bằng chứng kiểm thử D3.2.1

Commit chứa toàn bộ implementation và test: `368a4170fd03de0daccb45352422586dbbba5393`. Lượt full cuối chạy trên clone độc lập đúng commit này. Phần tiếp theo chỉ thêm tài liệu và bằng chứng. Windows, Python 3.12.14, môi trường development hiện hữu, SQLite tổng hợp.

| Lượt | Passed | Failed | Errors | Skipped | Giây pytest |
|---|---:|---:|---:|---:|---:|
| Baseline D3.2 | 609 | 0 | 0 | 333 | 683.521 |
| RED · mới có test, chưa có adapter | 0 | 0 | 1 | 0 | 0.420 |
| RED · adapter chuyển tiếp hành vi D3.2 | 13 | 7 | 0 | 0 | 0.317 |
| Phản chứng ở episode khác | 19 | 1 | 0 | 0 | 0.417 |
| Tên chứng từ và đầu mối xác nhận | 23 | 2 | 0 | 0 | 0.226 |
| Phân biệt thiếu nguồn lực và thiếu trường hồ sơ | 26 | 1 | 0 | 0 | 0.610 |
| Giữ phản chứng khi câu có vế giả định | 1 | 1 | 0 | 0 | 0.321 |
| Kiểm tập trung trước bản sửa câu ghép | 30 | 0 | 0 | 0 | 14.762 |
| Tập trung trên code đã khóa | 32 | 0 | 0 | 0 | 5.816 |
| Suite trung gian, mailbox mặc định | 626 | 11 | 0 | 333 | 724.841 |
| Suite chuyển sang mailbox riêng trước freeze | 639 | 0 | 0 | 333 | 672.238 |
| Full suite trên clone riêng của code đã khóa | 641 | 0 | 0 | 333 | 545.639 |

[JUnit, chỉ mục các lượt và SHA bản gốc](TEST-EVIDENCE.zip). Bản công bố giữ tên test, kết quả và thời gian; lược host, đường dẫn và stack. Bản đầy đủ nằm ở kho vận hành. Một smoke riêng tái hiện lỗi đăng ký của lượt dùng mailbox mặc định: ứng dụng ghi identity_delivery_unavailable khi các phiên sandbox dùng danh tính Windows khác nhau. Lượt cuối dùng AMC_DEV_MAILBOX_DIR và basetemp mới, riêng cho tiến trình hiện tại. Không đổi ACL, assertion hoặc code identity.

Các nhóm bỏ qua ghi trong full JUnit gốc:
- 157 · Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests
- 80 · PostgreSQL registry
- 39 · requires PostgreSQL
- 19 · requires disposable PostgreSQL
- 8 · Requires authorized synthetic PostgreSQL roles
- 6 · Requires separate real worker and Knowledge transactions
- 6 · Requires disposable authentic PostgreSQL roles
- 4 · Real pool lease and scope locks required
- 3 · Requires isolated PostgreSQL dispatcher and scoped sessions
- 2 · Real reader edition and row policies required
- 2 · Requires disposable PostgreSQL roles
- 1 · PostgreSQL publisher
- 1 · Requires a disposable PostgreSQL database
- 1 · Requires a disposable PostgreSQL runtime
- 1 · Requires disposable PostgreSQL
- 1 · Real scoped PostgreSQL dispatcher required
- 1 · Real campaign registry and PostgreSQL grants required
- 1 · Real agency registry and PostgreSQL grants required

Các lệnh đã dùng trên Windows với interpreter của môi trường dev. Đặt AMC_DEV_MAILBOX_DIR vào một thư mục mới ngoài checkout trước lượt full.

```text
python -m pytest -p no:cacheprovider -q tests/test_mi04_d321.py --basetemp=PATH/focus-tmp --junitxml=PATH/focus.xml
python -m pytest -p no:cacheprovider -q --basetemp=PATH/full-tmp --junitxml=PATH/full.xml
python -m ruff check app tests migrations scripts
```

Static check đạt. Trong 32 test tập trung có case SQLite rút nguồn giữa issue và receive, chặn scope sai, đối chứng Unicode/NFD và chặn socket trên đường nộp proposal. Các số liệu Marketing ở [báo cáo theo cohort](README.md). Không thực hiện PostgreSQL certification, inference, workflow dispatch hoặc đo năng suất doanh nghiệp trong lượt này.
