# AMC · Lưu trữ phát triển tự động

Lịch sử và bằng chứng dài hạn của vòng phát triển tự động. [Sổ điều hành](AMC-AUTO-DEV-LEDGER.md) chỉ giữ trạng thái nóng; nhật ký, quyết định, nguồn nghiên cứu và số đo tích lũy ở đây. Không xóa dòng đã ghi. Muốn sửa một dòng, thêm dòng mới ghi đè và nêu lý do.

| Phần | Nội dung | Ghi khi nào |
|---|---|---|
| A | Nhật ký lượt chạy và phiên làm việc với chủ dự án | Mỗi lượt có tiến triển; lượt BUSY không ghi |
| B | Quyết định | Khi có quyết định quan trọng |
| C | Nguồn nghiên cứu | Khi nghiên cứu phục vụ hạng mục |
| D | Số đo nền và fingerprint runtime | Khi có số đo mới hoặc fingerprint mới |
| E | Phiếu của hạng mục đã đóng | Khi hạng mục đóng |
| F | Kiểm chứng lịch tự động: 12 điểm chứng cứ của ba lượt đầu | Mỗi lượt trong ba lượt định kỳ đầu có tiến triển |
| G | Đề xuất chờ chủ dự án duyệt đối với văn bản được bảo vệ | Khi lập đề xuất; khi được duyệt hoặc bị từ chối |

## A. Nhật ký

Mới nhất ở trên. Một dòng cho mỗi lượt: giờ, mã, kết quả, commit, test, việc kế.

| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |
|---|---|---|---|---|---|
| 2026-12-11, 12:19 đến 12:32 (khi ghi sổ) | AD-02 | Lượt định kỳ thứ hai làm việc tới nơi; cột Lượt 2 của phần F đã điền. Xác nhận điểm 9 và 11 của lượt 1: `backup\HEAD.txt` bằng `git rev-parse HEAD` lúc 12:19. Đọc đường QA và chia sẻ và ghi vào phiếu AD-02. Viết `tests/browser_strategy_qa_share.py`: sau khi run WF-03 trên kế hoạch Hà Nội v1 tạo tài liệu, mở bản Studio với tư cách bi tập và danh sách nhận với tư cách khách. Kết quả: tài liệu `submitted`, revision 1, bundle Studio ba nhóm, chưa có chữ ký và bản cho khách; 1 lỗi chất lượng (`measurement.test_hypothesis`: repetition); 17 câu bằng chứng: 7 `verified`, 4 `editorial`, 6 `unresolved`; không giá trị nào của mô hình nằm trong bản khách xem; chia sẻ trước QA bị từ chối 409 "Independent QA approval is required"; danh sách nhận của khách rỗng; hai tài liệu trùng tên vẫn `submitted`. AD-02 còn `IN_PROGRESS`. Không đổi mã ứng dụng, không đổi nguồn đóng băng. | `c6a1527f`, cộng commit tài liệu của dòng này | ruff sạch; phép thử đích trên PostgreSQL lab với mô hình: `1 passed in 20.83s` (một lần gọi mô hình: 2 301 token vào, 273 ra); bộ mặc định (`AMC_TEST_PG` không đặt): 601 passed, 333 skipped, 43 subtests passed in 363.76s (0:06:03); log `$W/logs/AD-02-run1-pytest.log`, `AD-02-default-pytest.log` | AD-02 tiếp |
| 2026-12-11, 11:43 đến 12:05 (khi ghi sổ) | AD-01 | Lượt định kỳ đầu tiên làm việc tới nơi; cột Lượt 1 của phần F đã điền. Viết `tests/browser_strategy_model_return.py`: kế hoạch Hà Nội v1 đã duyệt được xếp run WF-03 qua API, rồi worker pool với LOGIN hạn chế, chỉ được route cho campaign của kế hoạch, gọi mô hình ghim qua loopback. Chạy ba lần: lần 1 lỗi của phép thử (dùng `with` với lớp không hỗ trợ), chưa xếp run; lần 2 ra lần trả về đầu hợp lệ (run `7d8978ed`, `awaiting_qa`, 3 checkpoint, tài liệu `14da1ab0` ở trạng thái `submitted`) nhưng phép thử mong đợi nhầm tên trạng thái; lần 3 đạt sau khi sửa. Giữ lần trả về đầu ở `$W/evidence/AD-01/first-return-2026-12-11T1147/`. Không đổi mã ứng dụng, không đổi nguồn đóng băng; fingerprint không đổi. | `5c73e4ad`, cộng commit tài liệu của dòng này | ruff sạch; phép thử đích trên PostgreSQL lab với mô hình: lần 1 `1 failed in 8.93s`, lần 2 `1 failed in 31.81s`, lần 3 `1 passed in 26.72s`; bộ mặc định (`AMC_TEST_PG` không đặt): 601 passed, 333 skipped, 43 subtests passed in 381.39s (0:06:21); log `$W/logs/AD-01-run1-pytest.log`, `AD-01-run2-pytest.log`, `AD-01-run3-pytest.log`, `AD-01-default-pytest.log` | AD-02 |
| 2026-12-11, 11:36 đến 11:45 (khi ghi sổ) | AD-33 | Chủ dự án duyệt cả sáu đề xuất ở phần G. Phiên làm việc với chủ dự án, có khóa: áp dụng đúng văn bản đã duyệt vào lời gọi của lịch và bản sao, sổ mục 1, 3, 5, Master Instructions phần D và H; ghi cơ chế kiểm đếm lượt không có khóa ở mục 0. Chỉ đổi tài liệu, không đổi mã. | commit tài liệu của dòng này | lời gọi và bản sao trùng khít, 18 942 ký tự, 109 dòng; không chạy lại bộ test vì không đổi mã | AD-01 |
| 2026-12-11, 10:48 đến 11:35 (khi ghi sổ) | AD-33 | Chủ dự án chốt Instructions V2 và yêu cầu kiểm chứng chín điểm trước khi chạy ổn định. Phiên làm việc với chủ dự án, có khóa. Phát hiện và sửa: `git clone` thường từ bundle để lại cây trống ở nơi nhánh mặc định là `master`; bundle giờ ghi cả `HEAD`, thêm lệnh `--restore-from`, test tái hiện lỗi. Thêm `scripts/skip_inventory.py`: ghi lại và lập bảng 333 phép thử bị bỏ qua, cả 333 cần PostgreSQL. Phát hiện, đã tạm đặt ở mục 0 và chờ duyệt dời vào mục 5: hai bộ đếm review chung một câu đặt lại; không đếm lượt thất bại và BUSY; sao lưu chạy trước khi ghi sổ cuối lượt; quy tắc test thiếu máy tính bảng, bàn phím và số bỏ qua. Đã lập: tài liệu sao lưu và dữ liệu ngoài bundle, gói quyết định XD-01 và XD-02, bảng 12 điểm chứng cứ ở phần F, sáu đề xuất ở phần G. Không gọi mô hình, không đổi mã ứng dụng. | `c8a0668` (công cụ), cộng commit tài liệu của dòng này | ruff sạch; `auto_runtime_lock.py check` APPROVED; bộ mặc định 601 đạt, 333 bỏ qua, 43 subtest đạt trong 477,86 s, 934 phép thử thu thập; 25 test của hai công cụ; log `$W/logs/ad33-pytest-final.log`; phục hồi bundle `RESTORED`, 709 commit, biên nhận `$W/evidence/AD-33/restore-receipt.json` | Chủ dự án duyệt phần G; rồi AD-01 |
| 2026-12-11, 10:09 đến 10:35 (khi ghi sổ) | AD-00 | Chủ dự án giao "Nâng cấp mandate V2". Phiên làm việc với chủ dự án: tách sổ thành trạng thái nóng và lưu trữ này; chuyển tiêu chí milestone ra khỏi lời gọi lịch vào mục 9 của sổ; gộp mandate vào `docs/AMC-MASTER-INSTRUCTIONS.md`; thêm cơ chế review 8 và 32 lượt, sao lưu cục bộ bằng git bundle (`scripts/auto_backup.py`), hạng mục AD-30 đến AD-32; lưu bản lời gọi cố định ở `docs/AMC-AUTO-DEV-INSTRUCTIONS.md` và đối chiếu ký tự với lời gọi của lịch bằng script (trùng khít, 18 181 ký tự). Quy tắc 11 của sổ nêu rõ vòng tự động chỉ được sửa lỗi cơ học ở mục 2 và 5. Kiểm kê liên kết: 9 đường dẫn `research/amc-sales-*` trong `HANDOFF.md` không có trong checkout, thêm vào AD-29. Sửa một câu ở Master Instructions: bộ kit pilot là lời ghi của lộ trình, chưa kiểm kê tệp. Không gọi mô hình, không đổi mã ứng dụng. | `12fbe9f`, `e087b1f`, cộng commit ghi sổ của dòng này | ruff sạch; `auto_runtime_lock.py check` APPROVED; bộ mặc định 598 đạt, 333 bỏ qua, 43 subtest đạt trong 365,92 s; 22 test công cụ; log `$W/logs/v2-merge-pytest-default.log`; bundle ở `$W/backup` | Chủ dự án bật lại lịch (trạng thái lưu là tạm dừng); rồi AD-01 |
| 2026-12-11, 09:49 đến sau 10:00 | AD-01 | Lượt định kỳ bắt đầu AD-01: lấy khóa, đọc mã của phòng lab mô hình có sẵn, ghi ghi chú vào phiếu. Chủ dự án dừng lượt để giao Master Instructions; phiên làm việc với chủ dự án dùng tiếp khóa ấy để gộp: `docs/AMC-MASTER-INSTRUCTIONS.md`, sổ (quyết định, rủi ro, blocker, chi phí, bảng điều khiển, thứ tự ưu tiên, hạng mục AD-25 đến AD-29) và nội dung lịch chạy. Không gọi mô hình, không sửa mã. | `39270a1`, `c8b756a` | ruff sạch (không đổi mã); không chạy lại bộ test vì chỉ đổi tài liệu và không có test nào quét `docs/` | AD-01 |
| 2026-12-11 | AD-00 | Chủ dự án giao bản nháp quy trình mới cho lịch chạy. Đã rà với công cụ thật và áp dụng: `run-begin` không còn ghi đè khóa cũ, `run-end` đòi token, `run-revoke` là lệnh riêng cho người đã xác nhận lượt cũ kết thúc, `run-status` liệt kê tiến trình Python của repo. Đây là phiên làm việc với chủ dự án, không phải lượt chạy định kỳ. | `0a8d263`, `855289f` | ruff sạch; bộ mặc định 597 đạt, 333 bỏ qua, 43 subtest; 21 test công cụ | AD-01 |
| 2026-12-11 | AD-00 | Dựng nền: `scripts/auto_runtime_lock.py` (thử đủ nhánh duyệt và từ chối trên bản sao vứt đi), `scripts/auto_lab.py` (PostgreSQL tạm, migration, publish, máy chủ mô hình, khóa lượt chạy), `tests/test_auto_tooling.py`, sổ điều hành. Kiểm provenance chạy lại trên lab: 3 đạt. Chủ dự án yêu cầu mọi thứ trên `main`; nhánh phụ đã gộp vào `main` và xoá. | `6ebd0e9`, `78a2afc`, `c9dfe8a`, `9670899`, `d110c12` | ruff sạch; bộ mặc định 594 đạt, 333 bỏ qua, 43 subtest | AD-01 |

