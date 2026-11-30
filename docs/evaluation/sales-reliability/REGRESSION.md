# Regression cục bộ trên candidate Sales

Windows, PostgreSQL 16.16 trong database tổng hợp riêng, core v26. Pytest thu 840 ca. **838 đạt, 2 skip, 0 failure, 0 error.** Một lượt full regression bao gồm cả hai kiểm thử PostgreSQL mới. [JUnit của candidate](full-regression.xml)

| Test trong lượt full | Kết quả |
|---|---|
| `tests.test_guide_dispatcher_restart::test_revoked_report_survives_interrupted_consume` | passed |
| `tests.test_production_studios::test_restricted_production[False]` | passed |
| `tests.test_sales_journey_reliability::test_scoped_rfq_from_marketing_to_sales_acceptance` | passed |

Ruff đạt cho app, tests, migrations và scripts. Full suite chạy bằng `python -m pytest -q -p no:cacheprovider --junitxml=candidate.xml` trong cấu hình PostgreSQL thử nghiệm. JUnit bàn giao giữ tên ca, outcome, thời gian và thống kê; bỏ hostname, traceback và tham số môi trường. SHA-256 của tệp XML trước khi bỏ thông tin máy là `0f4ccb43ae4084bf3a81e8a1e1cfa8a8a779d1e207f9e350424acc637edf1060`.

Đây là lượt thứ năm trên Windows chứa testcase lịch sử. Bốn lượt chuyên biệt và đối chứng có chủ ý được hạch toán riêng. Kết quả trên Linux dùng CI đã được duyệt của merge #71. Bản Sales chỉ gửi draft để Independent Review; cần phê duyệt riêng trước CI có Qwen cho bản này. [Chẩn đoán R64-02](diagnostic/README.md) · [CI main](MAIN-71.md)
