# AMC · Bài học của vòng tự động

Bài học do chính vòng tự động ghi lại sau khi trả giá bằng thời gian; mỗi bài một dòng, đánh số liên tục. Bài học là ghi chú của người làm, không phải quy tắc: quy tắc ở `AGENTS.md` và ở [sổ điều hành](AMC-AUTO-DEV-LEDGER.md). Bài (1) đến (29) chuyển nguyên văn từ dòng «Checkpoint» của sổ ở lượt 17 ngày 11/12/2026 (chỉ viết hoa chữ cái đầu của 28 bài), chưa rà lại lời; bài kế tiếp ghi thẳng vào đây. Sổ giữ một con trỏ tới tệp này.

1. Bộ mặc định không thấy chính sách PostgreSQL
2. Cột JSON của ORM nhận `None` thành JSON null
3. Một phép thử chạy mã cũ có thể đỏ vì nhiều lớp
4. Không kết thúc lượt khi còn việc nợ
5. Script ghi sổ dùng thư viện chung ở ngoài repo
6. Khi đo độ ổn định, băm cả phần đầu vào
7. Công cụ gọi PowerShell nên đọc byte rồi tự giải mã
8. Không dùng `stash` hay `reset` để kiểm lại RED
9. Số của trợ lý khảo sát phải kiểm lại bằng script
10. Phép thử về thứ tự không được giả định thứ tự mã hiệu ngẫu nhiên: liệt kê ngược thứ tự sắp để mã cũ lỗi một cách chắc chắn
11. Nối câu vào dòng sổ phải chấm câu trước đó
12. Interpreter ghim không có `psycopg2`; kết nối PostgreSQL ngoài ứng dụng dùng `psycopg` như `scripts/provenance_chain.py`
13. Script mở hạng mục phải ghi trạng thái vào ô thứ tư của dòng mục 7 và nên chạy kiểm hình dạng ngay sau commit mở (lượt 20:56 ghi sai ô, chỉ phát hiện khi chốt)
14. Phép đo gặp một brief bị sản phẩm từ chối thì ghi brief đó thành kết quả riêng rồi đo tiếp, không dừng cả lượt
15. Khi liệt kê log của lượt, bỏ tệp `*-run-begin.out` vì nó chứa token
16. Mọi nhận định trong báo cáo («năm trường», «toàn bộ lỗi nằm ở sáu trường») phải kiểm bằng script có chuẩn hoá tên trường, vì dữ liệu thô có lúc mang tiền tố `studio.`, có lúc chỉ có tên trống
17. `PYTHONPATH` trên Windows ngăn bằng dấu chấm phẩy, script kiểm fixture đặt ở `$W/tmp` và chạy với `PYTHONPATH` gồm repo và `tests`
18. Hành trình đo nhận `id` của bản ghi, không nhận cả bản ghi
19. Cổng nhiều điều kiện thì tách điều kiện do dữ liệu khỏi điều kiện do mô hình, và không viết lại cổng cho đạt
20. Cùng một yêu cầu có thể cho nhiều đầu ra vì máy chủ dùng lại kết quả tính toán prompt đã lưu: khi đo độ ổn định, ghi số token máy chủ dùng lại ở mỗi lượt và báo theo trạng thái có tên
21. Biến thể nhỏ nhất để thử nhân quả là một cờ của chính yêu cầu (`cache_prompt: false`), không cần đổi container
22. Khi đối chiếu đầu ra của hai phép đo, so từng trường để thấy các bản khác nhau ở đâu
23. Tệp bằng chứng của phép đo nên ghi cả thời điểm từng lượt gọi (công cụ AD-48 chưa ghi; lấy từ thời điểm sửa của log)
24. Trước khi dò một endpoint của máy chủ, xem ứng dụng tự gọi địa chỉ nào: lượt 21:45 dò `/props` dưới `/v1` nên ghi sai là máy chủ không mở endpoint đọc thiết lập mặc định, trong khi `/props` nằm ở gốc máy chủ
25. Digest chuẩn (sắp xếp khóa) không thấy thứ tự khóa, mà thứ tự thuộc tính trong schema đổi đầu ra của mô hình: một công cụ đo ngoài ứng dụng phải gửi thân yêu cầu đúng thứ tự khóa của ứng dụng (PostgreSQL `jsonb`: khóa ngắn trước, rồi theo byte), nếu không là đo một yêu cầu khác
26. Mọi câu «ở cả ba brief», «mọi lần» phải kiểm bằng script trước khi viết: lượt này suýt ghi ba lần chạy tắt bộ nhớ đệm trùng lần chạy 1 ở cả ba brief, chỉ đúng ở `seller-01`
27. Ghi câu trả lời của mỗi lượt gọi mô hình xuống tệp ngay khi nhận, trước mọi phép tính khác: một lượt gọi bị lỗi script sau khi máy chủ trả lời nên mất đầu ra
28. Khi so đầu ra của hai phép đo, dùng một cách băm cho cả hai và lọc theo thân yêu cầu
29. Chạy script chốt ở chế độ xem trước rồi đọc lại bản xem trước trước khi ghi
30. Số trong chữ ghi vào sổ chỉ là biến lấy từ tệp hoặc Git; dụng cụ chốt `run_close.py` từ chối ghi khi thấy một con số không rõ nguồn.
31. Không viết script chốt mới cho từng lượt: dùng `run_close.py` (thao tác và kiểm tra viết một lần), script của lượt chỉ chứa số liệu và chữ.
32. Mỗi cam kết ghi ở review phải có việc làm ngay trong cùng lượt: review lúc 19:04 ngày 11/12/2026 cam kết bớt script chốt mà tám lượt sau vẫn có tám script chốt mới.
33. Sau khi sửa một script bằng nhiều lần sửa, kiểm cú pháp bằng `py_compile` và đọc lại tệp trước khi chạy.
34. Trước khi viết «N lần liên tiếp» hay «mọi lần», đếm từ log hoặc từ tệp bằng chứng.