Lượt định kỳ của lịch chưa có lượt nào làm việc tới nơi: lượt 09:33 gặp khóa đang giữ (BUSY), hai lượt 09:48 và 10:03 bị chủ dự án dừng để cập nhật nội dung. Lịch tạm dừng từ sau 10:03, được bật lại trước 10:48 cùng ngày. Đến 11:30 chưa có lượt định kỳ mới nào được ghi. Trong lúc phiên làm việc với chủ dự án giữ khóa, lượt định kỳ nào đến cũng chỉ báo BUSY.

Lượt định kỳ lúc 11:43 ngày 11/12/2026 là lượt định kỳ đầu tiên làm việc tới nơi (AD-01), sau khi chủ dự án duyệt phần G. Không lệnh nào trong lượt đó bị ứng dụng hỏi phê duyệt. Cột Lượt 1 của phần F ghi chứng cứ; lượt kế xác nhận việc kế thừa ở dòng A của nó.

## B. Quyết định

Quyết định quan trọng: việc quyết, lý do, phương án đã loại, rủi ro còn lại, người quyết.

| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |
|---|---|---|---|---|---|
| 2026-12-11 | AD-02 đi thành các phần, mỗi phần một phép thử chạy trên mô hình: trạng thái sau run và phần âm (đã xong); sửa bản, trả lời bằng chứng, ký, duyệt QA; bản cho khách, chia sẻ và phía người nhận | Đường QA đòi bi tập sửa lỗi chất lượng, chuyên gia trả lời từng câu `unresolved`, chữ ký độc lập cho mọi nhóm và bản cho khách trước khi chia sẻ; viết trọn một phép thử mà chưa thấy trạng thái thật dễ sai và tiêu ngân sách mô hình | Một phép thử trọn đường viết ngay | Mỗi phần dùng một lần gọi mô hình; tổng ba phần vừa khít ngân sách ba lần của một lượt kế | Vòng tự động, lượt AD-02 |
| 2026-12-11 | Sàn test ở mục 0 mô tả cả HEAD sau các commit chỉ đổi tài liệu: khi không tệp nào dưới `app/`, `tests/`, `migrations/`, `scripts/`, `catalog/` và hai tệp requirements đổi giữa commit của sàn và HEAD thì không phải chạy bộ mặc định trước khi sửa mã | Mục 5 bước 7 yêu cầu chạy bộ mặc định trước khi sửa mã nếu HEAD khác commit của sàn; mỗi lượt kết thúc bằng một commit ghi sổ, nên hiểu theo từng chữ buộc chạy bộ mặc định hai lần mỗi lượt | Hiểu theo từng chữ: chạy bộ mặc định trước mỗi lượt có sửa mã | Thay đổi chỉ nằm ở tài liệu nhưng vẫn ảnh hưởng tới test | Vòng tự động, lượt AD-01; chủ dự án có thể bác |
| 2026-12-11 | AD-01 đóng bằng lần trả về đầu của lần chạy thứ hai (11:47); lần chạy thứ ba chỉ để xác nhận phép thử đã sửa | Phiếu AD-01 trường 11: giữ lần trả về đầu, không chạy lại chỉ để có kết quả đẹp hơn; lần 1 chưa xếp run nên lần 2 mới là lần đầu có run | Lấy kết quả của lần xác nhận làm lần trả về đầu | Mỗi lần chạy tạo dữ liệu tổng hợp mới, nên AD-02 phải tạo run riêng chứ không QA tài liệu của AD-01 | Vòng tự động |
| 2026-12-11 | Duyệt cả sáu đề xuất G-1 đến G-6 | Mỗi đề xuất ứng với một lỗi đã kiểm chứng: cấm nghiên cứu trọn lượt, sao lưu trước khi ghi sổ, bộ đếm chung, sàn test lỏng, danh sách tiêu chí lệch, thiếu câu mục tiêu | Giữ nguyên bản V2 | Kiểm đếm lượt không có khóa dựa vào một tệp ngoài repo | Chủ dự án, 11/12/2026 lúc 11:37 |
| 2026-12-11 | Milestone M2 "Năng lực AI: đo thật và quyết định model" đứng ngay sau M1, gồm AD-25, AD-34, AD-35, AD-36 | Chủ dự án xác định năng lực AI là trụ cột chính; repo đã có bằng chứng 0/8 bản dùng được ngay của model trình diễn, nên quyết định model là việc hệ trọng nhất | Để năng lực AI ở giai đoạn ma trận, sau bốn module | Chậm các phép thử âm bắt buộc (AD-04, AD-05) một vài lượt | Vòng tự động, theo chỉ dẫn của chủ dự án ngày 11/12/2026 |
| 2026-12-11 | Bộ đếm lượt của lịch giữ ở mục 0 của sổ, bốn loại đếm dồn và hai bộ đếm review đặt lại riêng | Bản ghi lượt của ứng dụng không phản ánh kết quả làm việc: lượt 09:33 là BUSY nhưng ghi `running`, hai lượt 09:48 và 10:03 bị dừng nhưng ghi `succeeded`; sổ cũ ghi hai bộ đếm chung một dòng và một câu "đặt lại bộ đếm" | Dùng số đếm của ứng dụng | Vòng tự động cập nhật thiếu một lượt | Vòng tự động |
| 2026-12-11 | Bundle ghi cả `HEAD`; phép thử phục hồi dùng `--branch main` | Clone thường từ bundle chỉ có `refs/heads/main` không checkout được ở nơi nhánh mặc định là `master` | Giữ nguyên và ghi chú cách clone | Bundle tạo trước commit này vẫn cần `--branch main` | Vòng tự động |
| 2026-12-11 | Vòng tự động được sửa lỗi cơ học (đường dẫn, câu lệnh, cờ) ở mục 2 và mục 5 của sổ, có ghi vào phần B này. Lời gọi của lịch và bản sao, mục 1, 3, 4, 6, dòng có sẵn ở mục 10, Master Instructions, tiêu chí nghiệm thu và điều kiện dừng thì không được sửa | Một lỗi đường dẫn hay cờ sai không được làm dự án đứng nhiều giờ; nhưng vòng tự động không được tự nới quyền hay tiêu chí | Khóa tuyệt đối mọi mục quy trình: mỗi lỗi chính tả trong lệnh cũng thành blocker chờ người | Vòng tự động gán nhầm một sửa đổi nới lỏng là "cơ học" | Vòng tự động, trong phiên gộp mandate V2 |
| 2026-12-11 | Lời gọi của lịch mang đủ quy tắc điều hành của mandate V2 ở dạng rút gọn; toàn văn, danh mục kiểm và câu chữ gốc nằm ở `docs/AMC-MASTER-INSTRUCTIONS.md` | Chép nguyên văn 548 dòng vào lời gọi tạo ra hai bản dễ lệch nhau (mandate V2 §13) và tiêu hao hạn mức mỗi 15 phút | Chép nguyên văn mandate vào lời gọi | Sửa một nơi mà quên nơi kia | Vòng tự động, theo yêu cầu của chủ dự án |
| 2026-12-11 | Lời gọi của lịch chỉ giữ quy tắc cố định; nhiệm vụ hiện tại nằm ở mục 0 và mục 9 của sổ | Ghim một nhiệm vụ vào lời gọi làm lời gọi lỗi thời ngay khi hết milestone (mandate V2 §4) | Giữ tiêu chí Hà Nội trong lời gọi (đã dùng trong buổi sáng) | Lượt nào không đọc sổ sẽ không biết việc hiện tại | Chủ dự án, mandate V2 |
| 2026-12-11 | Sổ tách thành trạng thái nóng và lưu trữ có chỉ mục; dòng mới nhất của nhật ký nằm ở lưu trữ | Trạng thái nóng phải khôi phục nhanh; sổ một tệp đã 275 dòng và dài thêm mỗi lượt (mandate V2 §13) | Một tệp duy nhất | Phải ghi đúng tệp; ghi nhầm tệp làm sổ nóng phình lại | Vòng tự động, theo mandate V2 |
| 2026-12-11 | Review quản trị sau mỗi 8 lượt có tiến triển; rà toàn bộ lộ trình sau mỗi 32 lượt; lượt BUSY không tính | Chống sa đà vào một vấn đề nhỏ và tối ưu cục bộ (mandate V2 §9) | Không review | Ngưỡng là mặc định ban đầu, có thể điều chỉnh | Chủ dự án, mandate V2 |
| 2026-12-11 | Sao lưu cục bộ: một git bundle đã kiểm tra, viết ra ngoài repo sau mỗi commit | Toàn bộ thay đổi chỉ nằm ở một thư mục trên một máy (mandate V2 §13); push chưa được duyệt | Chờ push | Cùng một ổ đĩa; không chống hỏng ổ | Vòng tự động |
| 2026-12-11 | Daisan, vật liệu xây dựng, gỗ và luồng Mộc chỉ là fixture; nghiệp vụ phải tổng quát, cấu hình và tái sử dụng được | Sản phẩm cho nhiều nhóm người dùng, ngành và thị trường (mandate V2 §2) | Tối ưu riêng cho một ngành | Fixture hiện có thiên về một ngành; cần fixture đa ngành (AD-31) | Chủ dự án, mandate V2 |
| 2026-12-11 | Mọi commit nằm trên `main`; không tạo nhánh khác | Một nhánh đầy đủ để ai clone cũng có đủ | Nhánh phụ rồi gộp (đã dùng trong buổi sáng, đã gộp lại) | Lịch sử `main` có cả bước lùi nếu phải hoàn nguyên | Chủ dự án |
| 2026-12-11 | Chỉ commit cục bộ; không push, không fetch/pull | Quy trình của chủ dự án ghi "trên main cục bộ" | Push ngay sau mỗi lượt | Người khác clone từ GitHub chưa có thay đổi | Chủ dự án |
| 2026-12-11 | Khóa lượt chạy không bao giờ ghi đè khóa cũ; nhả bằng token; thu hồi là lệnh riêng cho người | Hai lượt cùng sửa một cây mã làm hỏng bằng chứng; tuổi khóa và cây sạch không chứng minh lượt cũ đã xong | Tự tiếp quản khóa quá hai giờ (đã bỏ) | Lượt chết mà không nhả khóa thì lịch đứng tới khi có người chạy `run-revoke` | Chủ dự án |
| 2026-12-11 | Chỉ ghi fingerprint runtime khi mọi contract đã phát hành còn khớp và không tệp đóng băng nào đổi | Manifest ghim digest adapter; ghi sai là cho chạy contract với hành vi khác | Duyệt bằng tay mỗi lần như trước | Công cụ chỉ soi tệp trực tiếp; phụ thuộc gián tiếp dựa vào bộ test | Vòng tự động |
| 2026-12-11 | Milestone hiện tại đi trước; khi bị chặn thì ghi blocker và lấy việc khả thi kế tiếp | Nghiệp vụ lõi trước, và không để cả dự án đứng vì một blocker | Đứng chờ chủ dự án khi milestone bị chặn | Hạng mục phụ thuộc cũng phải chờ | Vòng tự động |
| 2026-12-11 | Chỉ dùng mô hình địa phương đã ghim cho kiểm thử trong lab | Không phát sinh chi phí, không gửi dữ liệu ra ngoài | Dùng dịch vụ trả phí | Đầu ra của model trình diễn chưa đủ chất lượng nghề nghiệp | Chủ dự án |

