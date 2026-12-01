# AMC-MI04-D32-OFFLINE-01 · Bàn giao nghiên cứu

## Quyết định D3.1

Product Owner giao lưu kết luận Independent Reviewer và duyệt riêng phạm vi D3.2 offline trong phiên tiếp quản ngày 1/12/2026. Báo cáo, scorecard, first return và log seal nằm trong [handoff của reviewer](MI04-D31-REVIEW-HANDOFF.zip) và [bằng chứng H/A/B](MI04-D31-FINAL-EVIDENCE.zip). [Quyết định nguyên bản](MI04-D31-FINAL-REVIEW.md) bao gồm các giới hạn kiểm chứng provenance. Hai parent của main tại thời điểm tiếp quản là `f43c34da1e4a1c352eb38397eabd6e59006a11bd` và `2750b90bd6b3aaf05436adeea1ed157a365012ca`. Base `9d456b213f9723ae31a714e6d409cc8f49ee3f70`, tree `09accf66a1123969a10718bedb65da5a933c6052`.

| Phép đối chiếu | Kết quả khóa |
|---|---|
| ZIP handoff | SHA-256 `38248ce1e845750d00788e58f88c179e372638e7ce413803eb5a64b58fd27a98`, 5/5 thành viên có tên trong manifest |
| Gói H/A/B | SHA-256 `505a07250eaeeb8a6bcdd813504680a543ae1c8c5469145d73e139b21292df46`, 28/28 mục. Seal tái lập nguyên byte H, A, B. |
| Raw có chấm mù | A 21/80, B 23/80. A cao hơn ở 3 ca, B ở 3 ca, hòa 2 ca. H chưa được chấm theo rubric này. |
| Thực thi và nội dung | COMPLETE, 24/24 receipt. Strategy 0/24, chất lượng assembled N/E. Model qualification FAIL. So sánh ưu thế A/B INCONCLUSIVE. |
| Chi phí | Ledger provider 0 USD. Thiếu hóa đơn runner và số đo công lao động. Chưa tính được chi phí cho một Strategy được tiếp nhận. |

Reviewer xác nhận cả 16 từ chối A/B có căn cứ trên first return. Rủi ro từ chối nhầm được tái hiện ở đối chứng. SC01 có quan sát về kết nối **đã kiểm**, làm giảm căn cứ cho giả thuyết còn cần xác minh ở đúng lần đó. Giữ nguyên điểm đã khóa. MI04-D31-R01–R04 đều OPEN cho Independent Reviewer. Sổ nghiệm thu vẫn 4 static editorial, 0 runtime, 0 business-accepted.

## Candidate D3.2

Phạm vi và quyền nghiệm thu nằm trong [task 15 trường](AMC-MI04-D32-OFFLINE-01.md). [Quyết định kiến trúc](ADR.md) nêu cả đường đọc manifest và ranh giới thử nghiệm. [Contract JSON](CONTRACT.json) chứa schema đầu vào, proposal, kết quả và gói chấm.

| Công việc cho người dùng | Bằng chứng mở được |
|---|---|
| Research lead truy vết giả thuyết về hồ sơ thiếu dữ liệu hoặc thiếu xác nhận | [Strategy trên development fixture](dev-strategy.json). Mỗi nhánh có span, hành động soạn phiếu, câu hỏi và điều kiện xem lại. |
| Editor nhận đầu việc khi proposal thiếu nguồn | [Recovery trên development fixture](dev-recovery.json). Xác minh trường còn thiếu hoặc người duyệt, giữ điều khoản thương mại và KPI theo snapshot. |
| QA kiểm sự khác nhau giữa chủ động dừng và một proposal bị từ chối | [HOLD có chủ đích](dev-hold.json). Mỗi trạng thái ghi provenance và kết quả giao Strategy riêng. |
| Đối chiếu lịch sử với D3.2 | [16 bản replay](SC01-SC08-recovery.json) và [8 baseline đã tính lại](comparator.json). Archive cho phép đọc dữ liệu tổng hợp đã seal. Không suy từ đó ra quyền đọc workspace hôm nay. |

16/16 raw gốc A/B dùng contract D3.1. D3.2 giữ nguyên dữ liệu đầu vào khi kiểm schema. Các raw này không cung cấp span ID theo schema mới. Hồ sơ giữ riêng lý do validator cũ, trạng thái từ chối D3.2, Strategy null và phiếu recovery cho từng vị trí. Đây là kiểm thử đường xử lý sau lỗi. Khả năng hiểu tiếng Việt tự do, độ hữu ích đối với người dùng và mức giảm rework cần bằng chứng khác.

| Tập | Strategy | HOLD được nhận | Proposal bị từ chối | Recovery | Chất lượng recovery / tiếp nhận |
|---|---:|---:|---:|---:|---|
| 16 raw lịch sử A/B qua contract D3.2 | 0 | 0 | 16 | 16 | Chờ reviewer / 0 bằng chứng doanh nghiệp |
| 3 ví dụ development liên kết ở trên | 1 | 1 | 1 | 2 | Chưa chấm độc lập |
| Independent holdout | Chưa chạy | Chưa chạy | Chưa chạy | Chưa chạy | Reviewer chưa cấp gói/commitment |

## Tái lập

Chạy từ root research checkout với môi trường dev của AMC. Cần thư mục bằng chứng mới bên ngoài checkout. Dùng Python thường, bật assertion. Các lệnh ghi output từ chối ghi đè file đã tồn tại.

```text
python -m scripts.mi04_d32_study schema ../evidence/contract.json
python -m scripts.mi04_d32_study replay ../evidence/replay.json
python -m pytest -q tests/test_mi04_d32.py tests/test_mi04_d32_manifest.py tests/test_mi04_d32_study.py
python -m pytest -q --basetemp=../evidence/unique-pytest-tmp
python -m ruff check app tests migrations scripts
```

Để tái lập baseline D3, cung cấp thư mục Git blob nguyên byte tại `782f2ed6115a36cbfb7945d70da26f9ab7ba9794` đã lưu trước đó, rồi chạy `python -I scripts/mi04_d32_comparator.py FROZEN_D3 ../evidence/comparator.json`. Script dùng hàm assemble xác định của harness trên main và so toàn bộ object với baseline trong gói đã khóa. Để kiểm lại cuộc nghiên cứu cũ, giải nén script verifier của reviewer từ handoff vào nơi lưu evidence và chạy lệnh trong phần Reproduction của báo cáo gốc.

Xem [kết quả RED/GREEN và giới hạn](TESTS.md), [manifest candidate](MANIFEST.json) và [protocol cho reviewer](HOLDOUT.md). Candidate SHA/tree và digest manifest được ghi ngoài commit tại draft PR để tránh tự tham chiếu. Rollback bằng cách trở về base của research checkout. Các entry point sản phẩm, schema DB và quyền môi trường giữ nguyên.

**Câu hỏi phản biện.** Ở ca nào một điều kiện thương mại có thể bị đọc nhầm thành quan sát người mua? Hai tình huống nào cùng cần HOLD nhưng đòi hỏi hai phiếu thu thập chứng cứ khác nhau? Reviewer chấm riêng hành động mà editor thực sự làm được và phần cần đối chiếu thêm.