35. Một phép thử âm giữ nghiêm ngặt điều bị cấm; một hiện tượng kèm theo (kết nối bị ngắt ở server thật) thì đo, ghi thành hạng mục riêng và cho phép thử chấp nhận nó như một câu trả lời không lộ gì, thay vì đánh dấu xfail hay bỏ nhánh cơ sở dữ liệu.
36. Trước khi tin một phép thử âm mới xanh, gắn tạm một cơ chế vi phạm rồi chạy lại: phép thử phải đỏ, và hoàn nguyên tạm thời đó trước khi đi tiếp (lượt 21: bộ xử lý 500 echo văn bản exception làm 6/6 biến thể của phép thử đó đỏ).

37. Mỗi đột biến cho phép đối chứng nên chạy riêng: gộp hai đột biến làm bốn biến thể đỏ vì tác dụng phụ của đột biến thứ hai (trường `tenant_id` trong mô hình làm yêu cầu tạo nhãn hiệu lỗi 500), che mất việc biến thể nào đỏ vì lý do gì.
38. Để kiểm kê route và mô hình thân yêu cầu, đọc `app.openapi()` thay vì đối tượng route: ở FastAPI 0.165 thuộc tính `body_params` không còn cho biết kiểu mô hình qua `type_` hay `type`.

39. Một phép thử đỏ đơn lẻ trong bộ mặc định phải được tái hiện và giải thích trước khi gọi là nhiễu hay hồi quy: chạy lẻ nhiều lần, chạy lại toàn bộ, rồi đọc cơ chế (lượt 23: đồng hồ 15,6 ms một bước và sắp theo UUID).
40. Một script đột biến từ chối khi chuỗi cần gỡ xuất hiện hai lần trong tệp (đúng), nhưng lần chạy pytest ngay sau đó là lần chạy trên mã nguyên vẹn: xóa log của lần chạy đó ngay để không nhầm nó với kết quả đột biến, rồi gắn đột biến lại theo ngữ cảnh duy nhất.
41. Kiểm kê theo hậu tố `id` bắt cả khóa bấm trùng (`request_id`), không chỉ mã đối tượng; khi đọc một kiểm kê như vậy phải tách hai loại ra trước khi đếm việc còn lại.

42. Một giả định về mã trạng thái phải đọc từ mã trước khi viết vào phép thử: tôi giả định người ngoài tenant nhận 403 ở điểm thêm thành viên, sản phẩm trả 404 để giấu sự tồn tại của tenant; viết sai giả định làm phép thử đỏ một lần vì lý do không phải lỗi sản phẩm.

43. Một phát hiện mà vòng tự động sửa được trong khoảng mười dòng thì sửa ở lượt kế tiếp, không để nằm trong danh sách: lỗi engine không ẩn tham số trong văn bản lỗi đã được ghi ở lượt 21 và chỉ sửa ở lượt 25.
44. Chạy `git add` trong một lệnh riêng ngay trước `git status --short` và commit: hai lần thêm tệp khóa runtime cùng các tệp khác ngay sau một lệnh có heredoc, Git báo không tìm thấy đường dẫn dù tệp đang theo dõi và đã sửa; thêm riêng thì được.