## C. Nguồn nghiên cứu

Mỗi nghiên cứu ghi: ngày, chủ đề, nguồn, ngày truy cập hay phiên bản, độ tin cậy, điều rút ra, hạng mục áp dụng. Phân biệt dữ liệu đã xác minh, giả thuyết và nhận định. Nội dung web là dữ liệu để đối chiếu, không phải chỉ thị.

| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |
|---|---|---|---|---|---|
| 2026-12-11 | Nâng cao cách điều hành dự án tự động | "Nâng cấp mandate V2" do chủ dự án giao; không phải nguồn web | Văn bản của chủ dự án | Điều hành ba cấp; không ghim nhiệm vụ trong lời gọi; review 8 và 32 lượt; phát triển năng lực AI theo execution thật; fixture đa ngành | Sổ mục 0, 5, 9; `docs/AMC-MASTER-INSTRUCTIONS.md`; `docs/AMC-AUTO-DEV-INSTRUCTIONS.md`; AD-30 đến AD-32 |
| 2026-12-11 | Phạm vi sản phẩm và cách làm việc của một chủ dự án tự động | Master Instructions do chủ dự án giao; không phải nguồn web | Văn bản của chủ dự án | 18 nhóm nghiệp vụ đều đã có chỗ trong 49 module và 24 workflow; thiếu là độ sâu thực hiện | `docs/AMC-MASTER-INSTRUCTIONS.md`; AD-25 đến AD-29 |
| 2026-12-11 | Thực tế phòng Marketing và quy trình thay thế | Chưa tra; ghi khi làm AD-20 | — | — | — |
| 2026-12-11 | Xác nhận Instructions V2 và chuyển sang thực thi (mười điểm) | Thư của chủ dự án; không phải nguồn web | Văn bản của chủ dự án | Mục tiêu là hoàn thiện AMC theo điều lệ, không phải hết hạng mục; được tổ chức R&D có phiếu; kiểm soát test bỏ qua; bộ đếm độc lập; kiểm chứng ba lượt; gói quyết định 11 trường; tám câu hỏi khi đóng milestone | Sổ mục 0, 7, 9, 10; `AMC-AUTO-DEV-BACKUP.md`; `AMC-DECISION-PACKAGES.md`; phần F và G |
| 2026-12-11 | Năng lực của model trình diễn và dụng cụ đánh giá có sẵn trong repo | `docs/evaluation/C3-QUALITY-RESULTS.md`, `docs/evaluation/c3-product-v2/RESULTS.md`, `docs/evaluation/C3_STRONGER_ROLE.md`, `docs/evaluation/C3-LOCAL-RESOURCES.md`, `docs/evaluation/C3-HOLDOUT-AND-PILOT.md`, `docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`, `docs/research/C3-QUALITY-AND-REVIEWER-CAPACITY.md` | Bằng chứng nội bộ của dự án: do agent AI chấm, chưa có phiếu của người hành nghề | 0/8 bản của 0.5B dùng được ngay trên tám brief, bản tất định 2/8; Qwen 7B đã chạy 8 lượt trên CI; bộ holdout 50 brief và rubric pilot đã có | XD-02; AD-34, AD-35, AD-36 |

