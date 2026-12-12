# AMC · Lộ trình phát triển và điểm tiếp quản

Cập nhật ngày 10/12/2026 theo giờ Việt Nam. Chủ sản phẩm giữ quyền quyết định phạm vi, dữ liệu, ngân sách và phát hành. Mục tiêu là giảm phần việc Marketing và Sales mà cá nhân, đội in-house và agency phải làm lại. Đơn vị giá trị cuối cùng là **một đầu ra đúng revision mà doanh nghiệp thực sự sử dụng và người có thẩm quyền tiếp nhận**. Số đã xác minh hiện tại **0**.

## Nhánh làm việc và các mốc đã gộp

Từ 10/12/2026, PO chọn `main` cho phát triển và bàn giao giữa các máy. Mã giao diện, Landing Mộc, Sales Advice và hàng đợi Catalog cùng có mặt trong checkout. Mỗi mốc nghiên cứu vẫn giữ commit và bằng chứng riêng. Bước kế tiếp là kiểm nguồn gốc bản bàn giao Strategy Hà Nội.

| Phần | Bằng chứng lịch sử |
|---|---|
| Sales Advice, các ca DEV và phương pháp kiểm sản phẩm mới | [Lộ trình tại 8542ca20](https://github.com/datnv41001/ac/blob/8542ca2078707df5372f236b6ed7365d728ef5e5/docs/AMC-ROADMAP.md) |
| Hàng đợi Catalog và quyền QA ở từng điểm tiếp xúc | [Lộ trình tại fb36a00c](https://github.com/datnv41001/ac/blob/fb36a00c8daa1826de92660571d2b6ac1d6f7ede/docs/AMC-ROADMAP.md) |
| CTA đối chiếu SKU/lô và phiếu Catalog | [Lộ trình tại 214a180f](https://github.com/datnv41001/ac/blob/214a180ff1b57b62bc0b2e531adc5c967617f2e3/docs/AMC-ROADMAP.md) |

## Khi chủ sản phẩm nói “tiếp tục”

**10/12/2026 · 9 màn nội bộ đã chốt PASS_DEV tại `3be111b3` trên nhánh `research/amc-workspace-focus`.** Reviewer đóng 3/3 điểm: mở thẳng phần Kế hoạch của đúng chiến dịch cả sau đăng nhập lại, đọc rõ nhãn và số đếm Thương hiệu sau khi chạm, mở đúng ID brief khi trùng tên. Hà Nội đã bàn giao đúng tài liệu, Đà Nẵng vẫn chờ QA trên cả desktop 1440 px và Chromium cảm ứng mô phỏng 390 px. [Kết luận reviewer](codex://threads/01a23969-5608-7be2-bfc9-5a76a42c1869).

**10/12/2026 · PASS_DEV tại `82904378`.** Reviewer chạy đạt 2/2 trên desktop và cảm ứng mô phỏng. Cả bốn lần đọc, gồm sau tải lại, đều trỏ về đúng kế hoạch v1 của Hà Nội, mục tiêu tăng yêu cầu báo giá gỗ tiêu âm cho phòng thu và thời hạn 14 ngày. V2 thời hạn 21 ngày vẫn chờ duyệt. Tài liệu Hà Nội đã bàn giao đúng ID; Đà Nẵng vẫn chờ QA. Tài liệu Hà Nội trong lượt này được tạo sẵn cho chiến dịch. [Biên nhận và kết luận reviewer](codex://threads/01a23969-5608-7be2-bfc9-5a76a42c1869).

**13/12/2026 · Milestone M3 chốt ở L3 trong lab, chưa PASS_DEV.** Hai hạng mục AD-04, AD-05 đạt tín hiệu: tám dạng tấn công hoặc sự cố bắt buộc có bộ phép thử âm trên mã hiện có, trừ phần còn thiếu của hai dòng đã có hạng mục (webhook: AD-56; tenant tạm ngưng: AD-52); tiêu chí (5) đạt kèm một ngoại lệ đã ghi (AD-53); báo cáo tám câu ở [lưu trữ phần A](AMC-AUTO-DEV-ARCHIVE.md). Việc còn lại: chạy lại bộ PostgreSQL đầy đủ (AD-55), AD-14 đến AD-19; bốn module trong sandbox (AD-06 đến AD-09) là giai đoạn kế tiếp.

**11/12/2026 · Milestone M1 chốt ở L3 trong lab, chưa PASS_DEV.** Ba hạng mục AD-01, AD-02, AD-03 đạt tín hiệu; báo cáo tám câu ở [lưu trữ phần A](AMC-AUTO-DEV-ARCHIVE.md). Trong lúc chốt đã lộ và sửa một hồi quy chia sẻ trên PostgreSQL (AD-43). Việc còn lại: AD-39, AD-40, AD-42, AD-44, AD-45; năng lực AI chưa chứng minh; Business-accepted Marketing Work Units = 0.

**11/12/2026 · Đã chạy trong lab tới L3, chưa PASS_DEV.** Tài liệu Strategy do kế hoạch Hà Nội v1 giao tạo đã đi qua ký độc lập, duyệt QA, chia sẻ tới người nhận thử nghiệm; trang nhận có khối kế hoạch v1 với thời hạn 14 ngày. Chuỗi truy nguồn từ bản người nhận về kế hoạch được kiểm bằng `scripts/provenance_chain.py`: 13 mắt xích khớp, 3 mắt xích thiếu, 0 lệch. Chi tiết, giới hạn và thách thức phản biện ở [bằng chứng truy nguồn](docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md). Toàn bộ do một phiên tự tạo và tự kiểm; chưa có reviewer độc lập, chưa có người dùng thật. Business-accepted Marketing Work Units = 0.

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
| Business Validation | Kit 00–06, rubric 10 mục và workbook chi phí đã có. H801 chỉ là development case. Attempt thử Guide dừng trước render. Component-02 import xong, admission từ chối, compose/preview đều 0. | WORK_ORDER_PENDING. Mở lại H801 chỉ theo đúng điều kiện PO. Tách bằng chứng viết tay, DEV và việc người thật đã nhận. [Nhiệm vụ sản phẩm](PRODUCT_MISSION.md) |
| Sales Advice và thùng hỗn hợp | Nghiên cứu local đã kiểm các đại lượng, vật được đo, SKU và phạm vi. Mốc `1a03e2e8` có 27 ca DEV và 10 đối chứng âm cho bàn giao. Mốc `ef7932bf` kiểm 54 ca DEV giữ decision/claim, 24 lời đáp đổi cách nói, 10/10 test tập trung. Chưa mở 12 ca kín. | Catalog là fixture. Content và Landing dùng hàm thật trên fixture. QA DEV phát hiện câu thêm sai, Sales đọc nguồn hiện hành. API Catalog, Studio, ACL PostgreSQL, CRM thật và thời gian nhân viên chưa được xác minh trong lượt Sales. [Ca và giới hạn](../research/sales_advice/MIXED-CARTON.md) · [Mã kiểm bàn giao](../research/sales_advice/test_mixed_handoff.py) |

**Các bộ đếm hiện tại** · AI-qualified static editorial 4 · AI-qualified runtime 0 · Business-accepted Marketing Work Units 0. Production và Commercial GA vẫn NO-GO. Technical Qualification cần kết quả từ mã tại SHA cụ thể. Marketing Professional Qualification cần rubric nghiệp vụ có revision. AI-qualified Work Unit cần reviewer AI khóa phiếu của chính đầu ra. Business acceptance còn cần bằng chứng sử dụng và người có thẩm quyền nhận. Các góc nhìn của cùng một AI được ghi dưới cùng một reviewer.

## Hàng việc ưu tiên theo giá trị và điều kiện vào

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