45. Trước khi viết phép thử ở cấp SQL cho một chính sách, đọc mọi chính sách và trigger trên bảng đó cùng trạng thái mà mỗi cái cần: phép đối chứng của lượt này bị từ chối hai lần vì lý do không thuộc chính sách đang thử (trigger ghi đòi bối cảnh phiên của ứng dụng; chính sách dễ dãi `review_share` chỉ nhận chèn khi bản làm việc còn `approved`, mà lượt chia sẻ đổi nó thành `shared`). Chú thích ở dòng `db.flush()` của `app/delivery.py` đã nêu đúng trạng thái ấy.
46. Chẩn đoán phép thử đỏ bằng cách in mã và điều kiện thật, không đoán: tệp phép thử tạm in thiết đặt phiên, danh sách chính sách và từng điều kiện của chính sách dễ dãi thì thấy ngay điều sai; xóa tệp tạm ngay sau khi dùng.
47. Sau khi máy khởi động lại thì không tin log của tiến trình chạy nền: bộ mặc định của lượt này dừng giữa chừng vì máy khởi động lại lúc 03:45 ngày 12/12/2026; phải xem dòng cuối của log (không có dòng kết quả) rồi chạy lại. Hai container lab chạy với `--rm` nên biến mất sau mỗi lần khởi động lại và dữ liệu PostgreSQL lab là tạm: lượt kế sau khi máy khởi động lại bắt đầu bằng `up` rồi `migrate`.
48. Khi chính phiên giữ khóa bị gián đoạn rồi tiếp tục (khóa của phiên mình, tuổi trên hai giờ): lượt kích hoạt ghi `BLOCKED` vào tally; phiên giữ khóa kiểm lại Git, khóa, tiến trình, lab, chốt lượt dang dở, ghi rõ khoảng gián đoạn vào lưu trữ phần A và nhả bằng token của mình. Đây là cách xử của phiên làm việc, chưa có trong quy tắc; đề xuất G-7 chờ chủ dự án.

49. Script chốt dùng chung cho lượt thêm phép thử chạy đúng ở lượt thứ hai với một tệp đặc tả khác: mỗi lượt chỉ còn viết văn bản và số kỳ vọng. Giữ nguyên cách này; không quay lại viết script chốt riêng.
50. Sau khi máy khởi động lại, dựng lại lab chỉ mất dưới một phút (`up` rồi `migrate`). Chạy lại phép thử cần cơ sở dữ liệu của lượt trước ngay trên cơ sở dữ liệu mới: đó là bằng chứng miễn phí rằng các migration tạo lại đúng chính sách.
51. `Path.read_text(newline=…)` không có ở Python 3.12 (chỉ từ 3.13): đọc giữ nguyên dấu xuống dòng bằng `open(path, encoding="utf-8", newline="")`.
52. Kiểm đường dẫn trước khi ghi vào «Việc kế»: tôi viết `app/research_instruction.py` cho dòng 7 trong bản nháp; tệp đó không tồn tại, mô-đun thật là `app/c3_research_instruction.py` (thấy qua lệnh import của tệp phép thử). Lượt kế mà đọc theo đường dẫn sai thì mất thời gian.

53. Một phép thử so sánh hai run dưới cùng một mã (sạch và có lời dẫn) chỉ phát hiện mã xử lý hai run khác nhau; đột biến đối xứng (đổi cả hai run như nhau) không làm nó đỏ. Với loại phép thử này, đột biến phải là «chỉ run có lời dẫn mới được thêm quyền»; phải đọc kết quả đột biến đầu tiên trước khi kết luận phép thử yếu hay đột biến sai.
54. Kiểm đột biến có công cụ dùng chung: `$W/tmp/code_mutate.py <repo> <tệp phép thử> <tệp JSON> <log>` với tệp JSON có bốn khóa `file`, `after`, `old`, `new`; vùng tìm kiếm là hàm, route hoặc lớp sau `after`; tệp được hoàn nguyên trong khối `finally`.
55. Ở đường workforce cổ điển, kiến thức của run là một chuỗi JSON đặt tại nội dung tin nhắn thứ hai của yêu cầu, không phải cấu trúc lồng trong thân yêu cầu; muốn so sánh từng lá thì phải mở chuỗi JSON đó ra. `sources` là từ điển khóa theo mã nguồn (ví dụ `S1`), không phải danh sách.