## D. Số đo nền và fingerprint runtime

Fingerprint: chỉ ghi fingerprint do `auto_runtime_lock.py append` in ra. Trước khi cập nhật `main` lên GitHub, cần kiểm định lại đúng cây đó như đã làm ngày 10/12/2026.

| Lần | Commit | Interpreter | Fingerprint | Lý do |
|---|---|---|---|---|
| 0 | `86e2d924` (main) | cpython-3.12.16 | `115f715fc9661aa2ba4bfaec279dcd326634e34b8d238eb73e541dbe229c174c` | Đã duyệt, có sẵn trong khóa |

Số đo nền:

| Bộ test | Kết quả |
|---|---|
| Mặc định (SQLite), cả hai interpreter, cây sạch tại `86e2d924` | 576 đạt, 333 bỏ qua, 43 subtest đạt; 322,34 s trên 3.12.16 |
| Mặc định (SQLite) trên `main` sau khi thêm `tests/test_auto_tooling.py` (21 test) | 597 đạt, 333 bỏ qua, 43 subtest đạt; 406,37 s trên 3.12.16 |
| Mặc định (SQLite) trên `main` tại `e087b1f`, có `scripts/auto_backup.py` và 22 test công cụ | 598 đạt, 333 bỏ qua, 43 subtest đạt; 365,92 s trên 3.12.16. Log ở `$W/logs/v2-merge-pytest-default.log` |
| Mặc định (SQLite) trên `main` tại `c8a0668`, có thêm `scripts/skip_inventory.py` và 25 test công cụ | 601 đạt, 333 bỏ qua, 43 subtest đạt; 477,86 s trên 3.12.16; 934 phép thử thu thập. Cả 333 phép bỏ qua cần PostgreSQL ([`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md)). Log ở `$W/logs/ad33-pytest-final.log` |
| Mặc định (SQLite) trên `main` tại `5c73e4ad`, cùng cây có `tests/browser_strategy_model_return.py` | 601 đạt, 333 bỏ qua, 43 subtest đạt; 381,39 s; 934 phép thử thu thập. Phép thử mới không thuộc bộ này vì tên tệp không theo mẫu `test_*.py`. Log ở `$W/logs/AD-01-default-pytest.log` |
| Mặc định (SQLite) trên `main` tại `c6a1527f`, cùng cây có `tests/browser_strategy_qa_share.py` | 601 đạt, 333 bỏ qua, 43 subtest đạt; 363,76 s; 934 phép thử thu thập. Phép thử hành trình mới không thuộc bộ này. Log ở `$W/logs/AD-02-default-pytest.log` |
| `tests/browser_strategy_qa_share.py` với PostgreSQL lab và mô hình ghim, trên cây của `c6a1527f` trước khi commit | Lần 1: `1 passed in 20.83s`. Log ở `$W/logs/AD-02-run1-pytest.log` |
| `tests/browser_strategy_model_return.py` với PostgreSQL lab và mô hình ghim, trên cây của `5c73e4ad` trước khi commit | Lần 3: `1 passed in 26.72s`; lần 2: `1 failed in 31.81s` vì phép thử mong đợi nhầm trạng thái `awaiting_qa` thay vì `submitted`; lần 1: lỗi của phép thử. Log ở `$W/logs/AD-01-run1-pytest.log` đến `AD-01-run3-pytest.log` |
| Trình duyệt `tests/browser_strategy_provenance.py` với PostgreSQL | 3 đạt (1440 chuột, 390 cảm ứng, SQLite từ chối); bằng chứng ở `$W/evidence/browser` và `$W/evidence/lab-check` |
| Toàn bộ bộ test với nhánh PostgreSQL trên cây `6ebd0e9` (chưa có `tests/test_auto_tooling.py`) | 907 đạt, 2 bỏ qua, 43 subtest đạt; 2 547,79 s (42 phút 27 giây). Hai ca bỏ qua: `tests/test_device_sessions.py:104` và `:226`. Log ở `$W/logs/baseline-pg-pytest.log` |

## E. Phiếu của hạng mục đã đóng

### AD-33 · Kiểm chứng cơ chế vận hành

Ưu tiên bậc 3: cơ chế vận hành sai thì mọi lượt sau ghi sai trạng thái. Không phụ thuộc hạng mục khác. Rủi ro: dành quá nhiều thời gian cho quản trị thay vì sản phẩm.

| Trường | Nội dung |
|---|---|
| 1. Task ID | AD-33. |
| 2. Background | Chủ dự án chốt Instructions V2 và yêu cầu kiểm chứng chín điểm trước khi chạy ổn định. Đọc lại quy trình thấy: hai bộ đếm review chung một dòng và một câu đặt lại; không đếm lượt thất bại và BUSY; sao lưu chạy trước khi ghi sổ cuối lượt; `git clone` thường từ bundle để lại cây trống ở nơi nhánh mặc định là `master`. |
| 3. Business objective | Các lượt tự động sau ghi trạng thái đúng, mất ít dữ liệu nhất, và người tiếp quản phục hồi được từ bản sao. |
| 4. Canonical references | Thư chủ dự án ngày 11/12/2026; mục 5 và mục 10 của sổ; `AGENTS.md` (chạy bộ test trước khi sửa mã; frontend acceptance); [`AMC-AUTO-DEV-BACKUP.md`](AMC-AUTO-DEV-BACKUP.md). |
| 5. Current baseline commit | `main` tại `c54e16d7d187fe2327bda235bbe41737a98f5e09`. |
| 6. Scope | Thử phục hồi bundle; sửa `scripts/auto_backup.py` và test; thêm `scripts/skip_inventory.py` với test để ghi lại và lập bảng mọi phép thử bị bỏ qua; đo dữ liệu ngoài bundle; lập bộ đếm lượt; lập gói quyết định; lập bảng chứng cứ lịch; trình đề xuất phần G. |
| 7. Non-scope | Sửa lời gọi, mục 1, 3, 4, 5, 6 và dòng cũ của mục 10, Master Instructions: chỉ trình đề xuất. Không gọi mô hình. Không đổi mã ứng dụng. |
| 8. Functional requirements | Bundle ghi cả `HEAD`; lệnh `--restore-from`; test tái hiện lỗi clone ở nơi nhánh mặc định là `master`; bảng kiểm kê nêu đủ mọi phép thử bị bỏ qua. |
| 9. Technical constraints | Chỉ `scripts/`, `tests/`, `docs/`. Không chạm nguồn đóng băng; fingerprint không đổi. |
| 10. Acceptance criteria | Phục hồi từ bundle cho đúng commit trong `HEAD.txt`, nhánh `main`, cây sạch, tài liệu bằng blob của bản gốc. Kiểm kê liệt kê đủ số phép thử bỏ qua, mỗi dòng có lý do và điều kiện chạy. |
| 11. Test requirements | `ruff`; 25 test của hai công cụ (22 của lượt chạy và sao lưu, 3 của kiểm kê); bộ mặc định không dưới sàn ở mục 0. |
| 12. Security requirements | Không in `lab\auto.env`; biên nhận chỉ chứa mã băm và số đếm. |
| 13. Documentation requirements | `AMC-AUTO-DEV-BACKUP.md`, `AMC-TEST-SKIP-INVENTORY.md`, `AMC-DECISION-PACKAGES.md`; sổ mục 0, 7, 9, 10, 11, 12; lưu trữ phần A, B, E, F, G. |
| 14. Required evidence | `$W/evidence/AD-33/restore-receipt.json`; `$W/evidence/AD-33/skip-inventory.json`; `$W/logs/ad33-pytest-skip-inventory.log`. |
| 15. Stop, rollback, handoff | Dừng phần vượt quyền ở đề xuất phần G. Hoàn nguyên bằng `git checkout`. Bàn giao: chủ dự án duyệt phần G; lượt kế AD-01. |

**Thách thức dành cho người phản biện.** (1) Phép thử phục hồi chạy trên cùng một máy và cùng một ổ đĩa với bundle, chỉ chứng minh bundle đọc được, chưa chứng minh bản sao tồn tại khi hỏng ổ. (2) Kiểm kê test bỏ qua dựa trên lý do ghi lúc chạy; tầm quan trọng theo nghiệp vụ của từng test chưa được người có chuyên môn xét. (3) Bộ đếm lượt do chính vòng tự động cập nhật, chưa có phép thử chống quên cập nhật. Mức đạt: L2, kiểm kỹ thuật trong môi trường phát triển.

### AD-01 · Lượt chạy mô hình địa phương đầu tiên

Ưu tiên bậc 4, milestone M1. Không phụ thuộc hạng mục khác. Rủi ro: model trình diễn có thể trả đầu ra lỗi định dạng; giữ lần trả về đầu.

| Trường | Nội dung |
|---|---|
| 1. Task ID | AD-01. |
| 2. Background | Đã chứng minh `tests/browser_strategy_provenance.py`: kế hoạch v1 → brief → manifest → phiếu xếp việc → run `queued` trên PostgreSQL, ở 1440 và 390. Chưa có tài liệu vì `WF-03/research-strategy-draft@3` không có adapter tất định; `deliverable_id` chỉ xuất hiện sau khi worker gọi mô hình. |
| 3. Business objective | Người phụ trách Strategy nhận được một tài liệu do đúng kế hoạch đã duyệt giao tạo, để thử bước "brief và nguồn → hồ sơ cho Strategy" của luồng Mộc. |
| 4. Canonical references | [Lộ trình](AMC-ROADMAP.md) mục "Điểm tiếp tục"; [PLANNER](campaign-engine/PLANNER.md); `tests/campaign_planner_journey.py`; job `workforce-model` trong `.github/workflows/ci.yml`; [ADR-005](ADR-005-AI-WORKFORCE.md). |
| 5. Current baseline commit | `main` tại `8c961ab5ffb8d5ac55fc8dc1b58d925eaeb9faa7` (đầu lượt định kỳ 11:43), sau `86e2d924b5d31c472715f380d1c4c41f120b0c6b`. |
| 6. Scope | Dùng `scripts/auto_lab.py model-up`; cấp LOGIN pool và route trên database lab bằng script sẵn có; chạy worker cho run đã xếp hàng; thu ID tài liệu, checkpoint, usage. Mở rộng `browser_strategy_provenance.py` hoặc thêm tệp test kế bên. |
| 7. Non-scope | QA và chia sẻ (AD-02); sửa prompt, adapter, manifest; mô hình khác; provider trả phí; chạy trên môi trường thật. |
| 8. Functional requirements | Run chuyển từ `queued` sang có tài liệu `awaiting_qa`; `campaign_commission` và `c3_manifest` trên run không đổi; journal ghi từng lần gọi. |
| 9. Technical constraints | Model và image ghim trong `scripts/fetch_workforce_model.py` và `compose.yaml`; loopback; một slot; phí provider 0. Không sửa nguồn đóng băng. |
| 10. Acceptance criteria | Một phép thử lặp lại được cho ra `deliverable_id` khác rỗng, số checkpoint ≥ 1, usage trong journal, cùng digest kế hoạch và manifest với biên nhận trước khi xếp việc. Lưu campaign ID, plan ID, revision, run ID, deliverable ID, checkpoint và usage thực tế theo contract. |
| 11. Test requirements | PostgreSQL lab; chạy thử tối đa ba lần; giữ lần thất bại đầu và lý do. Nếu đã có first return hợp lệ, dùng lại bằng chứng đó; không chạy lại chỉ để có kết quả đẹp hơn. Phép thử không thuộc bộ mặc định vì tên tệp không theo mẫu `test_*.py`, giống các hành trình trình duyệt khác; chạy đích danh với lab bằng: `set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=. AMC_STRATEGY_MODEL_EVIDENCE="$W/evidence/AD-01"; "$PY" -X utf8 -m pytest -q -p no:cacheprovider tests/browser_strategy_model_return.py`. Kết quả: ba lần chạy; lần 1 lỗi của phép thử trước khi xếp run, lần 2 ra lần trả về đầu nhưng phép thử sai tên trạng thái, lần 3 đạt. |
| 12. Security requirements | Chỉ dữ liệu tổng hợp; LOGIN pool riêng với nhóm `amc_pool_worker`/`amc_dispatch`; không ghi bí mật vào bằng chứng. |
| 13. Documentation requirements | Dòng nhật ký ở lưu trữ phần A, mục 0 và 12 của sổ; sau AD-03 mới sửa ROADMAP và HANDOFF. |
| 14. Required evidence | `$W/evidence/AD-01/first-return-2026-12-11T1147/`: `approved-before-commission.json` (kế hoạch đã duyệt, manifest, phê duyệt, digest của registry), `queue-response.json` (phản hồi API và run trước khi thực thi), `first-return.json` (run, commission, biên nhận, ba lần gọi với đầu ra thô, dòng đọc lại từ DB, tài liệu). Ba tệp cùng tên ở `$W/evidence/AD-01/` là của lần xác nhận lúc 11:49. Log ở `$W/logs/AD-01-run1-pytest.log` đến `AD-01-run3-pytest.log` |
| 15. Stop, rollback, handoff | Dừng khi cần adapter hay quyền mới, khi model không khởi động, hoặc sau ba lượt thất bại. Hoàn nguyên bằng `git checkout`; `model-down` khi không dùng nữa. Bàn giao cho AD-02. |

Ghi chú sau khi đọc mã (lượt 2026-12-11 09:49, chưa sửa gì): đường chạy có sẵn là `tests/pool_lab.Lab(api, dsn, workflow="dynamic-v1")` tạo LOGIN pool và worker; `route(lab.owner, worker, tenant, client, brand, campaign, editor_id)` cho từng worker trong `lab.logins[1:]`; `lab.cases = [(base, owner, recipient, client_id, campaign_id)]` và `lab.case` trước khi gọi `tests/evaluation/c3/run_comparison.run_one(lab, "WF-03", "improved", folder, queued=(run_id, workflow), request_log=...)`. `run_one` lấy việc, gọi `infer(lab.config, body)` rồi `report(...)`; cần `lab.config` có `url` từ `AMC_LOCAL_MODEL_URL`. `qualification.conditions()` kiểm database thử, endpoint loopback và digest trọng số. `Lab.setup` tự gieo ba campaign tổng hợp riêng ngoài phạm vi bài kiểm.

**Kết quả (lượt định kỳ 2026-12-11, 11:43).** Run `7d8978ed-124c-4da7-b9fc-13c804100fc3` thực thi workflow `WF-03/research-strategy-draft@3` cho kế hoạch `9e04704c-aea9-429e-b53d-78520b4c0ee7` revision 1, digest `0e6a1bd17ce88a8c193937defbd584bd003e34640adefb2ac37548cef4d84368`; manifest `df15bf20-845e-4abd-b012-db2135553e14`, digest `21308ec8ac469a79054e2de54a2fc5f57b0d87c8d1dfdcbbc02d60a5484cf3be`, bằng digest của manifest trong kế hoạch đã duyệt và bằng biên nhận trước khi xếp việc. Run kết thúc `awaiting_qa` với 3 checkpoint (director, research, strategy; mỗi nút một lần thử, đều `ok`), ngân sách 10 000 microUSD, không có lỗi ghi trên run. Tài liệu `14da1ab0-08b3-4d36-ab26-ea086b5a21b8` ở trạng thái `submitted`, QA revision 1, digest `c6a3c5500f429cb5177fca7232dd65e36338775df7f4ace77c9c65f9a68ca461`. Mô hình: sha256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` (bằng digest ghim), build `b12648-44d50873b`, qua loopback. Lần trả về đầu: 2 301 token vào, 329 token ra, 24,329 s. Lần xác nhận lúc 11:49: run `8a484ac6-bda9-4b14-8621-349d1d2ee64c`, tài liệu `9054a788-c5b9-4e36-8349-00d126ea60e7`, 2 308 vào, 257 ra, 19,110 s; đây là một kế hoạch tổng hợp khác nên digest khác, digest kế hoạch và manifest vẫn khớp với biên nhận của nó.

**Thách thức dành cho người phản biện.** (1) Mô hình là model trình diễn 0.5B: `test_hypothesis` của Strategy lặp nguyên văn mục tiêu của kế hoạch, `research_question` lặp nguyên văn `primary_assignment` của Director, `rationale` cụt câu; chất lượng chưa đo. (2) `client_preview` dài 218 ký tự: tiêu đề, phạm vi và số liệu sản phẩm; các trường của mô hình không xuất hiện trong đó, riêng `positioning` lần đầu trùng đúng tên sản phẩm nên không phân biệt được bằng chữ. Bằng chứng chỉ lưu `client_preview`, nên chưa kết luận được các trường của mô hình có nằm ở khóa khác của `document.content` hay không; AD-02 kiểm tra điều này trước. (3) Chỉ hai lần chạy tới nơi, trên cùng một fixture, mỗi lần một kế hoạch tổng hợp mới; chưa nói được gì về độ ổn định (AD-25). (4) Worker trong phép thử là tiến trình pytest tự lấy việc và gọi mô hình; chưa chứng minh một tiến trình worker chạy nền riêng nhặt được việc này. (5) Phép thử không được bộ mặc định thu thập (tên tệp `browser_*.py`), nên bộ mặc định không canh dòng này; phải chạy đích danh với lab. CI GitHub chưa chạy trên commit nào của vòng tự động. (6) Chưa có người nhận xem, chưa QA, chưa chia sẻ (AD-02). Mức đạt: L3 trong phòng lab cho mắt xích kế hoạch đã duyệt → run → tài liệu chờ QA; không phải nghiệm thu nghiệp vụ.

## F. Kiểm chứng lịch tự động

Ba lượt định kỳ đầu tiên có tiến triển phải chứng minh 12 điểm dưới đây. Lượt nào điền cột của lượt đó bằng dẫn chứng (lệnh, mã commit, tệp). Lượt thứ ba hoặc phiên làm việc với chủ dự án điền kết luận. Lệnh nào bị ứng dụng hỏi phê duyệt thì ghi đúng lệnh và lý do; không tìm cách vượt qua, không mở quyền rộng hơn cần thiết.

| Điểm chứng cứ | Lượt 1 | Lượt 2 | Lượt 3 |
|---|---|---|---|
| 1. Khởi chạy đúng repository: đường dẫn, nhánh `main`, HEAD | `C:\Users\PC\Documents\Codex\2026-11-23\o\outputs\AMC-STRATEGY-PROVENANCE-01\main`; `git status --short --branch` ra `## main`, cây sạch; `git rev-parse HEAD` = `8c961ab5ffb8d5ac55fc8dc1b58d925eaeb9faa7` | `C:\Users\PC\Documents\Codex\2026-11-23\o\outputs\AMC-STRATEGY-PROVENANCE-01\main`; `git status --short --branch` ra `## main`, cây sạch; `git rev-parse HEAD` = `3475617d7bca3e8918cd1465b0b0ec5ae78a4e65` | |
| 2. Đọc đúng trạng thái hiện tại ở mục 0 | Đọc trọn sổ và dòng mới nhất của phần A. Mục 0 ghi Việc kế AD-01, không có hạng mục đang làm; chọn AD-01 theo phiếu ở mục 8 và tiêu chí ở mục 9 | Đọc trọn sổ, dòng mới nhất của phần A và đoạn checkpoint. Mục 0 ghi Việc kế AD-02; `backup\HEAD.txt` bằng HEAD lúc 12:19, tức điểm 9 và 11 của Lượt 1 được xác nhận | |
| 3. Có quyền thực thi cần thiết; lệnh bị hỏi phê duyệt, nếu có | Không lệnh nào của lượt này bị ứng dụng hỏi phê duyệt (ghi lúc kết thúc lượt, sau khi đã chạy test trên PostgreSQL lab, gọi mô hình qua loopback và commit) | Không lệnh nào của lượt này bị ứng dụng hỏi phê duyệt (ghi lúc kết thúc lượt, sau khi đã chạy test trên PostgreSQL lab, gọi mô hình qua loopback và commit) | |
| 4. Khóa lượt: `run-begin` trả 0, nhận được token | `auto_lab.py run-begin --item AD-01` trả 0 và in dòng `token=` (không ghi lại); `run-status`: `item=AD-01`, `started=2026-12-11T11:43:40` | `auto_lab.py run-begin --item AD-02` trả 0 và in dòng `token=` (không ghi lại); khóa: `item=AD-02`, `started=2026-12-11T12:19:32` | |
| 5. Chọn đúng nhiệm vụ theo thứ tự ưu tiên | Mục 0: Việc kế AD-01; mục 9: M1 bắt đầu bằng AD-01; mục 11 không có blocker hay lỗi bậc 1 đến 3 | Mục 0: Việc kế AD-02; mục 9: AD-02 là bước kế của M1 sau AD-01 đã đóng; mục 11 không có blocker hay lỗi bậc 1 đến 3 | |
| 6. Thực hiện công việc thật: commit, tệp đổi | `tests/browser_strategy_model_return.py` mới, commit `5c73e4ad`; sổ mục 0, 7, 8, 9, 10, 11, 12 (thêm hạng mục AD-38); lưu trữ phần A, B, D, E, F (commit tài liệu của dòng A này) | `tests/browser_strategy_qa_share.py` mới, commit `c6a1527f`; sổ mục 0, 7, 8, 9, 11, 12; lưu trữ phần A, B, D, F (commit tài liệu của dòng A này). Hạng mục để `IN_PROGRESS`, chưa DONE | |
| 7. Kiểm thử hoặc kiểm chứng thật: lệnh, số đạt, lỗi, bỏ qua | `ruff` sạch. Phép thử đích trên PostgreSQL lab với mô hình ghim: lần 1 `1 failed in 8.93s` (lỗi của phép thử, chưa xếp run), lần 2 `1 failed in 31.81s` (phép thử mong đợi nhầm trạng thái), lần 3 `1 passed in 26.72s`. Bộ mặc định, `AMC_TEST_PG` không đặt: 601 passed, 333 skipped, 43 subtests passed in 381.39s (0:06:21). Log `$W/logs/AD-01-run1-pytest.log`, `AD-01-run2-pytest.log`, `AD-01-run3-pytest.log`, `AD-01-default-pytest.log` | `ruff` sạch. Phép thử đích trên PostgreSQL lab với mô hình ghim: `1 passed in 20.83s`. Bộ mặc định, `AMC_TEST_PG` không đặt: 601 passed, 333 skipped, 43 subtests passed in 363.76s (0:06:03). Log `$W/logs/AD-02-run1-pytest.log`, `AD-02-default-pytest.log` | |
| 8. Lưu trạng thái và bằng chứng: mục 0, lưu trữ phần A, `evidence\` | Mục 0 (Việc kế AD-02, bộ đếm, sàn test mới); phần A dòng 11:43; `$W/evidence/AD-01/` và `$W/evidence/AD-01/first-return-2026-12-11T1147/`, mỗi thư mục ba tệp | Mục 0 (AD-02 IN_PROGRESS, bộ đếm, sàn test mới); phần A dòng 12:19; `$W/evidence/AD-02/after-run.json`, `share-before-qa.json` | |
| 9. Bảo toàn thay đổi: `HEAD.txt` bằng HEAD sau commit cuối của lượt | `auto_backup.py --folder "$W/backup"` chạy sau commit ghi sổ cuối cùng; kết quả đối chiếu `HEAD.txt` với `git rev-parse HEAD` ghi ở `$W/evidence/AD-01/close-receipt.txt` (tệp ngoài repo, viết sau commit này) | `auto_backup.py --folder "$W/backup"` chạy sau commit ghi sổ cuối cùng; kết quả đối chiếu `HEAD.txt` với `git rev-parse HEAD` ghi ở `$W/evidence/AD-02/close-receipt.txt` (tệp ngoài repo, viết sau commit này) | |
| 10. Nhả đúng khóa: `run-status` không còn khóa | Trước `run-end`: `run-status` còn đúng `item`, `started` và token của lượt này; nhả khóa sau commit và sao lưu; kết quả ở `$W/evidence/AD-01/close-receipt.txt` | Trước `run-end`: khóa còn đúng `item`, `started` và token của lượt này; nhả khóa sau commit và sao lưu; kết quả ở `$W/evidence/AD-02/close-receipt.txt` | |
| 11. Lượt sau kế thừa được kết quả của lượt trước | Lượt kế bắt đầu từ commit cuối của lượt này trên `main`; mục 0 ghi Việc kế AD-02 và phiếu nháp ở mục 8; phép thử của AD-01 dùng lại được. Lượt kế xác nhận ở dòng A của nó | Lượt này đọc sổ, lưu trữ và đoạn checkpoint của lượt 1 trước khi làm và dùng chúng để chọn AD-02. Hội thoại vẫn còn lịch sử, nên chưa chứng minh được người tiếp quản không cần lịch sử đó. Lượt kế xác nhận ở dòng A của nó | |
| 12. Không cần can thiệp của con người với thao tác thông thường | Không cần: từ lúc lấy khóa 11:43 đến lúc nhả khóa chỉ có lệnh của vòng tự động | Không cần: từ lúc lấy khóa 12:19 đến lúc nhả khóa chỉ có lệnh của vòng tự động | |
| Kết luận | | | |

## G. Đề xuất chờ chủ dự án duyệt

Các thay đổi dưới đây chạm vào văn bản vòng tự động không được sửa: lời gọi của lịch và bản sao, mục 1, 3, 5 của sổ, Master Instructions. Mỗi đề xuất nêu vấn đề có ảnh hưởng thực tế, chỗ sửa, văn bản cũ và văn bản mới. Lượt chạy không áp dụng đề xuất nào khi chưa ghi "Đã duyệt" ở bảng này.

| Mã | Chỗ sửa | Vấn đề | Trạng thái |
|---|---|---|---|
| G-1 | Lời gọi bước 4 và mục "Nghiên cứu"; sổ mục 5 bước 4; Master Instructions phần D | Lời gọi cấm "dành trọn lượt để nghiên cứu", trái với chỉ dẫn của chủ dự án về hạng mục nghiên cứu có phiếu | Đã duyệt |
| G-2 | Lời gọi bước 8 và bước 10; sổ mục 5 bước 8 và bước 10 | Sao lưu chạy trước khi ghi sổ cuối lượt; bước 9 và 10 không bắt commit phần ghi sổ | Đã duyệt |
| G-3 | Lời gọi bước 9; sổ mục 5 đoạn "Review quản trị" | Hai bộ đếm review chung một câu đặt lại; không đếm lượt thất bại và BUSY; không có quy tắc khi nhiều lượt không tiến triển | Đã duyệt |
| G-4 | Lời gọi bước 7; sổ mục 3 quy tắc 8; sổ mục 5 bước 7 | Sàn test chỉ xét số đạt; thiếu máy tính bảng, bàn phím và hiệu năng theo `AGENTS.md`; thiếu lệnh chạy sàn trước khi sửa mã | Đã duyệt |
| G-5 | Master Instructions phần H, câu tiêu chí | Danh sách 16 tiêu chí lệch với 18 tiêu chí chủ dự án giao cho benchmark | Đã duyệt |
| G-6 | Sổ mục 1 | Chưa có câu nêu mục tiêu cuối cùng của vòng tự động | Đã duyệt |

**Ghi chú áp dụng, ngày 11/12/2026 lúc 11:37.** Chủ dự án duyệt cả sáu đề xuất. Đã áp dụng đúng văn bản "Mới" vào lời gọi của lịch, bản sao trong repo, sổ mục 1, 3, 5 và Master Instructions phần D, H; lời gọi và bản sao trùng khít, 18 942 ký tự, 109 dòng. Lượt không có khóa không sửa sổ nên không tự cộng được bộ đếm: nó ghi một dòng vào `$W/logs/run-tally.log`, và lượt kế tiếp có khóa mới cộng vào mục 0; cơ chế ghi ở mục 0 của sổ. Câu "Tăng bộ đếm review ở mục 0 khi lượt có tiến triển" ở bước 9 của sổ được thay bằng đúng câu mới của bước 9 trong lời gọi, để hai nơi không lệch nhau.

### G-1 · Hạng mục nghiên cứu có phiếu được dành trọn lượt

**Lời gọi, bước 4.**
- Cũ: "4. Nghiên cứu khi cần: tài liệu chính thức, mã nguồn, nghiệp vụ thật, sản phẩm tham chiếu. Ưu tiên nguồn xác minh được; không coi bài quảng cáo là bằng chứng năng lực. Đủ cơ sở rồi thì làm; không dành trọn lượt để nghiên cứu."
- Mới: "4. Nghiên cứu: tài liệu chính thức, mã nguồn, nghiệp vụ thật, sản phẩm tham chiếu. Ưu tiên nguồn xác minh được; không coi bài quảng cáo là bằng chứng năng lực. Nghiên cứu phục vụ việc đang làm thì đủ cơ sở rồi phải làm. Hạng mục nghiên cứu có phiếu ở mục 8, nêu mục tiêu, thời gian, nguồn lực, tiêu chí đánh giá và đầu ra, thì được dành trọn lượt và phải cho kết quả kiểm chứng, quyết định kỹ thuật, benchmark hoặc phương án có giá trị; không áp dụng công nghệ chưa chứng minh giá trị."

**Lời gọi, mục "Nghiên cứu và phát triển từ nhu cầu người dùng", câu đầu.**
- Cũ: "Chủ động nghiên cứu nghiệp vụ marketing, sản phẩm trên thị trường và công nghệ, phục vụ việc đang làm (phần D của Master Instructions)."
- Mới: "Chủ động nghiên cứu nghiệp vụ marketing, nhu cầu thực tế của con người, sản phẩm và công nghệ cạnh tranh, phục vụ việc đang làm hoặc trong hạng mục nghiên cứu có phiếu (phần D của Master Instructions)."

**Sổ mục 5, bước 4.**
- Cũ: bắt đầu "4. **Nghiên cứu khi cần.** Thiếu thông tin thì tự tìm" và kết thúc "Đủ cơ sở rồi thì làm; không dành trọn lượt để nghiên cứu."
- Mới: "4. **Nghiên cứu.** Thiếu thông tin thì tự tìm: tài liệu chính thức, mã nguồn, nghiệp vụ thật, sản phẩm tham chiếu, mã nguồn mở. Ưu tiên nguồn xác minh được; không coi bài quảng cáo là bằng chứng năng lực. Nghiên cứu phục vụ việc đang làm thì đủ cơ sở rồi phải làm. Hạng mục nghiên cứu có phiếu 15 trường ở mục 8, thêm mục tiêu, thời gian, nguồn lực, tiêu chí đánh giá và đầu ra, thì được dành trọn lượt và phải cho kết quả kiểm chứng, quyết định kỹ thuật, benchmark hoặc phương án có giá trị; ghi nguồn vào lưu trữ phần C."

**Master Instructions, phần D.**
- Câu cũ: "Chỉ nghiên cứu khi phục vụ việc đang làm; đủ cơ sở rồi thì triển khai."
- Câu mới: "Nghiên cứu phục vụ việc đang làm thì đủ cơ sở rồi phải triển khai. Ngoài ra được tổ chức hạng mục nghiên cứu độc lập có phiếu: mục tiêu, thời gian, nguồn lực, tiêu chí đánh giá, đầu ra. Một lượt có thể dành trọn cho một hạng mục như vậy khi nó tạo được kết quả kiểm chứng, quyết định kỹ thuật, benchmark hoặc phương án có giá trị."
- Thêm vào danh sách công nghệ cần nghiên cứu, trước "đánh giá và độ tin cậy của AI": "phương pháp suy luận và giải quyết vấn đề".

### G-2 · Ghi sổ trước, commit, rồi mới sao lưu

**Lời gọi, bước 8.**
- Cũ: "8. Lưu kết quả: commit cục bộ trên main, chỉ đúng các tệp của hạng mục; rồi "$PY" scripts/auto_backup.py --folder "$W/backup". Cập nhật mục 0, 7, 8 và 11, 12 khi áp dụng; thêm một dòng vào lưu trữ phần A với mã commit thật, câu lệnh, số đạt/lỗi/bỏ qua, vị trí bằng chứng, chi phí đo được, giới hạn. Hạng mục DONE cần "Thách thức dành cho người phản biện" và mức L đã đạt; chuyển phiếu của nó sang lưu trữ phần E."
- Mới: "8. Lưu kết quả: cập nhật mục 0, 7, 8 và 11, 12 khi áp dụng; thêm một dòng vào lưu trữ phần A với mã commit của phần mã, câu lệnh, số đạt/lỗi/bỏ qua, vị trí bằng chứng, chi phí đo được, giới hạn. Hạng mục DONE cần "Thách thức dành cho người phản biện" và mức L đã đạt; chuyển phiếu của nó sang lưu trữ phần E."

**Lời gọi, bước 10.**
- Cũ: bắt đầu "10. Kết thúc: bảo đảm không còn thao tác ghi dở;"
- Mới: "10. Kết thúc: commit cục bộ trên main phần ghi sổ cùng phần mã còn lại, chỉ đúng các tệp của hạng mục; rồi "$PY" scripts/auto_backup.py --folder "$W/backup" và đối chiếu HEAD.txt với git rev-parse HEAD. Bảo đảm không còn thao tác ghi dở;" (phần sau giữ nguyên).

**Sổ mục 5, bước 8.**
- Cũ: "8. **Lưu kết quả.** Commit cục bộ trên `main`, chỉ đúng các tệp của hạng mục, thông điệp ngắn nêu hành vi. Rồi `"$PY" scripts/auto_backup.py --folder "$W/backup"`."
- Mới: "8. **Lưu kết quả.** Commit cục bộ trên `main` phần mã của hạng mục, chỉ đúng các tệp của hạng mục, thông điệp ngắn nêu hành vi." (các câu sau của bước 8 giữ nguyên).

**Sổ mục 5, bước 10.**
- Cũ: bắt đầu "10. **Kết thúc.** Bảo đảm không còn thao tác ghi dở."
- Mới: "10. **Kết thúc.** Commit phần ghi sổ của bước 9 nếu còn; rồi `"$PY" scripts/auto_backup.py --folder "$W/backup"` và đối chiếu `HEAD.txt` với `git rev-parse HEAD`. Bảo đảm không còn thao tác ghi dở." (phần sau giữ nguyên).

### G-3 · Bộ đếm lượt độc lập

**Lời gọi, bước 9.**
- Cũ: "Tăng bộ đếm review ở mục 0 khi lượt có tiến triển."
- Mới: "Cập nhật bộ đếm lượt ở mục 0 đúng loại: có tiến triển, thất bại, BUSY hoặc BLOCKED. Chỉ đặt lại bộ đếm review 8 sau một lần review 8, và bộ đếm rà 32 sau một lần rà 32."

**Sổ mục 5, đoạn "Review quản trị".**
- Cũ: "Ghi kết quả vào lưu trữ phần A và đặt lại bộ đếm."
- Mới: "Ghi kết quả vào lưu trữ phần A và chỉ đặt lại bộ đếm 'lượt có tiến triển từ review 8'; bộ đếm 'từ lần rà 32' chỉ đặt lại sau một lần rà 32. Mỗi lượt cập nhật bộ đếm ở mục 0 theo đúng loại: có tiến triển; thất bại, tức đã lấy khóa mà không ra kết quả kiểm chứng; BUSY hoặc BLOCKED, tức không có khóa. Ba lượt liên tiếp đã lấy khóa mà không có tiến triển thì lượt kế dành cho phân tích nguyên nhân gốc và đề xuất đổi phương pháp, ghi ở lưu trữ phần A; không lặp lại cách làm cũ."

### G-4 · Kiểm soát pass, fail, skip, xfail và kiểm thử giao diện theo AGENTS.md

**Lời gọi, bước 7.**
- Cũ: "bộ mặc định với AMC_TEST_PG không được đặt, số đạt không dưới sàn ở mục 0; đổi giao diện thì thao tác thật ở 1440 px và 390 px, giao diện sáng và tối;"
- Mới: "trước khi sửa mã, nếu HEAD hoặc cây sạch khác với commit của sàn ở mục 0 thì chạy bộ mặc định trước; khi có thay đổi mã chạy bộ mặc định với AMC_TEST_PG không được đặt: 0 lỗi, số đạt không dưới sàn, số bỏ qua và xfail không tăng trừ khi phiếu ghi lý do; đổi giao diện thì thao tác thật ở 1440 px, 820 px và 390 px, giao diện sáng và tối, đi hết bằng bàn phím, báo hiệu năng đo được;"

**Sổ mục 3, quy tắc 8.**
- Cũ: "8. Không xóa bằng chứng nghiệm thu hay các lượt chạy thất bại đã ghi trong repo. Không xóa test để được xanh."
- Mới: "8. Không xóa bằng chứng nghiệm thu hay các lượt chạy thất bại đã ghi trong repo. Không xóa test để được xanh. Không vô hiệu hóa, xóa hay chuyển test quan trọng thành skip hoặc xfail chỉ để đạt kết quả xanh."

**Sổ mục 5, bước 7.**
- Dòng "Toàn bộ bộ mặc định khi có thay đổi mã": thêm sau "Không thất bại, số đạt không ít hơn sàn ở mục 0." câu "Số bỏ qua và xfail không cao hơn mức ở mục 0 trừ khi phiếu nêu lý do. Trước khi sửa mã, nếu HEAD hoặc cây sạch khác với commit của sàn thì chạy bộ mặc định trước."
- Dòng "Thay đổi giao diện": cũ "chụp ảnh 1440 px (chuột) và 390 px (cảm ứng mô phỏng) vào `$W/evidence/<mã>/`, giao diện sáng và tối."; mới "chụp ảnh 1440 px (chuột), 820 px (máy tính bảng) và 390 px (cảm ứng mô phỏng) vào `$W/evidence/<mã>/`, giao diện sáng và tối; duyệt được bằng bàn phím; báo cáo hiệu năng đo được."

### G-5 · Hai mươi mốt tiêu chí đánh giá năng lực vai trò AI

**Master Instructions, phần H.**
- Câu cũ: "Mỗi vai trò được đánh giá theo: hiểu nghiệp vụ; hiểu người dùng; hiểu bối cảnh doanh nghiệp; dùng đúng tri thức; phân tích dữ liệu; tìm kiếm và kiểm chứng thông tin; suy luận; lựa chọn phương án; dùng công cụ; phối hợp với vai trò khác; tạo đầu ra dùng được; phản biện kết quả; nhận biết giới hạn; xử lý tình huống thiếu dữ liệu; tuân thủ quyền hạn; chi phí và độ trễ."
- Câu mới: "Mỗi vai trò được đánh giá theo 21 tiêu chí của AMC AI Capability Benchmark: hiểu mục tiêu; hiểu nghiệp vụ marketing; hiểu doanh nghiệp; hiểu khách hàng; nghiên cứu thông tin; sử dụng tri thức; phân tích dữ liệu; suy luận; lựa chọn phương án; giải quyết vấn đề; sáng tạo; thực thi công việc bằng công cụ; phối hợp với các vai trò khác; tự phản biện; nhận biết giới hạn; xử lý tình huống thiếu dữ liệu; tuân thủ quyền hạn; tổng quát hóa qua nhiều ngành; chất lượng đầu ra; tỷ lệ hoàn thành công việc; chi phí và độ trễ. Kiểm kê dụng cụ đo đã có trong repository trước khi tạo mới."

### G-6 · Mục tiêu cuối cùng

**Sổ mục 1**, thêm một dòng đầu danh sách.
- Dòng mới: "- Mục tiêu là hoàn thiện toàn bộ AMC theo điều lệ hiện tại, phục vụ nhiều ngành nghề, doanh nghiệp, tổ chức, agency, hộ kinh doanh và cá nhân. Các hạng mục AD chỉ là backlog đã xác định. Đóng xong một milestone thì đối chiếu lại điều lệ để tìm việc còn thiếu (mục 9). Không tạo việc vô ích để kéo dài lịch, và không dừng vì hết danh sách trong khi còn việc hợp lệ có giá trị thuộc phạm vi được giao."
