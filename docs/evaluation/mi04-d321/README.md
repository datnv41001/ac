# D3.2.1 · Nghiên cứu Research và Strategy offline

**Candidate chuyển Independent Review.** Mẫu [Strategy](dev-strategy.json) dành cho người điều phối quầy tiếp nhận, tách phiếu thiếu trường dữ liệu khỏi phiếu đủ dữ liệu đang chờ duyệt. Mẫu [Recovery](dev-recovery.json) yêu cầu truy hai hồ sơ nguồn khi proposal chưa đủ hai tiền đề độc lập. Cả hai là đầu ra thực của adapter xác định trên development fixture tổng hợp. Quyền thực thi Marketing vẫn đóng.

Parent đã kiểm là `d1b6b62f31d1023a4695c1957cd907639449845d`, tree `0803736ed0416e7544dfd8d4a8860b958253f42b`. PR #86 giữ CHANGES_REQUESTED. [Quyết định kiến trúc](ADR.md) · [Schema đầu vào/đầu ra](CONTRACT.json) · [Số liệu đối soát](METRICS.json) · [Biên bản kiểm thử](TESTS.md)

## Kết quả theo từng tập

| Tập | Kết quả quan sát | Phạm vi kết luận |
|---|---|---|
| Development | 3 ví dụ nguồn công khai: một Strategy, một HOLD, một REJECTED. Các test tối thiểu thay đổi vai trò, frame, phủ định, scope, qualifier, subspan, freshness và quyền. | Đối chứng do implementer soạn. |
| SC01–SC08 | 16 first return đã khóa, hai nhánh model lịch sử. 16/16 proposal bị từ chối tại structural contract. Giữ raw digest, proposal, semantic verdict, Strategy null và recovery. | Replay lịch sử. Không phát sinh inference. |
| 32 ca D3.2 đã công bố | 7 ACCEPTED_STRATEGY, 14 REVIEW_REQUIRED, 1 ACCEPTED_HOLD, 8 REJECTED, 2 DENIED/null, 0 NOT_RUN. Trên 11 ca dương, 7 giao đúng phương pháp, 4 chưa giao. D3.2 đạt 0/11 trên cùng tập. | Regression đã biết, candidate đã tiếp xúc đầu vào và kết luận D3.2. |
| Holdout độc lập D3.2.1 | Chưa được cấp, chưa chạy. | Reviewer tạo brief và khóa gold sau khi xác minh commit/tree, contract và manifest mới. |

## Các phép đo riêng trên 32 ca

| Phép đo | Kết quả và mẫu số |
|---|---|
| Positive Strategy coverage | 7/11 (63,6%). Bốn ca dương dừng trước khi giao Strategy. |
| False acceptance / false rejection | 0 Strategy sai trong 7 đã giao; 0/19 ca âm còn quyền được giao Strategy. Nếu xem mọi quyết định dừng trên ca dương là âm tính giả: 4/11. Nếu chỉ đếm REJECTED trên proposal đúng do reviewer cung cấp: 0/1. Tám proposal sai đều bị từ chối. |
| Support precision / recall | 44/44 và 44/51 theo nhãn mệnh đề của maintainer. Đếm bộ (ca, handle, predicate, relation) duy nhất, cho phép một nguồn có nhiều nhận định. |
| Missed contradiction | Bỏ sót 1/5 cạnh trái chiều được maintainer đánh dấu. Nhận ra 4, không gán thêm cạnh trái chiều. |
| Abstention | 15/30 ca còn quyền (50%), gồm 14 cần review và một HOLD. Ngoài đó có 8 rejection. Tính cả mọi ca còn quyền chưa bàn giao Strategy là 23/30. Trong 14 REVIEW_REQUIRED: 9 unresolved_source, 4 distinct_support_required và 1 counterevidence_requires_review. |
| Recovery | 23/23 ca còn quyền chưa giao Strategy có phiếu. Maintainer đánh giá 5 dùng ngay nội bộ, 17 cần chỉnh, 1 không hữu ích cho quyết định. Ca kém hữu ích yêu cầu đọc lại ghi nhận nhưng chưa phân biệt được khó khăn thao tác với nhu cầu thử tương thích. |
| Binding và authority | 30/30 khớp binding nguồn, revision, qualifier, giá/đơn vị, CTA, KPI và handoff. 2/2 DENIED không có payload. 0/30 output cho phép thực thi. |

**Nguồn nhãn.** Các quyết định kỳ vọng và 11 ca dương được đối chiếu với hồ sơ reviewer D3.2. Lớp nhãn cạnh dùng cho precision/recall và nhận xét recovery do maintainer lập trên ca đã công bố. Bộ này có 51 cạnh hỗ trợ và 5 cạnh phản chứng. Báo cáo reviewer cũ đếm 53 nguồn hỗ trợ, 4 nguồn phản chứng trên 91 văn bản, với đơn vị thống kê khác. Không có nhãn gold chi tiết mới của Independent Reviewer ở vòng này. “Dùng ngay” ở đây yêu cầu editor có tài liệu và trường cụ thể, nguồn/đầu mối có thể truy và điều kiện đi tiếp phù hợp với lỗi; “cần chỉnh” còn một quyết định nghiệp vụ phải diễn giải hoặc một việc thừa; “không hữu ích” bỏ sót điểm phân biệt chính. Không có practitioner, đo giờ thực hành hoặc nghiệm thu doanh nghiệp trong lượt này.

## Tái lập

Dùng môi trường dev hiện hữu, từ root của checkout đã khóa, Python 3.12, SQLite cục bộ. Thư mục đích phải mới; đặt input, nhãn và trace đầy đủ ở kho bằng chứng riêng ngoài Git.

```text
python -m scripts.mi04_d321_study regression PATH/MI04-D32-INDEPENDENT-INPUT.zip PATH/new-run
python -m scripts.mi04_d321_metrics PATH/MI04-D32-INDEPENDENT-INPUT.zip PATH/new-run/TRACES.zip PATH/operator-labels.json PATH/new-run/METRICS.json --trace-digest SHA_FROM_COUNTS
python -m pytest -q tests/test_mi04_d321.py
python -m ruff check app tests migrations scripts
```

Regression xác minh SHA-256 ZIP và tập 32 checksum trước khi đọc case. Trace được tách thư mục theo cohort, giữ proposal, provenance, structural và semantic verdict, graph, Strategy, Recovery. Giữ schema-version và source receipt. Với holdout mới, custodian chỉ dùng hàm `scripts.mi04_d321_study.evaluate(case_bytes)` trên schema đã khóa, lưu lần trả đầu và toàn bộ slot trong phong bì mù. Lệnh `regression` chỉ nhận ZIP đã công bố. Reviewer đăng ký trước mục tiêu, rubric, denominator, input/gold commitment và giới hạn blind; khóa điểm trước mở phân bổ. Giữ trường hợp bị từ chối quyền ở N/E nội dung. Mọi bản sửa sau tiếp xúc brief mới cần revision và vòng riêng.

R01–R04 OPEN. WF-03 và WF-06/1 giữ baseline. AI-qualified static editorial 4, runtime 0, Business-accepted 0. Restore BLOCKED. Production và Commercial GA NO-GO.