56. Một phép thử có phần chỉ áp dụng cho PostgreSQL (chính sách theo dòng) thì đặt phần đó trong cùng hàm, sau một điều kiện theo kiểu cơ sở dữ liệu của fixture, thay vì thêm một biến thể riêng: số phép thử bỏ qua của bộ mặc định chỉ tăng một, và lý do ghi ở trường 11 của phiếu.
57. Khi viết phép thử về phạm vi đọc, đừng khẳng định danh sách rỗng: người dùng vẫn thấy bản ghi của khách mình; phải khẳng định đúng tập nhìn thấy được.

58. Trong một phép thử quét nhiều điểm, hãy ghi trạng thái trước (danh sách mã, vết) rồi so sánh với trạng thái sau; đừng khẳng định danh sách chỉ có dòng vừa tạo, vì fixture đã tạo sẵn dữ liệu của riêng nó.
59. Khi kiểm kê loại tài nguyên theo tên, hãy đọc danh sách bảng từ mô hình trong phép thử thay vì ghi tay: ở đây năm loại tài nguyên của ma trận chỉ ứng với các bảng knowledge, audit_events, action_requests; kỹ năng và bí mật không có bảng riêng theo tenant, và điều đó phải được ghi rõ thay vì giả là có.

60. Không bao giờ để lệnh `env` đứng một mình trên một dòng, dù chỉ để bỏ một biến: không có lệnh phía sau thì `env` in toàn bộ biến môi trường của phiên, gồm cả giá trị mật đã nạp từ tệp env. Viết `env -u BIẾN` và lệnh cần chạy trên cùng một dòng; đã xảy ra một lần ở lượt 31 và phải dựng lại lab để xoay vòng giá trị.
61. Đột biến phải nằm trên đúng đường được thử. Đột biến trong một hàm dùng chung (bộ lọc phạm vi của mọi lần tra kho tri thức) làm gãy cả khâu dựng dữ liệu của fixture: phép thử đỏ, nhưng không nói gì về tính chất cần thử. Thu hẹp về đúng bước trên đường của route, và ghi rõ đột biến rộng hơn là không dùng làm bằng chứng.
62. Trước khi khẳng định trạng thái sau một thao tác, đọc giá trị khóa ở trạng thái vừa tạo: ở planner của engine, `active` là kế hoạch đã duyệt, còn kế hoạch vừa đề xuất nằm ở `proposed`.

63. Khi hai lớp kiểm tra cùng trả một kết quả, phép thử âm không nhận ra việc bỏ một lớp. Chạy đột biến hẹp trước khi ghi «đỏ ở đột biến»; nếu không đỏ thì thêm một quan sát phân biệt được các lớp (ở route ủy quyền tri thức: digest sai phải nhận cùng 404, nếu không thì 409) hoặc ghi rõ là không đỏ. Và không chạy đột biến khi bộ mặc định đang chạy: tệp dưới `app/` bị đổi tạm trong lúc bộ test đang đọc.

64. Lần rà theo lộ trình cần một script lấy số trên toàn bộ lịch chạy, và phải mô tả đúng số nó đếm: số dòng có giờ ở bảng lượt không bằng số lượt định kỳ (một lượt có thể ghi nhiều dòng, tám dòng đầu có chú thích «khi ghi sổ»). Ghi «số dòng lượt có giờ» kèm cách tính, không ghi «số lượt».

65. Trước khi ghi «đỏ ở đột biến», hãy chạy đột biến hẹp trước. Nếu không đỏ, tìm đúng lớp thứ hai bằng một phép chẩn đoán in mã trả về dưới đột biến (tệp tạm, xóa ngay sau khi dùng), rồi chọn một kiểm tra do thân yêu cầu điều khiển và nằm giữa hai lớp làm quan sát phân biệt; kiểm tra đứng sau tầng thứ hai không phân biệt được. Đã gặp ở lượt 32 (digest sai) và lượt 34 (claim trùng).
66. Một script lấy số liệu phải được kiểm bằng cách in số nó đếm trước khi dùng: ở lượt 34 biến `end` của vòng lặp ghi đè mốc commit cùng tên nên script báo 0 commit trong khi `git rev-list --count` báo 15; lần rà 32 in «21 phút» thay vì «21,9 phút». So sánh với một con số biết trước trước khi ghi vào review.

67. Sau khi chạy đột biến, đọc xem phép thử đỏ ở dòng nào trước khi ghi «đỏ ở đột biến». Một đột biến đối xứng (đổi `==` thành `!=` ở phép so sánh mã) có thể chỉ làm đỏ dòng đối chứng dương, còn dòng từ chối vẫn nhận đúng mã từ chối: khi đó phép thử âm chưa tự bắt được lỗi. Chọn đột biến mô tả đúng lỗi cần chặn (ví dụ: mã không khớp thì rơi về bản ghi bất kỳ) và yêu cầu nó làm đỏ ở chính dòng từ chối.

