# AMC · Lộ trình phát triển và điểm tiếp quản

## MS208 · Tác vụ chờ mô hình và quyền xem số liệu

**Mốc đã kiểm đến MS208.** M1 (truy nguồn và bàn giao) và M3 (kiểm an toàn) đạt L3 trong lab. M2 (năng lực AI) và nghiệm thu V2 còn mở.
AD-13 đã liên kết đủ 24 quy trình V1 với bằng chứng lab. [Sổ điều hành](AMC-AUTO-DEV-LEDGER.md) ghi 4 đầu ra biên tập tĩnh đạt chuẩn AI, 0 đầu ra AI đạt chuẩn khi chạy và 0 đầu ra được doanh nghiệp tiếp nhận.

**Vai trò của MS193.** MS192 xác định cặp tháng có chênh lệch điều chỉnh lớn nhất trong [báo cáo V2-M06](V2-M06-FORECAST.md). MS193 xếp hạng đơn đóng góp vào chênh lệch đó để người có quyền tài chính biết nên kiểm đơn nào trước. Việc đối soát với giao dịch thật vẫn cần nguồn được phép.

**Kết quả MS194.** [Phiếu WF-06](PILOT-WF06.md) kiểm từng bản từ lúc duyệt đến khi dùng hoặc trả sửa. Báo cáo ngoại tuyến tính công, thời gian chờ và ba khoản chi phí trên dữ liệu mô phỏng. Chưa có xác nhận của người sử dụng thật.

**Kết quả MS195.** Kiểm dự toán trước từng lần làm và số dư sau khi sửa theo lệnh mô phỏng. Cần tiếp tục đối chiếu phiếu chấm QA với đúng bản đã dùng.

**Kết quả MS196.** Kiểm phiếu QA từng bản, dừng trước Sales khi thiếu căn cứ hoặc còn lỗi nghiêm trọng. Lần dùng và tiếp nhận thực tế vẫn cần người có thẩm quyền.

**Kết quả MS197.** Liên kết lỗi bản giữ, lệnh sửa, bản duyệt lại và chứng từ từng lỗi trong lab. Giữ riêng chi phí trước Sales.

**Kết quả MS198.** Theo dõi nhiều lần giữ, kiểm lỗi tái phát kể cả sau khi Sales trả bản và tách chi phí mỗi lần sửa. Xác minh 23 liên kết nghiên cứu và [kiểm kê phép thử ngoài mẫu](AMC-TEST-DISCOVERY.md). 50 tệp có hàm kiểm thử chưa thấy cổng CI.

**Kết quả MS199.** [Đối chiếu sổ 06](PILOT-WF06.md) theo từng chứng từ và từng bản trong JSON, tính lại tổng từ các ô đầu vào Excel. Khi lệch, dừng và chỉ ra dòng cần kiểm. Đã kiểm bằng mẫu gốc và dữ liệu XML giả lập trong bộ nhớ. Cần kiểm thêm bản điền lưu bằng Excel thực tế.