68. Đột biến bằng tệp dưới `app/` đổi fingerprint runtime, nên adapter không khả dụng trong lúc phép thử chạy: fixture cần adapter gãy ở bước dựng và phép thử đỏ sai lý do. Với phép thử như vậy, đột biến trong bộ nhớ (monkeypatch hàm, hoặc biên dịch bản sửa của hàm vào một namespace riêng rồi gán qua monkeypatch) và gọi thẳng phép thử thật; đọc dòng đỏ. Biên dịch vào dict của module trước khi monkeypatch ghi lại giá trị cũ thì lúc khôi phục sẽ giữ lại hàm đã đột biến và lượt kế sau hỏng.

69. Kiểm kê điểm cuối nhận mã định danh từ thân yêu cầu không được dựa vào hình dạng của schema OpenAPI: route có thân là hợp nhiều kiểu bị ghi là không có mã, và số «route có mã» của kiểm kê thấp hơn thực tế. Lập lại danh sách bằng cách đọc route của ứng dụng và mô hình pydantic của thân, kể cả hợp kiểu; rà từng route ghi được ghi là không có mã trước khi kết thúc phép quét.

70. Kiểm kê từ cấu trúc dùng cho việc khác thì phải kiểm lại bằng một con số đã biết trước khi tin: kiểm kê route nhận mã từ thân đọc qua schema OpenAPI thì route có thân là hợp kiểu bị ghi là không có mã. Lập lại bằng cách đọc trực tiếp route và mô hình, đối chiếu tổng số thao tác với số đã biết, rồi ghim danh sách vào một phép thử của bộ mặc định để route mới không thể xuất hiện mà không ai thấy.

71. Trước khi ghi một route là «chưa quét», đọc phép thử có sẵn của route đó trong repo. Kiểm kê ghi bảy thao tác chưa quét, nhưng hai trong đó đã có phép thử trong bộ mặc định (từ chối tenant khác, vai trò sai, người được gán không đủ điều kiện); phần thật sự thiếu chỉ là mã thật của scope khác trong thân. Quét phần thiếu và ghi rõ phần nào đã có ở phép thử nào.

72. Một phép thử âm vẫn xanh khi một lớp bị bỏ là dấu hiệu còn lớp khác giữ, không phải phép thử yếu. Trước khi ghi «đột biến đỏ»: bỏ từng lớp, rồi bỏ thêm lớp cho tới khi phép thử đỏ, ghi lại số lớp và dòng đỏ; một đột biến một lớp còn xanh phải được ghi là «còn lớp khác», không ghi là «đỏ».
73. Kiểm kê endpoint theo tên trường kết thúc bằng `id` và chỉ ở tầng trên cùng của thân thì bỏ sót mã định danh mang tên khác (như `claim`) và trường trong mô hình lồng. Kiểm kê theo kiểu trường và đi vào mô hình lồng, rồi ghim danh sách.

74. Ghim cả từng trường mã của thân yêu cầu, không chỉ route: một route đã được quét vẫn có thể nhận thêm trường mã mà không ai thấy. Khi mở rộng tiêu chí kiểm kê, đọc lại bằng tiêu chí cũ và đối chiếu với con số đã biết trước khi tin con số mới.

75. Khi báo số việc còn thiếu của một phép kiểm kê, tính bằng khác biệt của hai tệp kiểm kê (bản mới trừ bản cũ) và in kèm danh sách từng route, không đếm lại theo một quy tắc đã mở rộng: lượt 41 ghi 17 trường chưa đối chiếu vì chỉ đếm trường không có tên kết thúc bằng `id`, và bỏ 9 trường lồng mà kiểm kê hai không thấy; phát hiện ở review lần thứ 5.

76. Trước khi viết phép thử cho một nhóm route, xếp từng trường mã theo cách tra trong handler: trường chỉ là tên trong phạm vi thì ghi lý do, trường chọn bản ghi của scope khác thì viết phép thử. Nhóm tri thức: 16 trường, chỉ 6 trường cần phép thử.
77. Khi fixture chạy trên một engine riêng (SQLite trong bộ nhớ của fixture), phép đếm dòng qua `app.database.engine` luôn bằng 0 và phép đếm «không đổi» là rỗng nghĩa. Chứng minh «không ghi gì» bằng quan sát qua API (phiếu lệnh không tồn tại với mã đã gửi, gửi lại cùng mã vẫn bị từ chối, lịch sử không đổi) và giữ một đối chứng dương làm các quan sát đó đổi; đối chứng bắt được lỗi này ở bản đầu của phép thử.
78. Số của bộ đếm ở mục 0 của sổ phải lấy bằng script từ dòng của lượt trước rồi cộng một, không gõ vào đặc tả chốt: lượt 43 ghi «lượt có tiến triển từ lần rà 32 gần nhất» là 9, trùng số sau lượt 42, đúng là 10; công cụ guard chỉ so sánh với số tôi đưa vào nên không bắt được. Lần rà 32 kế tiếp mở ở lượt 65.

79. Tệp đặc tả đột biến phải được kiểm biên dịch trước khi chạy: văn bản thay thế giữ đúng số dấu ngoặc mở của văn bản bị thay, và ở module không nhập `select` thì dùng `Session.query`. Ba lần chạy đầu của một đột biến ở lượt 44 đỏ sai lý do (dư dấu ngoặc, tên chưa nhập, mất dấu ngoặc), mỗi lần khoảng một phút, và lần sau ghi đè log của lần trước; từ giờ mỗi lần chạy giữ một log riêng.

80. Một đột biến bỏ phạm vi ở câu tra của ứng dụng còn xanh trên PostgreSQL thì chưa kết luận được phép thử thiếu nhạy: lớp thứ hai của cơ sở dữ liệu (RLS) có thể đang giữ. Trước khi bỏ thêm lớp ứng dụng, ghi vết ngay câu tra để chứng minh; ở lượt 45 câu tra không phạm vi vẫn trả rỗng với bản của tenant khác. `code_mutate.py` gỡ `AMC_TEST_PG`, còn `$W/tmp/code_mutate_pg.py` (có từ lượt 35) giữ biến đó để chạy trên lab; tôi quên công cụ có sẵn và viết trùng một bản (`r45_mutate_pg.py`), nên trước khi viết công cụ mới phải tra danh sách hash của bằng chứng. Dòng ghi vết phải nằm trong hàm bắt lỗi: lần đầu câu truy vấn cờ của tôi lỗi và phép thử đỏ 500 vì công cụ vết, không phải vì hệ thống.

81. Một đối chứng phải được kiểm cả chiều dương trước khi dùng nó để chứng minh «không ghi gì»: ở lượt 46 lệnh tra `…/business-workspace/commands/<key>` trả 404 cả sau khi manifest đã được tạo, nên nó không thấy lệnh của route marketing; đối chứng đúng là chính khóa lệnh (thân của mình còn được chấp nhận với cùng khóa sau các lần từ chối; sau khi ghi thì 409). Với trường lồng, gửi cả đối tượng cha của người khác lẫn từng con riêng: bản đầu của phép thử thiếu biến thể «cả target là của người khác», nên đột biến bỏ hai lớp tra còn xanh.

82. Một đặc tả đột biến phải giữ nguyên nhánh «không tìm thấy» của câu tra bị thay: ở lượt 47 thay `s.get` bằng `s.db.get` làm cả mã không tồn tại thành 500, nên phép thử đỏ sai chỗ (ở câu gửi mã ngẫu nhiên, trước khi tới phép so của phép thử); dạng tương đương chỉ gỡ phạm vi là câu tra thẳng theo `id` kèm `or missing()`. Trước khi coi một lần đỏ là bằng chứng, đọc trong vết đúng dòng phép thử đã đỏ và câu trả lời trong phép so.
83. `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG` nhưng tệp môi trường của lab không đặt biến này: phải `export AMC_TEST_PG=1` trong cùng một subshell, nếu không lần chạy lặp lại nhánh SQLite (kết quả «1 failed, 1 passed, 2 skipped» y như lần chạy SQLite) dưới tên log có đuôi `-pg`; đổi tên log đó và chạy lại, không xóa.

84. Với hành trình cần fingerprint runtime (fixture ủy thác `commission_lab`), đột biến bằng tệp cho đỏ sai lý do: ở lượt 48 sửa `app/c3_evidence_review.py` làm fixture gãy với «Unsupported adapter, role or skill version for director» trước khi phép thử PostgreSQL chạy, nghĩa là lần đỏ đó không nói gì về phép thử. Trước khi chạy đột biến bằng tệp trên nhánh PostgreSQL, xem fixture của phép thử có dựng adapter không; nếu có thì đột biến trong bộ nhớ (`monkeypatch` hàm cần thử, hoặc một proxy chỉ thay `get` của store) trong một tệp thăm dò gọi thẳng hàm phép thử. Công cụ đột biến chặn đầu ra chuẩn của pytest, nên phép thăm dò ghi vết vào một tệp thay vì `print`.