**Kết quả MS200.** Đã hoàn thành [kiểm kê AD-32](PILOT-WF06.md#kiểm-kê) và kiểm phân bổ chi phí từng chứng từ theo căn cứ cột G trong lab. [XD-03](AMC-DECISION-PACKAGES.md) đã được chuẩn bị. H801 vẫn chờ lệnh.

**Kết quả MS201.** [Ba đơn và phần còn lại](V2-M06-FORECAST.md#đối-chiếu-phần-còn-lại) khớp sổ phân trang theo bốn nhóm trên SQLite và PostgreSQL trong lab. Đã kiểm lại quyền trong cùng phiên.

**Kết quả MS202.** AD-51(a) đã ghi [thứ tự trường WF-03](WF03-FIELD-ORDER.md). Thử đọc qua PostgreSQL cho thấy Research và Strategy đổi thứ tự dù mã băm chuẩn giống nhau. Mô phỏng này chưa đánh giá chất lượng mô hình.

**Kết quả MS203.** [Đối chiếu biên nhận](AMC-STRATEGY-PROVENANCE-EVIDENCE.md#đối-chiếu-bàn-giao-ms203) kiểm mã lần chạy, phiên bản chia sẻ và lần sửa đã duyệt. Phép thử dùng dữ liệu giả lập. Vẫn cần xác minh lại toàn chuỗi với mô hình được duyệt.

**Kết quả MS204.** AD-27 gom [đề xuất bộ nhớ thương hiệu](DEVELOPMENT.md#bộ-nhớ-thương-hiệu-ms204) chờ người xem quyết định. Đã kiểm lọc khách, quyền tác giả, số truy vấn và mở lại đúng chiến dịch khi đổi lựa chọn.

**Kết quả MS205.** AD-27 có [màn đối chiếu bản dịch](DEVELOPMENT.md#bàn-giao-bản-dịch-ms205) theo tài liệu. Kiểm bản nguồn, phạm vi khách, quyền duyệt độc lập, xác nhận điều kiện và thử lại khi mất biên nhận.

**Kết quả MS206.** AD-27 có [danh sách bản dịch chờ duyệt](DEVELOPMENT.md#bản-dịch-chờ-duyệt-ms206) theo yêu cầu. Mỗi liên kết chỉ mở đúng bản đã chọn. Dùng chung phép kiểm hồ sơ nguồn trong cùng yêu cầu khi cùng chiến dịch và cùng hồ sơ.

**Kết quả MS207.** AD-27 có [màn duyệt công cụ AI](DEVELOPMENT.md#duyệt-công-cụ-ai-ms207) cho từng vai trò trong chiến dịch. Đã kiểm quyền độc lập, thay đổi định nghĩa, hai đề xuất cạnh tranh và mất biên nhận.

**Kết quả MS208.** AD-26 có [kiểm kê chín màn gốc](AMC-UX-INVENTORY.md) theo ba nhóm người dùng. AD-27 bổ sung [tác vụ chờ mô hình](DEVELOPMENT.md#tác-vụ-chờ-mô-hình-ms208) theo khách hàng, đối chiếu chính sách thương hiệu và mở báo cáo theo mã tác vụ. Bằng chứng ở mức kỹ thuật trong lab.

### Ba việc đề xuất làm song song để chuẩn bị pilot

| Nhóm | Việc có thể bắt đầu | Điều kiện hoàn tất |
|---|---|---|
| Nghiệp vụ · XD-03 | Chuẩn bị đối chứng WF-06 cùng nhiệm vụ, kiểm bản điền Excel và rà [hồ sơ 00–06](PILOT-WF06.md). | Có người, nguồn, phạm vi và hạn mức được duyệt trước khi bắt đầu ca thật. |
| AI · M2 | Dùng kết quả AD-51(a) để quyết định có cố định thứ tự trường hay không. Trình chủ dự án quyết định về đơn vị bán (AD-49), bộ nhớ đệm (AD-50) và ngân sách đo. | Sau phê duyệt, đo bộ đề đã chốt, lưu cả lỗi và chi phí, có kết luận độc lập theo tiêu chí đã chọn. |
| Kỹ thuật · AD-39 | Phân biệt phản hồi và bản cần duyệt trùng tiêu đề, trùng phiên bản. | Kiểm hai khách khác nhau, đúng chiến dịch và phiên bản sau khi tải lại. |

**Quyền thực hiện.** Theo mục 0 và 10 của sổ, một điều phối ghi cục bộ, các nhóm khác rà soát song song. Xác minh riêng quyền ghi từ xa, bảo vệ nhánh và ngân sách CI.
**Mở pilot.** H801 vẫn chờ lệnh công việc. Chủ dự án cần duyệt phạm vi, người tham gia, dữ liệu và chi phí. Người có thẩm quyền nghiệp vụ xác nhận phiên bản thực sự được dùng.
**Thời điểm.** Chưa đủ căn cứ hẹn ngày. Khi có phạm vi được duyệt, lịch người nhận và thời gian đo qua lần chạy thử, ước tính theo nhánh lâu nhất cộng thời gian tích hợp và nghiệm thu.

**Phát hành.** Production và Commercial GA vẫn NO-GO. [Các cổng phát hành](SECURITY_AND_GA_BLOCKERS.md) còn mở gồm phục hồi đúng quyền (R71-01) và kiểm tải, lỗi, chi phí của bộ kết xuất (R60-03). Mỗi quyết định phát hành cần phê duyệt riêng.

## Các mốc trước

**MS156 · 28/12/2026.** Theo [bản đồ V2](COMPANY-V2.md), kiểm lần lượt người nhận RFQ, đồng ý và phạm vi, báo giá có thẩm quyền, sau bán và đối soát nguồn. Mỗi bước cần bằng chứng sử dụng và trường hợp từ chối. Mở rộng thiết kế chưa tạo quyền, tác động ngoài hoặc doanh thu.

**V2.0 có hiệu lực từ MS147.** Đọc [bản đồ Marketing và Sales](#ms146) trên cùng P00–P12. Lấy việc từ [sổ mục 0](AMC-AUTO-DEV-LEDGER.md) theo [quy chế](AMC-AUTO-DEV-INSTRUCTIONS.md). Tiêu đề, đề xuất và trật tự công việc ở các mục có ngày cũ chỉ ghi lại lịch sử.

Cập nhật ngày 10/12/2026 theo giờ Việt Nam. Chủ sản phẩm giữ quyền quyết định phạm vi, dữ liệu, ngân sách và phát hành. Mục tiêu là giảm phần việc Marketing và Sales mà cá nhân, đội in-house và agency phải làm lại. Đơn vị giá trị cuối cùng là **một đầu ra đúng revision mà doanh nghiệp thực sự sử dụng và người có thẩm quyền tiếp nhận**. Số đã xác minh hiện tại **0**.

## Nhánh làm việc và các mốc đã gộp

Từ 10/12/2026, PO chọn `main` cho phát triển và bàn giao giữa các máy. Mã giao diện, Landing Mộc, Sales Advice và hàng đợi Catalog cùng có mặt trong checkout. Mỗi mốc nghiên cứu vẫn giữ commit và bằng chứng riêng. Bước kế tiếp là kiểm nguồn gốc bản bàn giao Strategy Hà Nội.

| Phần | Bằng chứng lịch sử |
|---|---|
| Sales Advice, các ca DEV và phương pháp kiểm sản phẩm mới | [Lộ trình tại 8542ca20](https://github.com/datnv41001/ac/blob/8542ca2078707df5372f236b6ed7365d728ef5e5/docs/AMC-ROADMAP.md) |
| Hàng đợi Catalog và quyền QA ở từng điểm tiếp xúc | [Lộ trình tại fb36a00c](https://github.com/datnv41001/ac/blob/fb36a00c8daa1826de92660571d2b6ac1d6f7ede/docs/AMC-ROADMAP.md) |
| CTA đối chiếu SKU/lô và phiếu Catalog | [Lộ trình tại 214a180f](https://github.com/datnv41001/ac/blob/214a180ff1b57b62bc0b2e531adc5c967617f2e3/docs/AMC-ROADMAP.md) |

## Lịch sử lựa chọn công việc tháng 12 trước V2.0

**10/12/2026 · 9 màn nội bộ đã chốt PASS_DEV tại `3be111b3` trên nhánh `research/amc-workspace-focus`.** Reviewer đóng 3/3 điểm: mở thẳng phần Kế hoạch của đúng chiến dịch cả sau đăng nhập lại, đọc rõ nhãn và số đếm Thương hiệu sau khi chạm, mở đúng ID brief khi trùng tên. Hà Nội đã bàn giao đúng tài liệu, Đà Nẵng vẫn chờ QA trên cả desktop 1440 px và Chromium cảm ứng mô phỏng 390 px. Kết luận reviewer lưu ở phiên lịch sử, chưa có bản độc lập tại đây.

**10/12/2026 · PASS_DEV tại `82904378`.** Reviewer chạy đạt 2/2 trên desktop và cảm ứng mô phỏng. Cả bốn lần đọc, gồm sau tải lại, đều trỏ về đúng kế hoạch v1 của Hà Nội, mục tiêu tăng yêu cầu báo giá gỗ tiêu âm cho phòng thu và thời hạn 14 ngày. V2 thời hạn 21 ngày vẫn chờ duyệt. Tài liệu Hà Nội đã bàn giao đúng ID; Đà Nẵng vẫn chờ QA. Tài liệu Hà Nội trong lượt này được tạo sẵn cho chiến dịch. Biên nhận và kết luận reviewer thuộc phiên lịch sử.

**13/12/2026 · Milestone M3 chốt ở L3 trong lab, chưa PASS_DEV.** Hai hạng mục AD-04, AD-05 đạt tín hiệu: tám dạng tấn công hoặc sự cố bắt buộc có bộ phép thử âm trên mã hiện có, trừ phần còn thiếu của hai dòng đã có hạng mục (webhook: AD-56; tenant tạm ngưng: AD-52); tiêu chí (5) đạt kèm một ngoại lệ đã ghi (AD-53); báo cáo tám câu ở [lưu trữ phần A](AMC-AUTO-DEV-ARCHIVE.md). Việc còn lại: chạy lại bộ PostgreSQL đầy đủ (AD-55), AD-14 đến AD-19; bốn module trong sandbox (AD-06 đến AD-09) là giai đoạn kế tiếp.

**11/12/2026 · Milestone M1 chốt ở L3 trong lab, chưa PASS_DEV.** Ba hạng mục AD-01, AD-02, AD-03 đạt tín hiệu; báo cáo tám câu ở [lưu trữ phần A](AMC-AUTO-DEV-ARCHIVE.md). Trong lúc chốt đã lộ và sửa một hồi quy chia sẻ trên PostgreSQL (AD-43). Việc còn lại: AD-39, AD-40, AD-42, AD-44, AD-45; năng lực AI chưa chứng minh; Business-accepted Marketing Work Units = 0.

**11/12/2026 · Đã chạy trong lab tới L3, chưa PASS_DEV.** Tài liệu Strategy do kế hoạch Hà Nội v1 giao tạo đã đi qua ký độc lập, duyệt QA, chia sẻ tới người nhận thử nghiệm; trang nhận có khối kế hoạch v1 với thời hạn 14 ngày. Chuỗi truy nguồn từ bản người nhận về kế hoạch được kiểm bằng `scripts/provenance_chain.py`: 13 mắt xích khớp, 3 mắt xích thiếu, 0 lệch. Chi tiết, giới hạn và thách thức phản biện ở [bằng chứng truy nguồn](AMC-STRATEGY-PROVENANCE-EVIDENCE.md). Toàn bộ do một phiên tự tạo và tự kiểm; chưa có reviewer độc lập, chưa có người dùng thật. Business-accepted Marketing Work Units = 0.

**Điểm tiếp tục · Một tài liệu Strategy do kế hoạch Hà Nội v1 giao tạo (đề xuất, chưa chạy).**

1. Chụp biên nhận v1 đã duyệt trước khi tạo tài liệu: ID chiến dịch, ID/revision/digest kế hoạch, ID brief, ID và digest manifest. Giữ v2 ở trạng thái chờ duyệt và tài liệu Đà Nẵng trùng tiêu đề làm đối chứng.
2. Dùng đường sản xuất Strategy hiện hữu. Đối chiếu biên nhận xếp việc và ID lượt chạy với v1 và manifest. Dùng chính ID tài liệu mà lượt chạy trả về ở bước QA; lưu revision QA và digest nội dung. Nếu đường này cần gọi model mới, dừng để PO duyệt riêng.
3. Kiểm trên máy tính và điện thoại mô phỏng. Chỉ chia sẻ khi chuỗi từ tài liệu về v1 đã khớp. Sau tải lại, từ ID bản chia sẻ và số phiên bản, đối chiếu ID tài liệu và digest nội dung mà người nhận đọc với bản QA, rồi lần ngược qua lượt chạy và manifest đến v1. Bản v2, tài liệu cùng tên khác chiến dịch, hoặc tài liệu tạo tay cùng chiến dịch đều phải bị loại khi đối chiếu nguồn gốc. Giữ Đà Nẵng chờ QA. Chỉ đề xuất PASS_DEV khi reviewer có thể tự lần lại toàn bộ chuỗi từ các biên nhận.

**Mốc 10/12/2026 · Landing Mộc PASS_DEV.** Tại `2e633f12bcce516230afa97ff3d3d431dcc0aa36`, cả 3/3 lượt bấm gửi từ bố cục Giới thiệu, Quy cách và Yêu cầu nhanh đến đúng inbox Sales trên Chromium/SQLite. Reviewer đóng 3/3 finding về phạm vi HN cạnh giá, giới hạn biểu mẫu thử 1–100 hộp và ngày lịch/consent trên thẻ. Có thể lần lại theo `docs/evaluation/moc-rfq/click-to-sales/` tại commit trên. Mốc đạt là Sales đã nhận đúng việc trong DEV.

**Kết quả phiếu Mộc 8 hộp.** Reviewer chấm bản nháp do Codex soạn dùng ngay cho phản hồi sơ bộ trong DEV. Chưa có giá hiện hành áp dụng cho Cơ sở thử A hoặc xác nhận khả năng giao 12/12. Bàn giao Landing → inbox đã đạt trong DEV; dừng ca ở đây. H801 giữ WORK_ORDER_PENDING, chưa thử tại quầy. Business-accepted Marketing Work Units = 0.

**Đề xuất thứ tự hoàn thiện, mỗi lần một phần.** Luồng đầu tiên là làm một chiến dịch nhận yêu cầu báo giá cho một sản phẩm. Mỗi phần có một người nhận, một đầu ra và một điều kiện xong.

    AMC V1 · Agency và In-house
    ├─ Phạm vi và nền tảng · đã có charter, catalog, mã và bằng chứng từng phần
    ├─ Một chiến dịch báo giá · đang hoàn thiện trong DEV
    │  ├─ 1. Brief và nguồn → hồ sơ để Strategy nhận · điểm bắt đầu đề xuất
    │  ├─ 2. Research và Strategy → quyết định về người mua, thông điệp, CTA
    │  ├─ 3. Content, SEO và QA → bản nội dung được duyệt và truy được nguồn
    │  └─ 4. Landing → Sales → phản hồi sơ bộ · đã có bằng chứng từng đoạn ở Mộc
    ├─ Sử dụng thật → người có thẩm quyền nhận việc, ghi công sửa và chi phí
    ├─ Mở rộng từng luồng → Creative, Video, kênh, CRM, đo lường và vận hành định kỳ
    └─ Phát hành V1 → kiểm coverage charter, bảo mật, restore, vận hành và thương mại

**Sau khi truy được bản bàn giao về kế hoạch v1, trở lại luồng nghiệp vụ Mộc.** Mở brief Mộc và nguồn đã lưu bằng đường tiếp nhận hiện hữu. Kiểm một đầu ra cho người phụ trách Strategy: họ có đọc được sản phẩm/SKU, ai mua, việc người mua cần làm, mục tiêu kinh doanh, phạm vi và nguồn nào được phép dùng không? Chỗ thiếu phải nêu rõ ai xác minh và quyết định nào phải chờ. Chốt khi reviewer lần được từng dữ kiện quan trọng về nguồn, nhận ra giả định và xác định có thể nhận brief hay phải trả lại đúng một lý do hoặc danh sách thiếu cụ thể. Nếu bằng chứng hiện có đã đủ thì ghi nhận, không viết lại tính năng. Nếu thiếu thì sửa trong phần này. Sau khi chốt mới chuyển sang quyết định Strategy. Cây trên là thứ tự ưu tiên nghiệp vụ; bảng P00–P12 bên dưới giữ nguyên lộ trình chính thức.

1. Đọc mục này, đầu [HANDOFF](../HANDOFF.md), [sổ trạng thái](IMPLEMENTATION_STATUS.md) và [các cổng phát hành](SECURITY_AND_GA_BLOCKERS.md). Đối chiếu nhánh, SHA/tree, diff và việc chưa push trước khi viết. Nhánh chính là `main`. Một nhánh nghiên cứu hoặc một file trên máy chưa chứng minh main có chức năng đó.
2. **Ưu tiên lượt DEV tiếp theo là kiểm nguồn gốc tài liệu Strategy đến tận bản bàn giao như trên.** Sau mốc này, trở lại bàn giao brief và nguồn cho Strategy trong luồng nghiệp vụ Mộc. Chỉ ghi nhận sử dụng thực tế khi có work order và bằng chứng tiếp nhận. AMC-EDITOR-CLAIM-01 ở phần dưới là mốc lịch sử.
3. Mỗi lượt chọn một việc mà người nhận có thể dùng hoặc đánh giá, ghi giả định, tìm bằng chứng ngược, viết phép thử chặn lỗi rồi thực hiện. Tách thử thuận, thử nghịch và phần chưa đo. Mỗi milestone đã xong ghi commit, tree, artifact, người nhận, việc kế tiếp và điều kiện dừng. Kiểm thử trên main local trước khi cập nhật main trên GitHub theo quyền PO đã cấp.
4. Khi bị chặn, giữ lần trả về đầu, lý do, chủ quyết định và điều kiện mở lại. Tiếp tục việc độc lập đứng kế trong hàng ưu tiên. Kiểm nguồn và công nghệ trong lúc xử lý vấn đề cụ thể theo [sổ nghiên cứu](research/AMC-APPLIED-SOURCES.md). Cập nhật con trỏ trong cùng thay đổi nếu bước kế tiếp đã đổi.

## Bản đồ bằng chứng lịch sử tại thời điểm lập hồ sơ

| Phần việc | Đã quan sát hoặc được reviewer nghiệm thu | Điều quyết định bước kế |
|---|---|---|
| Main và các nhánh | GitHub main tại `9d456b213f9723ae31a714e6d409cc8f49ee3f70` sau #85. #83, #86, #87 đang draft tại lần đọc. Sales local `ef7932bf363fc13f3aef5da87895015c4ec5bf34`, tree `145cdc03a9d40510b5aad6209ee007b7819eb31c`. | Reviewer cần SHA và evidence của đúng nhánh. Hồ sơ nghiên cứu đến sau đầu HANDOFF cũ trên main. [Main đã đối chiếu](https://github.com/datnv41001/ac/tree/9d456b213f9723ae31a714e6d409cc8f49ee3f70) |
| Nền tảng và phòng Marketing | Hồ sơ C1–C3, PostgreSQL core v26, Business Profile, nguồn có revision, Director, Workforce, registry, Studio có các phần chạy được. Có hành trình tổng hợp cùng brief/manifest/run qua Content, Storyboard, QA, preview, landing, visit, submission và CRM. | Kiểm ID, scope và revision khi bàn giao. Tên campaign giống nhau không đủ để nối hai receipt. Hồ sơ AIRC-500 chỉ áp dụng cho lần chạy và hợp đồng cụ thể. [Sổ năng lực](evaluation/DEPARTMENT-CAPABILITY-REGISTER.md) |
| Tiếp quản tri thức | #65 chấp nhận KC-01–07 trong phạm vi tài liệu. Cold handoff từ xa PASS_WITH_CONDITIONS. | Full blindness và bàn giao vận hành toàn phần chưa xác minh. [Kiểm toán](evaluation/knowledge-handoff/KC-AUDIT-01.md) |
| Vận hành | Mailbox 6/6 ca và bốn đối chứng trong lab. Renderer phase 1 đạt 24/24 batch, 36/36 request và 56/56 probe ở concurrency 1/2. | R60-03 production và R71-01 OPEN. Restore BLOCKED do authority sau recovery point. Giữ cả các lượt STOP. [Hồ sơ vận hành](evaluation/bounded-operations/README.md) · [Run renderer](https://github.com/datnv41001/ac/actions/runs/46565638356) |
| Marketing Intelligence | RS-01/02 và WF-03 có bốn bản static editorial qua reviewer. D2.1 trên 32 slot cho thấy thiếu coding thì 0/8 tự chọn được phương pháp, coding đúng trích dẫn nhưng sai nghĩa thì 8/8 chọn sai. D3.1 H/A/B có 24/24 first return, Strategy 0/24. A 21/80, B 23/80. Model quality FAIL, ưu thế model INCONCLUSIVE. | Giữ WF-03 baseline. Nghiên cứu phải chứng minh ảnh hưởng đến quyết định Marketing. Kết quả D3.1 ưu tiên hơn dòng “A/B chưa chạy” lịch sử. [Thiết kế H/A/B](../engineering/mi04-live/MATCHED.md) · [Run A](https://github.com/datnv41001/ac/actions/runs/46618422472) · [Run B](https://github.com/datnv41001/ac/actions/runs/46621552051) |
| Semantic và Decision Engine | D3.2 #86 CHANGES_REQUESTED. Holdout 190/300, positive Strategy 0/11, Recovery 30/30, 2/2 DENIED, 123/123 quan hệ insufficient. D3.2.1 #87 dừng ở guard. Revision domain `e28e0e7a1b888b3a099adb7d63625719033f8822`, adapter `d076be8d22ed7d2f6f8771093df610684f47e4d5` đạt cold 2/2, G2 16/16, parity 6/6. Suite lịch sử 614 pass, 29 fail, 333 skip. | R01–04 chờ reviewer. Runtime integration BLOCKED. Decision Study 24/24 NOT_RUN. TOOLCHAIN_PREP_BLOCKED đến khi có builder, chủ sở hữu, quyền acquisition, nơi nhận và ngân sách. [PR #86](https://github.com/datnv41001/ac/pull/86) · [PR #87](https://github.com/datnv41001/ac/pull/87) |
| Business Validation | MS193 xác minh phiếu chấm và workbook 06. Chưa xác minh đủ bộ 00–05 dành cho H801. H801 chỉ là development case. Attempt thử Guide dừng trước render. Component-02 import xong, admission từ chối, compose/preview đều 0. | WORK_ORDER_PENDING. Mở lại H801 chỉ theo đúng điều kiện PO. Tách bằng chứng viết tay, DEV và việc người thật đã nhận. [Nhiệm vụ sản phẩm](PRODUCT_MISSION.md) |
| Sales Advice và thùng hỗn hợp | Nghiên cứu local đã kiểm các đại lượng, vật được đo, SKU và phạm vi. Mốc `1a03e2e8` có 27 ca DEV và 10 đối chứng âm cho bàn giao. Mốc `ef7932bf` kiểm 54 ca DEV giữ decision/claim, 24 lời đáp đổi cách nói, 10/10 test tập trung. Chưa mở 12 ca kín. | Catalog là fixture. Content và Landing dùng hàm thật trên fixture. QA DEV phát hiện câu thêm sai, Sales đọc nguồn hiện hành. API Catalog, Studio, ACL PostgreSQL, CRM thật và thời gian nhân viên chưa được xác minh trong lượt Sales. [Ca và giới hạn](../research/sales_advice/MIXED-CARTON.md) · [Mã kiểm bàn giao](../research/sales_advice/test_mixed_handoff.py) |

**Các bộ đếm hiện tại** · AI-qualified static editorial 4 · AI-qualified runtime 0 · Business-accepted Marketing Work Units 0. Production và Commercial GA vẫn NO-GO. Technical Qualification cần kết quả từ mã tại SHA cụ thể. Marketing Professional Qualification cần rubric nghiệp vụ có revision. AI-qualified Work Unit cần reviewer AI khóa phiếu của chính đầu ra. Business acceptance còn cần bằng chứng sử dụng và người có thẩm quyền nhận. Các góc nhìn của cùng một AI được ghi dưới cùng một reviewer.

## Danh sách ưu tiên lịch sử trước MS147

Ba hành trình giúp quyết định một đề xuất có đáng làm. **Người bán lẻ/cá nhân** cần trả lời một câu hỏi mua hàng trong cùng lượt, nhận phần đã xác minh và một yêu cầu cụ thể cho Catalog. **Đội B2B in-house** cần đưa một RFQ đúng sản phẩm, consent và điều kiện thương mại đến người có quyền báo giá; đo số trường Sales phải hỏi lại. **Agency nhiều khách** cần tái sử dụng cách làm nhưng tách nguồn, tài sản và chữ duyệt từng client; đo số lần phải gửi lại bản sửa và kiểm việc khách B đọc dữ liệu khách A bị từ chối. Đây là hành trình mục tiêu. Thời gian tiết kiệm, tỷ lệ chuyển đổi và giá trị thương mại chỉ ghi sau khi có quan sát thực.

| Thứ tự | Người nhận và vấn đề | Việc theo thứ tự | Khi nào chuyển bước |
|---|---|---|---|
| 1 · Sales → Content → Landing | Editor cần sửa lời văn mà Sales vẫn biết phần nào đã được xác minh. | Khóa SKU cha/lô/revision → ghi claim đã duyệt → sửa copy → QA duyệt bản sửa → tạo preview/rebind tại Sales. | Ca thuận có bản mới được duyệt. Ca chia đều số món, bỏ qualifier, dùng scope cũ và thu hồi phải bị chặn. Xem phiếu bên dưới. |
| 2 · Thẩm định Sales Advice | Reviewer cần biết khả năng xử lý câu hỏi mới. | Khóa candidate và schema → giao evidence DEV → reviewer kiểm khóa 12 ca/6 cặp → xin quyền chạy holdout riêng → giữ từng first return → reviewer chấm ANSWER/PARTIAL/HOLD. | Chưa có quyền mở 12 ca. Báo số claim sai, câu hỏi đã đáp, bước xác minh có dùng được, theo mẫu số thật. |
| Khi có work order · AMC-MWU-FIRST | Sales thật cần đối chiếu mẫu H801 và giải thích một thùng tại quầy. | Chủ nghiệp vụ xác nhận nhu cầu, sản phẩm/lô, nguồn P1, hành động, ca làm và người nhận → PO chốt công/tiền → một draft WF-06/1 → editor → QA độc lập → Sales sử dụng → người có thẩm quyền nhận đúng revision. | Kit hiện hữu, 5 vai trò, rubric 10 mục và hard failures. Đo cả công kiểm nguồn, phần tạo bản đầu phân bổ, sửa riêng Editor/QA và chi trực tiếp. Trần đề xuất 90 phút cộng gộp/600.000 VND chờ duyệt đơn giá. Consent, nhân sự và chứng từ lưu riêng. |
| 3 · Research → Strategy | Planner cần chọn hành động kể cả khi bằng chứng trái chiều. | Tách fact/observation/hypothesis → gắn excerpt, revision, qualifier, episode → hai giải thích nếu đủ căn cứ → bằng chứng phân biệt → CTA, owner, quy tắc đổi hướng hoặc HOLD có việc giao. | So reviewer trên bộ mới đã khóa. Báo precision/recall, false acceptance/rejection, phản chứng bỏ sót, material edits, baseline, phí. KPI chỉ từ measurement contract. Decision Study cần quyền và admission riêng. |
| 4 · Studio và Creative | Người làm nội dung cần bản giao biên tập được, đúng kênh, đọc được trên thiết bị thật. | Content → SEO → storyboard → QA → preview phụ đề/ảnh → landing → đối chiếu claim và CTA xuyên suốt. | Mỗi PR frontend có ảnh thật desktop/tablet/mobile, bàn phím, đọc được ở light/dark, trạng thái lỗi, thời gian tải và receipt của phiên bản. [Design system](AMC-DESIGN-SYSTEM.md) |
| 5 · Kênh, Sales và Analytics | Agency và đội in-house cần chuyển việc có consent từ chiến dịch đến CRM và báo cáo. | Shadow export theo kênh → kiểm điều kiện listing → form/consent → lead + người nhận → đối soát đơn/hủy/hoàn → cohort report. | Truy được scope, event, numerator/denominator, cửa sổ, dedup, owner và revision. Thiếu primary phải hiển thị no_approved_primary. Mở quyền đọc, đăng hoặc chi theo từng adapter. |
| 6 · Hạ tầng và phát hành | Chủ vận hành cần giữ quyền thu hồi qua sự cố và biết giá thành dịch vụ. | So writer còn sống với journal độc lập → xác minh coverage sau recovery point → fence, replay, isolation → chỉ diễn tập sau ủy quyền. Đối soát ba sổ thuê bao, phí dịch vụ agency và chi phí phân phối. | Chủ dữ liệu, DBA, Security, tài chính và PO quyết đúng phần được giao. [Restore](evaluation/bounded-operations/RESTORE.md) · [Release gates](SECURITY_AND_GA_BLOCKERS.md) |

### AMC-EDITOR-CLAIM-01 · Phiếu tiếp tục 15 trường

| Trường theo AGENTS.md | Nội dung |
|---|---|
| 1. Task ID | AMC-EDITOR-CLAIM-01. |
| 2. Background | Luồng DEV hiện đối chiếu toàn văn với bản tất định. Nó phát hiện được câu thêm sai trong HTML. Cần kiểm một vòng đời biên tập có sửa hợp lệ và QA phê đúng revision. |
| 3. Business objective | Editor được sửa cho dễ hiểu. Sales biết tổng số món, biết phần nào phải hỏi Catalog, khỏi đoán hoặc bắt khách hỏi lại toàn bộ. |
| 4. Canonical references | [Đặc tả](PRODUCT_SPEC_V1.md), [chính sách và QA](SECURITY_AND_GA_BLOCKERS.md), [fixture và bài học thùng hỗn hợp](../research/sales_advice/MIXED-CARTON.md). |
| 5. Current baseline commit | datnv41001/ac, nguồn Sales local tại ef7932bf363fc13f3aef5da87895015c4ec5bf34. Xác minh lại parent, nhánh và diff lúc bắt đầu. |
| 6. Scope | Nghiên cứu DEV tất định với kho fixture Sales hiện có. Dùng lại hai entry point Content/Landing, receipt QA và kiểm binding phù hợp. |
| 7. Non-scope | API Catalog, PostgreSQL, Studio E2E, dữ liệu doanh nghiệp và xuất bản là các bước có quyền riêng. 12 ca kín thuộc reviewer. |
| 8. Functional requirements | Có tổng thì nói tổng. Chỉ nêu số món từng SKU có nguồn đúng lô. Thiếu tách SKU thì trả PARTIAL và xin nhãn/bảng kê. Thiếu toàn bộ số liệu tin cậy thì HOLD phần số lượng. Chặn nháp thêm cam kết hoặc câu chia đều. |
| 9. Technical constraints | Python 3.12.14 standard library trong môi trường DEV đã duyệt, fixture tổng hợp, guard socket/process, môi trường con bỏ credential. Unit test chỉ chứng minh chức năng. |
| 10. Acceptance criteria | Một chỉnh sửa hợp lệ có owner, revision/digest mới và QA đúng bản đi qua Content, HTML, meta và Sales. Bản chưa duyệt, trang cũ, đọc sai brand/lô, thu hồi nguồn, chia đều và mất qualifier phải có lý do chặn. |
| 11. Test requirements | (1) Chạy ca đối chứng hiện hữu. (2) Khóa snapshot. (3) RED cho sửa copy hợp lệ được duyệt. (4) GREEN bằng thành phần có sẵn. (5) Kiểm các ca âm và một ca đủ số từng SKU. (6) So first returns và bất biến cũ. |
| 12. Security requirements | Đọc/ghi trong checkout DEV và thư mục evidence được phép, dữ liệu tổng hợp. Tái kiểm quyền ở lúc nhận. Dừng trước thao tác với bên ngoài hoặc khi cần thay baseline. |
| 13. Documentation requirements | Cập nhật hồ sơ Sales, đầu HANDOFF và con trỏ ở đây. Nêu lớp nào là fixture, lớp nào chạy code thật, có sửa runtime hay chưa. |
| 14. Required evidence | Input/revision, digest từng nguồn, bản trước/sau sửa, QA receipt, HTML và metadata thực trả, quyết định Sales, lý do từng ca bị chặn, kết quả test và SHA/tree. |
| 15. Stop, rollback, handoff | Dừng ở sai scope, mất dấu nguồn hoặc cần quyền mới. Cô lập thay đổi ở nhánh nghiên cứu. Giữ cả kết quả âm. Bàn giao reviewer chấm chất lượng lời tư vấn và khả năng truy vết. |

**Lời đáp thật trong DEV.** Với nguồn tổng T và dòng số lượng A, candidate đã trả `PARTIAL` và nguyên văn “Mỗi thùng SET-47 (lô xanh) có 12 món. Trong đó, mã VA-2 có 5 món. Chưa xác nhận số món cho SKU VB-7. Cần đối chiếu bảng kê đóng gói của đúng lô.” Case `fixed-missing-line`, tệp `frozen/components/fixed-missing-line/sales.json` trong CARTON-REPLY-REVIEW.zip, SHA-256 của ZIP `530a2116236ef0039c4038a963ae0016ab5907a9b33076adae29e362ab074c30`. Trong lượt biên tập tiếp, lời văn có thể đổi sau duyệt nhưng phần thiếu của VB-7 vẫn phải hiển thị. Khi kiểm Landing, đọc cả HTML và metadata.

## Kiến trúc và cách làm việc như một phòng Marketing

| Lớp trong charter | Đầu vào → người nhận và trách nhiệm | Bằng chứng cần ở ranh giới |
|---|---|---|
| SaaS Core | Chủ tài khoản → workspace, team, entitlement. Cá nhân có một người nhận, agency quản lý client riêng, in-house theo brand/phòng ban. | Actor, tenant, client, brand, mức quyền, hồ sơ thu hồi. |
| Business Knowledge | Người giữ danh mục và thương hiệu → snapshot nguồn được phép dùng. | SKU cha/con, scope, đơn vị/qualifier, phiên bản, ngày hiệu lực, chủ xác nhận. |
| AI Workforce | Director nhận brief → giao work order cho vai trò có skill/adapter đã ghim. | Run/attempt, đầu vào/công cụ được đọc, budget, dependency, quyền lúc nhận kết quả. |
| Marketing Operations | Research → Strategist → Planner → Content/Creative/Sales → QA. Một vai trò chịu trách nhiệm cho từng quyết định. | Claim, giả thuyết, lựa chọn, CTA, tiêu chí review, revision của đầu ra và người nhận. |
| Execution Gateway | Chủ kênh duyệt bản cuối → dispatcher hành động trong hạn mức. | Scope còn hiệu lực, idempotency, remote receipt hoặc lý do STOP. |
| Business Outcomes | CRM/người sử dụng/người nhận → kết quả và chi phí thực. | Consent, công tạo và sửa, quyết định của người có thẩm quyền, số liệu đo/thiếu. |
| Continuous Learning | Reviewer trả lỗi → backlog có thứ tự → đối chứng mới → cập nhật skill theo revision. | Score lock, mẫu số, first returns, diff, quyết định giữ/loại và rollback. |

Đối với **cá nhân**, giao một câu trả lời, việc cần xác minh và nguồn trong một màn hình. Với **in-house**, giao rõ Catalog giữ dữ kiện, Editor chỉnh lời, QA ký đúng phiên bản, Sales dùng. Với **agency**, thêm phạm vi client/SOW, quyền xem và phê duyệt của từng khách, ngân sách và sổ phản hồi. Khi dẫn xuất tài sản qua nhiều vai trò, giữ cùng ID brief, SKU, manifest, campaign và lineage đúng scope. Thực hiện theo [sứ mệnh](PRODUCT_MISSION.md), [danh mục công việc chi tiết](AMC-WORK-BREAKDOWN.md) và [phân công qua 24 workflow](../research/sales_advice/WORKFLOWS.md).

**Thang bằng chứng** · L0 đặc tả → L1 có mã → L2 kiểm kỹ thuật → L3 xác minh tích hợp → L4 nghiệm thu nghiệp vụ có ghi người/AI chấm → L5 cho phép production → L6 giá trị thương mại được xác minh. **Quyền thao tác** dùng bảng A0–A6 riêng trong đặc tả. Đọc nguồn, soạn nháp, giao bản được duyệt, đăng công khai, chi tiền, làm việc tài chính/phá hủy hoặc tự thay đổi đều cần xét theo đúng loại quyền. [Đặc tả và phân quyền](PRODUCT_SPEC_V1.md)

## Mười ba pha của charter

Các pha dưới đây là lộ trình chính thức của sản phẩm. Thứ tự giao việc hằng lượt nằm ở bảng ưu tiên phía trên. Chỉ nâng mức phần việc khi có bằng chứng của chính phần đó.

| Pha | Bước nhỏ theo thứ tự | Điều kiện qua pha cần reviewer kiểm |
|---|---|---|
| P00 · Baseline | Đọc charter → đối chiếu main/head/tree → xác định evidence → chỉ ra gap. | Người tiếp quản tìm được SHA và lần trả về đầu, kể cả lần thất bại. |
| P01 · 37 vai trò | Gắn owner → đầu vào hợp lệ → skill/policy → đầu ra → người nhận. | Mỗi vai trò được tuyên bố chạy có invocation thật và test từ chối vượt quyền. |
| P02 · Chuyên môn | Brief → nguồn → giả thuyết → chiến lược → nháp Content/SEO → chấm độc lập. | Quyết định cụ thể, có phương án thay thế, bằng chứng phân biệt và điều kiện HOLD. |
| P03 · Knowledge | Nạp P1 → chuẩn hóa identity → qualifier/revision → projection → rút nguồn và thử đọc lại. | Actor không còn quyền không nhận claim sau thu hồi. Sai đơn vị/scope bị chặn. |
| P04 · Creative | Concept → brief ảnh/video → assets → storyboard/phụ đề → editor/QA → preview. | Có file xem được, license tài sản, lời thoại/ảnh đúng nguồn và phản hồi sửa đúng revision. |
| P05 · Dữ liệu có quyền | Chọn nguồn → chốt quyền/retention → đọc tối thiểu → đối chiếu độ tươi → ngắt kết nối. | Receipt đọc, quyền thu hồi hoạt động, thiếu dữ liệu được ghi rõ. |
| P06 · CRM và kết quả | RFQ → consent → người nhận Sales → giao dịch/hủy/hoàn → đối soát. | Khóa nối đúng tenant/campaign/run; có thể lần về giao dịch gốc. |
| P07 · Đầu nối thực thi | Phân loại action → preview → cho phép riêng → ghi receipt → dedup/rollback. | Hết quyền, sai đích, timeout và retry có kết quả xác định. |
| P08 · Tự vận hành | Lịch tuần/tháng → cấp việc → giám sát → pause/escalate → bàn giao kỳ. | Có bằng chứng trọn chu kỳ, việc quá hạn, giới hạn ngân sách và recovery. |
| P09 · Phủ charter | Đối chiếu từng module/WF → lấy gap theo ảnh hưởng → ghép người nhận → E2E. | Đủ 49/37/24 có trạng thái và căn cứ riêng; mục mới có đặc tả giữ đúng trạng thái. |
| P10 · Thương mại | Gói → entitlement → usage → hóa đơn/đối soát → margin và support. | Chống ghi kép, tách ba sổ và truy được khoản chưa đo. |
| P11 · Bảo mật & vận hành | Khoanh trust boundary → kiểm quyền → journal authority → thử recovery theo grant → đối soát lại. | Reviewer vận hành/security có bằng chứng scope, độ mới và stop/cleanup. |
| P12 · Nghiệm thu V1 | Tổng hợp evidence theo mục tiêu người dùng → pilot thật → rà license/SLO/chi phí → quyết định phát hành. | PO, nghiệp vụ và các chủ gate ký đúng quyền. Production và Commercial GA cần quyết định riêng. |

## Bảo toàn tri thức ở mỗi lần giao

Ghi **đã làm / đang làm / bước kế / chủ quyết định / điều kiện dừng**, SHA/tree, liên kết test hoặc output, điều chưa đo và chi phí thực nếu có. Trước khi công bố, rà diff, thông tin riêng và triggers CI/preview. Bằng chứng kín chỉ ghi digest, mô tả phạm vi và kênh tiếp nhận được phép. Khi có công nghệ mới, lưu ngày/phiên bản, license, nhu cầu, baseline đối chứng, lợi ích đo được, chi phí/rủi ro và đường quay lại. Một thay đổi có ích đi vào đúng module, tài liệu và quy trình đang có. [Quản trị tri thức](KNOWLEDGE_MAP.md) · [Tái sử dụng nguồn mở](GITHUB_RESEARCH_AND_REUSE.md)

<a id="ms146"></a>

## Marketing và Sales cùng xử lý một nhu cầu · V2.0 · MS146–MS147

Ngày 27/12/2026, chủ dự án giao mở rộng sản phẩm sang Sales theo Master Prompt V2.0. Đây là bản đồ triển khai trên P00–P12 của AMC. Sổ điều hành giữ trạng thái công việc. Đặc tả và catalog V1 là đường cơ sở cho phạm vi V2.0. Mốc kiểm kê là 7828c1be. [Ma trận module](AMC-ACCEPTANCE-MATRIX.md), [quy trình](AMC-WORKFLOW-MATRIX.md) và [vai trò](AMC-WORK-BREAKDOWN.md) giữ chi tiết từng mục. Bằng chứng của một tiêu chí trong lab không xác nhận toàn bộ hành trình.

### Quyết định của người sử dụng

Chủ doanh nghiệp cần biết khách cần gì, ai xử lý và phần kết quả nào có thể quy cho chiến dịch. Marketing cần biết lý do Sales nhận hoặc từ chối để sửa nhắm chọn, câu hỏi, điều kiện sử dụng và thông tin giá. Sales cần biết nguồn, sản phẩm, mục đích liên hệ, điều còn thiếu và ai chịu trách nhiệm. Chỉ quy doanh thu khi giao dịch được xác nhận và nối được nguồn hợp lệ. Tách riêng hủy, hoàn, chi phí phục vụ, ngân sách truyền thông và doanh thu thuê bao.

| Chặng và nhóm người dùng | Giữ hoặc tái sử dụng trên main | Mở rộng và tiêu chí kiểm chứng |
|---|---|---|
| Thị trường, phân khúc và định vị · WF-03/04/05 | market_observations, icp_profile, quarter_strategy, rival_prices, campaign_gtm | Đối chiếu hồ sơ mục tiêu với lý do từ chối theo sản phẩm. Khi nguồn hết hiệu lực, giữ phần chưa biết. Mục tiêu Sales, chỉ tiêu nhóm và dự báo vẫn cần thiết kế. |
| Tiếp nhận khách dịch vụ · WF-01/02 | lead_desk, commercial, quotes, contracts, brand_memory | Dùng lại phạm vi tenant và client. Biểu mẫu trùng có thể tách lại. [WF-01](WF-01.md) đối chiếu trong lab, chưa xác minh chủ số điện thoại hoặc email. [WF-02](WF-02.md) kiểm rút ảnh mẫu khi đang soạn, chưa nhận tệp của khách. |
| Giao việc và sản xuất · WF-06/07/08 | campaign_planner, campaign_schedule, c3_studio_routes, campaign_channels, production_studios | MS155 kiểm WF-06 với hai brief trùng tên, hai người nhận và hai lượt chạy. Gửi lại theo thứ tự ngược giữ đúng biên nhận và phân công trong lab. MS150 kiểm riêng WF-07 khi mô tả SEO mất điều kiện, từ chối ký đến khi sửa và duyệt lại. Nội dung Sales phải giữ phiên bản SKU, điều kiện giá và chữ ký trước bàn giao. |
| Kênh và chuyển đổi · WF-09/10/11/12/13 | campaign_operations, community_desk, reply_drafts, page_structured_data, ad_accounts, production_landing | WF-11 thiếu đề xuất gắn URL được duyệt. Chỉ nối phản hồi khi có mã nguồn tương ứng. Không suy diễn nhu cầu từ lượt xem. Các kênh ngoài vẫn khóa ghi. |
| Nuôi dưỡng, PR, thương mại · WF-14/15/16 | contact_sequences, influence_execution, marketing_catalog, case_split | Phải phân biệt mục đích, quyền và kênh của từng người. Khi rút đồng ý giữa hai bước, dừng đúng nơi. Cần phát triển quy trình chăm sóc, gia hạn, mua lại theo sự cho phép mới. |
| Ghi nhận, báo cáo và tối ưu · WF-17/18/19 | figure_snapshots, weekly_report, period_report, optimization_questions | Đối soát trùng, dữ kiện thiếu và điều chỉnh muộn. So sánh theo nguồn và nhóm khách khi có quyền. Chưa suy ra ROI hoặc dự báo từ một tập thử. |
| Tư vấn và tiếp nhận · WF-20 | business_intake, campaign_operations_crm, campaign_role_desk, campaign-role-desk.js | MS146 trả lại lý do cho điều phối. MS149 xếp hàng chờ theo lần giao hiện hành và cảnh báo quyền. Còn thiếu chính sách lịch và hạn theo cấu hình. Cần tách báo giá cho người mua khỏi báo giá dịch vụ của agency. |
| Phản hồi, hỗ trợ, vận hành · WF-21/22/23/24 | delivery, change_points, revision_rounds, support_desk, weekly_handover, billing_callbacks | WF-22 MS151 kiểm lịch sử sau sao lưu. [MS152](evaluation/bounded-operations/RESTORE.md#ms152) đối chiếu trạng thái thu hồi khi tiến trình con dừng đột ngột trong lab. [MS153](evaluation/bounded-operations/RESTORE.md#ms153) kiểm riêng chi phí. [MS154](evaluation/bounded-operations/RESTORE.md#ms154) kiểm lại cả quyền và chi phí sau mất điều phối trong lab. Phục hồi thật vẫn BLOCKED theo [R71-01](evaluation/bounded-operations/RESTORE.md#ms151). Xử lý khiếu nại, hỗ trợ sau bán và gia hạn phải tách khỏi quyết định liên hệ tiếp thị. |

### Hợp đồng giữa hai phòng

- **Nguồn chính thức.** Hồ sơ workspace, quyền, kế hoạch, tri thức và quyết định trong AMC dùng phiên bản nội bộ. Nhật ký campaign là nguồn của RFQ mô phỏng. Khi doanh nghiệp có CRM, kết nối đã được phê duyệt phải chỉ rõ bên sở hữu Contact, Account, Opportunity và từng trường. Mặc định đề xuất CRM làm chủ ba đối tượng này, ERP làm chủ tồn, hạn mức, đơn và thanh toán. Thiếu kết nối thì ghi chưa xác minh. Chưa có đồng bộ thật.
- **Từ điển dự kiến.** Lead là nhu cầu có nguồn. MQL cần tiêu chí Marketing được phê duyệt theo phân khúc. SQL cần Sales xác nhận phù hợp theo tiêu chí đã định. Opportunity cần mã cơ hội, người phụ trách và bước tiếp theo. Trạng thái qualified của RFQ chỉ kiểm đủ dữ liệu theo hợp đồng. Một lần accept chỉ xác nhận nhận việc. Không tự chuyển thành SQL, cơ hội hay đơn.
- **Bàn giao.** Ghép tenant, client, brand, campaign, plan, entity và mã RFQ. Truy lần cập nhật, request_id, thời điểm, vai trò, assignee, mục đích liên hệ, trường thiếu, giới hạn và phản hồi. Gửi lại cùng lệnh trả biên nhận cũ. Khi lệch phiên bản phải đọc lại. Đổi người xử lý buộc kiểm lại grant. Phân biệt yêu cầu đủ điều kiện đang chờ phân công với yêu cầu đã giao đang chờ nhận. Khi có cả accept lẫn reject, trạng thái cuối quyết định hàng chờ. Lý do cũ chỉ là lịch sử.
- **Đầu nối dự kiến.** Map theo tổ chức, hệ nguồn, loại đối tượng, ID ngoài, phiên bản và ID sự kiện. Xác thực ở adapter, tối thiểu quyền, từ chối sai phạm vi, cách ly sai mapping. Hạn thời gian và số lần thử theo nhà cung cấp. Khi mất phản hồi ghi, đối soát trước thử lại. Không ghi khi chưa có quyền. Không hợp nhất theo tên, tài khoản thử hoặc phiên truy cập. Không coi một ghi chú là sự đồng ý liên hệ.
- **Năng lực AI cần thử.** Trợ lý Sales dự kiến chỉ đọc dữ liệu được cấp, soạn câu hỏi bổ sung và chỉ ra nguồn. Cấm tự xác nhận giá, tồn, chiết khấu hoặc thực hiện giao dịch. So với danh sách tất định các trường thiếu trên cùng bộ ca, kiểm bịa đặt, mất quyền, tỷ lệ phải sửa, thời gian và chi phí. Khi không có căn cứ, trả việc cho nhân viên. Chưa đăng ký vai trò chạy mới. MS146 chỉ cần đọc trạng thái đã ghi, không cần suy luận.

### Công việc của phòng kinh doanh theo §8 V2.0

Mỗi dòng là đề xuất mở rộng có điều kiện kiểm tra. Người phụ trách nhận một đầu ra để quyết định bước tiếp. Cần kiểm chứng với người sử dụng trước khi chuẩn hóa cho từng doanh nghiệp.

| Phạm vi | Người nhận và đầu ra | Nguồn dùng lại, tình huống phải thử và cách đo |
|---|---|---|
| 8.1 · Kế hoạch | Giám đốc Sales duyệt chỉ tiêu theo kỳ, địa bàn, đội và năng lực phục vụ | Dùng ICP, mục tiêu chiến dịch và dữ liệu đối soát. Chuyển vùng giữa kỳ giữ lịch sử phân bổ. So tổng theo nhân viên với tổng theo đội và ghi khoản chưa phân bổ. |
| 8.2 · Tìm kiếm | Nhân viên phụ trách tài khoản nhận danh sách doanh nghiệp có nguồn và câu hỏi cần xác minh | Dùng market_observations và icp_profile. Ghi cơ sở sử dụng, ngày kiểm, vai trò ra quyết định nếu có chứng cứ. Rút quyền một nguồn thì không dùng lại nhận định phụ thuộc nó. |
| 8.3 · CRM | Điều phối nhận hàng chờ có chủ sở hữu, việc tiếp theo, hạn và lý do trễ | Ghép bằng định danh đã xác minh. Phân biệt hai người cùng máy và một người gửi hai RFQ. Lưu đề xuất ghép, người xác nhận và đường tách lại. Đo thời gian từ lần giao hợp lệ đến phản hồi đầu tiên và đếm riêng hồ sơ chưa trả lời. |
| 8.4 · Tiếp cận | Nhân viên nhận bản nháp trao đổi và lịch đề xuất | Dùng mẫu và contact_sequences. Kiểm mục đích, giới hạn tần suất, từ chối nhận tin và quyền tại thời điểm thao tác. Bản nháp hợp lệ hôm qua phải bị chặn khi hôm nay đã rút đồng ý. |
| 8.5 · Khai thác nhu cầu | Người tư vấn nhận phiếu câu hỏi còn thiếu | RFQ sản xuất cần quy cách, số lượng và hạn giao. Dịch vụ theo lịch cần thời điểm và khả năng tiếp nhận. Với B2B nhiều bên, chỉ ghi ngân sách và người phê duyệt khi được xác minh. Đo số câu hỏi lặp và số điều kiện bỏ sót. |
| 8.6 · Giải pháp | Chuyên gia sản phẩm nhận bảng lựa chọn và căn cứ theo phiên bản | Dùng tri thức thương hiệu và danh mục. Phương án thay thế phải giữ giới hạn kỹ thuật, xuất xứ, điều kiện dùng. Thiếu chứng nhận hoặc mất nguồn thì bỏ cam kết và yêu cầu kiểm tra. |
| 8.7 · Báo giá, cơ hội | Quản lý duyệt báo giá, ngoại lệ chiết khấu và bước đàm phán | Dùng lại cách quản lý phiên bản của quotes. Tách bên mua. Đối chiếu bảng giá, tồn, hạn mức, giao hàng và điều khoản từ nguồn được cấp. Bản hết hạn, đổi giá hoặc thiếu dữ kiện chỉ được nháp. Một mã cơ hội không sinh hai đơn khi thử lại. |
| 8.8 · Sau bán | CS nhận việc bàn giao, khiếu nại, mốc gia hạn và ý định mua lại | Dùng support_desk và trạng thái đơn. Hoàn một phần phải điều chỉnh giá trị khách. Xử lý hỗ trợ vẫn hoạt động khi khách đã từ chối tiếp thị. Không dùng thuê bao AMC để đo giữ chân khách của doanh nghiệp. |
| 8.9 · Hiệu quả | RevOps nhận đối soát nguồn, thắng thua, thời gian chốt và dự báo | Tỷ lệ thắng tính theo cơ hội đã đóng thắng trên tổng đã đóng thắng và thua trong kỳ, để trống khi mẫu số bằng 0. Đếm một cơ hội một lần. Theo dõi riêng cơ hội mở, hủy, hoàn, chi phí và phần thiếu nguồn. So dự báo chốt tại đầu kỳ với số thực nhận cùng phạm vi và với phương án dùng kỳ trước. |

**Đối chiếu thiết kế ngày 27/12/2026.** Tách nhận việc khỏi giai đoạn khách hàng và việc tạo cơ hội. [HubSpot lifecycle](https://knowledge.hubspot.com/records/use-lifecycle-stages) · [Dynamics 365 qualification](https://learn.microsoft.com/en-us/dynamics365/sales/qualify-lead-convert-opportunity-sales). Dùng lại lý do từ chối của chính hồ sơ. Xem xét hàng chờ bước tiếp theo khi có quy tắc thời hạn. [Odoo 19 CRM](https://www.odoo.com/documentation/19.0/applications/sales/crm/pipeline/lost_opportunities.html) · [Dynamics 365 work list](https://learn.microsoft.com/en-us/dynamics365/sales/prioritize-sales-pipeline-through-work-list). Hai điều kiện thiết kế tiếp theo là hạn của báo giá và khả năng giải thích số dự báo theo người và kỳ. [Odoo 19 Sales](https://www.odoo.com/documentation/19.0/applications/sales/sales/sales_quotations/deadline.html) · [Dynamics 365 forecast](https://learn.microsoft.com/en-us/dynamics365/sales/view-forecasts). Đây là suy luận thiết kế cho AMC. Không nhập mã, mua dịch vụ hay xác nhận hiệu quả kinh doanh từ tài liệu của hãng.

### Đối chiếu trang trước khi chuyển thông tin sản phẩm · MS158 · 28/12/2026

Marketing dùng [WF-11](WF-11.md) để kiểm URL của biến thể và đề xuất sửa dữ liệu có cấu trúc. Người duyệt khác kiểm lại trang và danh mục. Kết quả dừng ở biên nhận nội bộ. Để nối sang RFQ cần chứng minh cùng bản trang và nguồn giá được phép. Sales vẫn phải kiểm điều kiện giao dịch tại thời điểm báo giá.

### Điều kiện bàn giao nội dung theo kênh · MS150 · 27/12/2026

WF-07 nối khâu sửa mô tả tìm kiếm với chữ ký độc lập và bản khách nhận. Kiểm cả yêu cầu báo giá theo hộp và đặt lịch theo máy. Điều kiện mô tả được duyệt phải đi cùng tuyên bố để tránh cho Sales và khách hàng hai cách hiểu. Kiểm tra trường riêng giúp phát hiện trường hợp thông tin trên trang đúng nhưng mô tả thiếu điều kiện. Chưa xác nhận nội dung hiển thị trên kết quả tìm kiếm, lịch đăng thật hoặc ảnh hưởng chuyển đổi. Lấy ưu tiên từ [sổ điều hành](AMC-AUTO-DEV-LEDGER.md).

### Hàng chờ giao nhận P06 · MS149 · 27/12/2026

Trong WF-20, Marketing cần nhận ra phiếu có thể bị bỏ sót khi người được giao mất quyền. Sales cần biết phần việc chuyển đến mình. Lấy trạng thái mới nhất có quyền xem, dùng mốc giao nghiệp vụ và kiểm quyền lại khi đọc. Kiểm thu hồi, đổi người, giữ nháp, đọc lại và tiếp nhận trong lab. Chưa đo tỷ lệ bỏ sót ngoài thực tế.

Quyết định còn mở cho RevOps là mốc từ lúc đủ điều kiện, từ lần giao đầu hay từ lần giao hiện tại. Theo dõi riêng để đổi người không che thời gian khách thực sự chờ. Chỉ gắn hạn khi có lịch, múi giờ, ngày nghỉ, quy tắc tạm dừng và người duyệt. Đánh giá tải theo số người nhận khác nhau trước khi đề xuất thay truy vấn quyền. Ưu tiên hiện tại theo [sổ điều hành](AMC-AUTO-DEV-LEDGER.md).

### Điều chỉnh P05–P06 sau rà soát nguồn · MS148 · 27/12/2026

- **Marketing và Sales** đọc trên inbox có phân quyền. Khi yêu cầu đã hủy hoặc bị từ chối thì hiện đã đóng. Khi thiếu mục đích thì báo chưa có quyền phản hồi. Ngay cả khi có quyền báo giá vẫn thiếu định danh. Hai RFQ được giữ riêng, không phát sinh cơ hội, đơn hoặc doanh thu do suy đoán.
- **RevOps** giữ giao dịch nguồn riêng với thẻ người liên hệ. Danh sách gợi ý kiểm lại liên hệ của từng phiếu. Việc rút một mục chỉ tác động lên đúng phiếu, kể cả sau chuyển. Bàn lead vẫn dùng quy tắc liên hệ cũ cho biểu mẫu nhân viên nhập. Dữ liệu đó không phải chứng cứ nhận dạng người gửi RFQ. Phân biệt gợi ý, lựa chọn của nhân viên và nguồn đã xác minh. Tham khảo [quy trình xem và tách lead trùng của Dynamics 365](https://learn.microsoft.com/en-us/dynamics365/sales/manage-duplicate-leads).
- **Tiếp theo** đo thời gian chờ từ lần giao hiện hành và thử đổi người, từ chối, giao lại, mất quyền và thời gian thiếu. Không đặt hạn giả. Song song thiết kế bằng chứng định danh độc lập có bên cấp, phạm vi, phiên bản, thời hạn và cơ chế rút. Chỉ khi có nguồn được phép mới đánh giá hai RFQ cùng người và thử tách lại. Đo ghép sai, bỏ sót và thời gian nhân viên xử lý, đối chiếu trên dữ liệu tổng hợp trước pilot.

### Đường đi và điều kiện tiếp tục

| Pha cũ | Thứ tự và bằng chứng cần thêm |
|---|---|
| P00 → P01 | Đối chiếu nhánh, bundle, bản thử và trùng lặp. Định nghĩa hợp đồng cho nhiệm vụ Sales theo quyền và người nhận. Chỉ đánh dấu AI chạy khi có invocation. |
| P02 → P03 → P04 | Chặn mất điều kiện giá, mất quyền ảnh và lẫn sản phẩm. Kiểm đầu ra SEO theo URL, đối chiếu dữ kiện với phiên bản người nhận. |
| P05 → P06 | Quyết định nguồn chuẩn và mục đích trước khi nối lead. Đi trọn thu nhận → tư vấn → giao → nhận hoặc từ chối → Marketing xem lý do → đối soát. MS149 đã kiểm đổi người trên hàng chờ. Cần quyết định cách đo và lịch trước khi đặt hạn. |
| P07 → P08 | Pilot adapter đọc một chiều trong sandbox khi được phép. Kiểm nhận lặp, mất kết nối, thu hồi và đồng bộ lại trước lịch nhắc. Không thêm lịch tự động trong lượt này. |
| P09 → P10 | Thử B2B sản xuất, dịch vụ theo lịch và thuê bao. So chất lượng, thời gian, chi phí trên cùng loại việc. Kiểm ba sổ riêng. |
| P11 → P12 | Xác nhận phục hồi quyền và dữ liệu, CI, giấy phép, hỗ trợ và chi phí. Pilot với người có thẩm quyền đo số việc được nhận, thời gian, số lần làm lại, từ chối có lý do và chi phí. Giữ production và thương mại ở NO-GO. |

**MS147.** Đã cập nhật quy chế trong repo theo yêu cầu chủ dự án. Đọc [quyền và khóa](AMC-AUTO-DEV-INSTRUCTIONS.md) trước khi giao việc. Chưa suy ra quyền remote, quyền chạy CI, ngân sách hoặc lịch từ việc chuyển quy chế.

## MS161 · Quyền phản hồi theo từng phiếu

[V2-W02](V2-W02.md) thử hai phiếu từ cùng khách truy cập giả lập, đổi người phụ trách, đặt hạn, từ chối và nhận lại biên nhận. Việc rút đồng ý báo giá có hiệu lực cho phiếu tương ứng, kể cả sau chuyển hồ sơ. V2-W03 cần kiểm nhu cầu còn thiếu, căn cứ tư vấn và xử lý khi nguồn mất hiệu lực. Lịch SLA, xác minh danh tính thật và tích hợp CRM vẫn mở.

## MS162 · Tư vấn có điều kiện

[V2-W03](V2-W03.md) trả câu hỏi theo phiếu, giữ nháp khi kiểm lại và chặn báo giá, lên đơn khi nguồn hết hiệu lực. Bước [V2-W04](COMPANY-V2.md) cần tách cơ hội khỏi báo giá có phiên bản, kiểm giá và tồn, duyệt lại khi điều kiện đổi, ghi lý do thắng thua và thử gửi lại không tạo đơn trùng.

## MS163 · Từ cơ hội đến đơn nội bộ

[V2-W04](V2-W04.md) giữ lịch sử giá, yêu cầu người khác duyệt bản hiện hành, ghi lý do thắng thua và ngăn nhân đơn khi gửi lại. Tiếp theo là V2-W05, dùng sự kiện đóng cơ hội để trả lại Marketing hoặc chuyển yêu cầu gắn đơn cho bộ phận chăm sóc. Kiểm quyền tiếp thị riêng với quyền hỗ trợ.

## MS164 · Sau bán và phản hồi

[V2-W05](V2-W05.md) tách quyền theo biểu mẫu, liên kết phiếu hỗ trợ với đơn đã xác nhận và cập nhật giá trị ròng sau hoàn. Mức kiểm chứng trong lab.

## MS165 · Đối soát và phản hồi

[V2-W06](V2-W06.md) đếm lần đóng đầu tiên và đối soát doanh thu từng tháng trong lab. Còn dự báo đã phê duyệt, chi phí phục vụ và quyết định đổi kế hoạch có người duyệt.

## MS166 · Phân bổ chỉ tiêu doanh thu

[V2-W01](V2-W01.md) dùng chiến lược quý và hồ sơ khách hàng đã duyệt. Trưởng Sales giao theo tài khoản, người khác kiểm phần chưa giao và thay đổi địa bàn. Còn năng lực đội. Quyền lập kế hoạch được bổ sung ở MS167.

## MS167 · Quyền lập kế hoạch Sales

[V2-R01](V2-R01.md) cho phép chỉ định người lập theo thương hiệu. Khi đổi người, đề xuất cũ dừng chờ duyệt. Bản đã duyệt vẫn cần nguồn hợp lệ. Còn điều phối bàn giao giữa hai phòng và đánh giá năng lực đội.

## MS168 · Điều phối cơ hội

[V2-R02](V2-R02.md) giúp Marketing tìm yêu cầu cần phân công và Sales thấy dữ liệu thiếu, hạn phản hồi cùng bước xử lý. Người tư vấn không tự nhận việc bán. Còn lịch theo ngày làm việc và đồng bộ CRM ngoài.

## MS169 · Tư vấn bán hàng có nguồn

[V2-R03](V2-R03.md) tách thông tin còn thiếu khỏi câu hỏi tùy chọn. Mô tả đi cùng điều kiện sử dụng. Số tham khảo chỉ có trước khi lập báo giá và phải kiểm lại căn cứ. Còn xác minh ERP, sản phẩm thay thế và nghiệm thu thực tế.

## MS170 · Theo dõi sau bán

[V2-R04](V2-R04.md) ưu tiên phiếu cần giao lại, giữ mốc mở và tách việc theo từng đơn. Mức kiểm chứng trong lab. Còn chính sách thời hạn, khiếu nại và nghiệm thu thực tế.

## MS171 · Phân tích RevOps

[V2-R05](V2-R05.md) tổng hợp lý do theo lần đóng đầu tiên và đối chiếu các khoản có hoặc thiếu nguồn với sổ tháng. Còn chi phí phục vụ, đối soát thực và kiểm chứng bằng dữ liệu được cấp quyền.

## MS172 · Năng lực quý của đội Sales

[V2-M01](V2-M01.md) kiểm tra năng lực từng đội và vùng bằng giả định gắn với bản phân bổ. Còn kế hoạch nhân sự theo thời gian và xác minh pháp nhân.

## MS173 · Bàn giao Lead, MQL và SQL

[V2-M02](V2-M02.md) phân loại theo điều kiện báo giá và xác nhận có căn cứ của người nhận. Phạm vi là từng RFQ đang mở trong lab. Còn chủ dữ liệu CRM, lịch làm việc theo đội và kiểm chứng tiêu chí với người vận hành.

## MS174 · Tư vấn biến thể theo số lượng

[V2-M03](V2-M03.md) đối chiếu mô tả và điều kiện bán tại số lượng khách yêu cầu. Còn quan hệ thay thế giữa sản phẩm khác nhau, kiểm định kỹ thuật và kiểm soát tần suất đa kênh.

## MS175 · Kiểm tra báo giá và điều kiện thanh toán

[V2-M04](V2-M04.md) ghim chính sách theo giá và lần cấp quyền của Sales. Còn hạn mức chiết khấu, công nợ, năng lực giao, quyền ký và nghiệm thu.

## MS176 · Khiếu nại theo đơn

[V2-M05](V2-M05.md) giữ nguyên phiếu khi giao lại và yêu cầu quản lý độc lập xét kết quả. Chưa mở lại, tích hợp đơn thực, tự hoàn tiền hoặc đo hài lòng.

## MS177 · Chi phí phục vụ theo đơn

[V2-M06](V2-M06.md) đối chiếu phiếu đã xử lý với chứng từ nội bộ được duyệt. Không suy ra lợi nhuận. Còn đối soát ngoài hệ thống và dự báo được duyệt.

## MS178 · Dự báo doanh thu đầu kỳ

[V2-M06](V2-M06-FORECAST.md) lưu số dự kiến do quản trị viên đề xuất và người khác có quyền tài chính duyệt trước đầu tháng. Đối chiếu với doanh thu ròng theo tháng phát sinh giao dịch. Còn xác minh căn cứ từ dữ liệu được cấp phép và đối soát giao dịch ngoài hệ thống.

## MS179 · Lịch sử dự báo

[V2-M06](V2-M06-FORECAST.md) đối chiếu bản cuối từng tháng với doanh thu ròng của đúng chiến dịch trong tối đa sáu tháng. Chênh lệch chỉ tính cho kỳ có giao dịch và dự báo đã duyệt. Còn xác minh căn cứ và đánh giá độ chính xác trên dữ liệu thực được cấp phép.

## MS180 · Sai lệch dự báo theo tháng

[RevOps](V2-M06-FORECAST.md) so các tháng đã kết thúc theo chiến dịch. Trên cùng bảng, quản lý thấy số tháng đủ dữ liệu, chênh lệch ròng, tổng sai lệch tuyệt đối và tháng lệch nhất. Mở kiểm tra lý do theo chứng từ là phần việc tiếp theo. Không suy diễn tác động của Marketing từ chênh lệch doanh thu.

## MS181 · Từ tháng đến chứng từ

Chủ workspace và quản trị viên mở từng chênh lệch để xem [các khoản có dấu](V2-M06-FORECAST.md). Mỗi khoản có mã đơn và chứng từ, mỗi trang cùng phiên bản sổ. Bước kế tiếp là xem diễn biến một đơn qua nhiều tháng. Chưa có bằng chứng về giao dịch ngoài hệ thống.

## MS182 · Một đơn qua nhiều kỳ

RevOps kiểm [đơn hàng](V2-M06-FORECAST.md) từ tháng bán đến biến động mới nhất. Còn cần giúp quản lý tìm đơn có tác động lớn nhất đến các khoản giảm doanh thu trong tháng mà không mở từng chứng từ.

## MS183 · Tìm khoản giảm lớn

Từ chênh lệch của kỳ có dự báo đã duyệt, quản lý xem được [ba đơn giảm ròng nhiều nhất](V2-M06-FORECAST.md). Còn cần phân biệt phần giảm do hoàn, hủy và sửa giá ở cấp toàn tháng, kể cả khi khoản bán trong kỳ bù được phần giảm.

## MS184 · Tách khoản điều chỉnh

[Điều chỉnh ròng](V2-M06-FORECAST.md) theo tháng đã chốt trong lab. Tách sửa giá hai chiều, giữ số lần và số tiền theo loại. Chưa đối soát ERP hay dòng tiền thực.

## MS185 · So sánh hai tháng

[Điều chỉnh theo tháng](V2-M06-FORECAST.md) cho thấy khoản nào thay đổi mạnh nhất và tác động có dấu lên doanh thu. Chưa đối soát ERP hay dòng tiền thực.