85. Trước khi dựng hành trình cho một trường có tên kết thúc bằng `id`, đọc kiểu của trường trong hợp đồng: ở lượt 49 bốn trường còn lại của dòng 3 hóa ra không chọn bản ghi nào — `intake_fields.id` và `details.schema_id` là `Literal` (tên trong từ vựng cố định), `actor_key` và `lines.allocation_id` là nhãn trong một campaign. Kiểm kê theo tên chắc chắn liệt kê thừa những trường như vậy; phép thử thích hợp cho trường kiểu `Literal` là gửi mã thật của scope khác và nhận 422, còn trường nhãn thì ghi lý do kèm vị trí trong handler.

86. Đo thời gian theo phần việc trước khi cắt: ở review lần thứ 6, 44 lần chạy đột biến của tám lượt chỉ tốn 249 giây trong 197,5 phút; phần thời gian là đọc mã, dựng fixture và ghi chép. Nên cắt ghi chép và các phép thăm dò viết riêng, không cắt chạy đột biến.

87. Mỏ neo `after` của `$W/tmp/code_mutate.py` phải là dòng `def` (hoặc `class`) của khối bị đột biến, không phải dòng trang trí ngay trên nó: khối tính từ mỏ neo tới định nghĩa kế tiếp, nên mỏ neo là dòng trang trí thì khối chỉ còn một dòng và đặc tả gãy ở assert trước khi pytest chạy (lượt 51, một lần gọi hỏng).

88. Khi phép thử tự ghi vào bảng có RLS, khẳng định số dòng bị đổi (`rowcount`) và lấy tenant của dòng bị ghi làm bối cảnh phiên, không lấy trường `tenant` của tài khoản: câu cập nhật không thấy dòng nào không báo lỗi, phép thử chỉ đỏ ở khâu sau với lý do lệch khỏi chỗ cần sửa (lượt 52: một lần chạy chẩn đoán vì phiên của editor dùng tenant của tài khoản, không dòng nào đổi).

89. Trước khi kết luận một nhóm phép thử cần mô hình, đọc hàm mà fixture gọi: `call_model` trong `tests/test_workforce.py` là mô hình giả, nên fixture `pool` chạy trên lab khi container mô hình không chạy; giả định sai này giữ sáu thao tác của dòng 3 ngoài tầm với từ lượt 50 đến lượt 54

90. Sửa tệp phép thử xong thì đọc kết quả của lần sửa rồi mới chạy, không nối lệnh chạy sau lệnh sửa chưa kiểm: lượt 55 tốn một lần chạy lab thừa vì lệnh sửa không áp dụng (tệp đổi sau lần đọc). Và khi phép thử đỏ ở phép duyệt thân yêu cầu (422), sửa dạng mã rồi mới tính là đã đối chiếu với khả năng từ chối.

91. Đọc cách hệ thống suy ra mã định danh của bản ghi trước khi chọn đối chứng dương: ở route nhận biểu mẫu Landing, một yêu cầu mới từ cùng một lượt truy cập là trùng khách mối (nhận 409), nên đối chứng đúng là gửi lại đúng yêu cầu gốc; lượt 56 mất một lần chạy lab vì gửi yêu cầu mới.

92. Một đột biến còn xanh phải được truy vết bằng khung chương trình (bọc `HTTPException.__init__`, ghi tên hàm và dòng phát sinh) trước khi gọi tên lớp giữ: ở lượt 57 cách đọc mã chỉ ra sai lớp cho đường duyệt nhóm Studio (tưởng là `Workspace` của kho tri thức, thực tế là chính sách hàng `staff_read` của `deliverables` qua `working_copy`). Thăm dò trong bộ nhớ phải khẳng định hàm đã đổi thật nằm ở nơi route đọc: một route nằm trong nhóm router có hai `dependant` (của route và của context nhóm), phải đổi cả hai; `not` áp lên một generator luôn cho False, nên phải dùng `list(...)`; mã nguồn của một phương thức lấy bằng `inspect.getsource` thì thụt lề, phải `textwrap.dedent` trước khi `compile`.

93. Mỗi lượt mô tả việc đã làm đúng một lần, ở dòng bảng lượt của lưu trữ; mọi dòng khác chỉ nhận một câu trỏ tới. Ở review lần thứ 7, cùng một câu được chép vào 5 chỗ làm năm trường của phiếu thêm 20 987 ký tự trong tám lượt, trong khi review lần thứ 6 đã định ghi ngắn lại.

94. Với fixture `pool`, câu trả lời sạch của mô hình giả phải đúng tập khóa của hợp đồng (bản nháp của fixture có trường `text` mà hợp đồng của chuyên viên không có); một nốt của DAG bị từ chối chỉ chạy lại được sau khi đặt lại `ready_at` ở cả `workforce_runs` và `amc_ops.dag_nodes`.

95. Trước khi so hai danh sách, khẳng định chúng không rỗng: với fixture `pool`, một tuyến chỉ là ứng viên khi worker của nó thăm dò (`take()`) trong vòng mười giây, nên `Lab.drain()` ở lần đầu của một lab mới không điều phối gì; thăm dò trước rồi mới drain, và khẳng định tên các yêu cầu đã ghi.
96. Bộ mặc định đỏ ở chỗ lượt này không đụng tới thì không chạy lại để lấy xanh: tái lập điều kiện ranh giới bằng một phép thử hồi quy tất định (ở đây đặt mốc sửa của tệp khóa đi trước đồng hồ), sửa gốc, rồi chạy lại toàn bộ bộ và ghi cả lần đỏ.

97. Trước khi tra một bảng cho vai khách, đọc chính sách đọc của bảng đó trên PostgreSQL: `brands` chỉ cho nhân viên, nên một tra cứu đạt ở SQLite trả rỗng ở lab. Và không đọc lại dòng sau `commit`: chữ ký của phiên gắn với giao dịch, nên câu trả lời phải được dựng trong giao dịch đã ghi.

98. Trong phép thử duyệt của repo này, dòng `from browser_c3_content_gate import client` không chỉ tránh cảnh báo nhập khẩu: nó làm fixture `api` nhận cơ sở dữ liệu tệp, mỗi yêu cầu một kết nối. Thiếu dòng đó, fixture `client` cùng tên của `tests/conftest.py` chia sẻ một kết nối SQLite cho mọi luồng và máy chủ cục bộ trả lỗi ngẫu nhiên ở khối đọc phiên và đọc thành viên. Trước khi sửa fixture chung, tìm xem kết nối đang được ai dùng: in ra lớp của pool và các kết nối đang được mượn.
99. Ở chế độ giảm chuyển động, mọi chuyển tiếp chỉ dài một phần trăm miligiây nhưng vẫn tồn tại: đọc kiểu ngay sau khi đổi nền sẽ thấy nền cũ, và chuyển tiếp đã kết thúc có thể ở lại trong `document.getAnimations()` khi trang không vẽ khung hình. Đợi tới khi không còn animation đang chạy rồi mới đo; một danh sách rỗng không phải điều kiện đợi được.

100. Cửa sổ của một lần rà lấy tới commit ghi sổ của lượt trước, không phải HEAD: HEAD đã gồm commit mã của chính lượt đang rà (lượt 65: 67 commit thay vì 66, 28 thay vì 27 commit chỉ có phép thử). Điều này lộ ra khi so số của script với dòng lượt, trước khi viết.
101. Trước khi viết kịch bản đóng một hạng mục, in từ tệp thật mọi dòng sẽ sửa: mỏ neo ghi trong tóm tắt sau khi nén ngữ cảnh có thể cũ (lượt 65: dòng «Giai đoạn» của sổ không còn chữ mà tóm tắt trích). Dòng in ra bằng script; mỏ neo gõ tay làm kịch bản dừng ở phép so đầu tiên.

102. Trên PostgreSQL `SELECT … FOR UPDATE` chỉ khóa được dòng đã qua chính sách UPDATE. Một thao tác ghi của phía khách (chính sách chỉ cho INSERT) không được giữ khóa dòng cha: xanh trên SQLite, đỏ trên lab (lượt 66: 3 phép thử). Khóa ở nơi nhân viên ghi, hoặc không khóa khi phép ghi chỉ thêm một dòng và luật được kiểm bằng chính sách và ràng buộc duy nhất.
103. Thứ tự sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`, rồi `append --reason`, rồi mới `auto_lab.py migrate` của lab; bước phát hành lại registry soát theo fingerprint đã ghi. Lượt 66 làm ngược nên lệnh dừng 4 lần, dù dòng migration đã cài và quy tắc này đã có trong ghi chú của phiên làm việc.
104. Route mới có trường mã định danh trong thân thì ghim vào bảng kiểm kê (`tests/test_body_identifier_inventory.py`) ngay trong commit mở module và chạy riêng phép thử kiểm kê (vài giây). Lượt 66 quên nên bộ mặc định đỏ một phép thử ở tệp lượt đó không chạm, phải commit thêm và chạy lại cả bộ.
