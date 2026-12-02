# AMC · Danh mục công việc cho từng workflow, module và vai trò

Dùng bảng này sau khi chọn việc ở [điểm tiếp quản](AMC-ROADMAP.md). Tên và trình tự workflow lấy từ catalog trong checkout. Đầu ra và phép kiểm là **đề xuất nghiệm thu**. Bằng chứng đã có nằm tại [Implementation Status](IMPLEMENTATION_STATUS.md) và [sổ năng lực](evaluation/DEPARTMENT-CAPABILITY-REGISTER.md).

## 24 workflow từ trigger tới người nhận

Xem [ma trận phân công vai trò theo workflow](../research/sales_advice/WORKFLOWS.md) để giao việc cho đúng phòng. Mỗi lần chuyển tài sản phải mang theo tenant, client/brand, campaign, brief/manifest và revision thích hợp.

| Workflow | Điều kiện bắt đầu | Trình tự nghiệp vụ theo catalog | Đầu ra và phép kiểm kế tiếp |
|---|---|---|---|
| WF-01 Lead-to-Client | lead/form/API | qualify → discovery → proposal/SOW → commercial signoff → onboarding | SOW đúng client. Hai form cùng lead và sửa giá sau signoff. |
| WF-02 Brand Onboarding | khách đăng ký/khởi tạo brand | Brand questionnaire → collect files → extract → validate → version Brand Kit → approve | Brand Kit ghim P1. Thu hồi quyền một ảnh trong lúc editor mở nháp. |
| WF-03 Audit & Research | brief nghiên cứu | lấy nguồn → đo độ mới → đối chiếu → competitor/customer analysis → QA → report | Insight có nguồn cho ICP. Hai cách giải thích trái nhau được giữ rõ. |
| WF-04 Annual/Quarter Strategy | business objective | audit → research → positioning → channels → budget scenario → KPI → approval | Bản strategy quý có phương án thay thế. Thiếu primary KPI thì giữ chưa duyệt. |
| WF-05 Product Launch/GTM | launch brief | customer/problem → proposition → campaign → content → asset → tracking → review | Battlecard ra mắt. Đổi đơn vị báo giá đối thủ buộc chuẩn hóa lại. |
| WF-06 Campaign Factory | approved strategy | breakdown → tasks → content/creative/media → timeline → review → publish plan | Work order theo owner và hạn. Hai brief cùng tên khác run tách riêng. |
| WF-07 Content Calendar | content brief | pillar → content variants → per-channel edit → brand QA → preview → approve | Lịch và nháp theo kênh. Kiểm khi bản SEO mất qualifier. |
| WF-08 Creative & Video | approved creative brief | concept → generation/edit → copyright check → storyboard/video → approval | Storyboard, ảnh, video, VTT. Caption phải cùng SKU và quyền sử dụng. |
| WF-09 Social Publishing | approved assets + schedule | kiểm quyền channel → preview → publish → verify remote ID → archive receipt | Phiếu đăng bài. Hết grant lúc gửi vẫn ghi chưa đăng. |
| WF-10 Community & Reputation | inbound authorized comments | classify → draft reply → sensitivity check → human approve/high-confidence policy → send | Bản nháp xử lý phản đối. Khiếu nại chuyển người có trách nhiệm. |
| WF-11 SEO/GEO | website access | crawl authorized → technical/content audit → recommendations → change proposal → approved commit/CMS update | Đề xuất SEO/GEO gắn URL. Variant phải khớp thứ khách nhìn thấy. |
| WF-12 Ads Planning/Execution | campaign approval | media plan → campaign draft → spend ceiling → explicit approval → API action → verify → monitor | Media plan có cap và preview. Sai ad account dừng trước thao tác ghi. |
| WF-13 Landing/CRO | conversion objective | landing spec → layout/copy → form → tracking → A/B test → analyze → optimize | Landing và CTA. Gửi form hai lần vẫn đối soát số submission đúng. |
| WF-14 Lifecycle/CRM | consented segment/event | segment → journey → content → legal consent → send → deliverability/opt-out → report | Chuỗi liên hệ có consent. Người opt-out giữa chừng được loại đúng. |
| WF-15 PR/Influencer/Events | communications brief | research → shortlist → outreach draft → brief/contract checklist → logistics → measurement | Brief sự kiện/KOL. Phát ngôn từ một mẫu giữ đúng phạm vi. |
| WF-16 Ecommerce/Trade | catalog update/promo | product truth → channel content → promotion plan → availability/price check → approved publish | Listing có tổng và số lượng theo mã. Tổng chưa đủ để chia đều. |
| WF-17 Analytics Ingestion | schedule/API sync/CSV | fetch → validation → raw snapshot → normalize → reconciliation → store | Snapshot có timestamp/source. Event trùng không ghi nhận hai lần. |
| WF-18 Marketing Reporting | period close | compute KPI deterministic → narrative evidence → exceptions → review → PDF/HTML/export → client portal | Báo cáo tuần có cohort, đơn hoàn, phần chưa đo và việc kế. |
| WF-19 Optimization Loop | performance anomaly | threshold → root cause hypotheses → recommendation → simulation → approval → action → measurement | Khuyến nghị có kiểm nhiễu. Giảm HOLD bằng cách bỏ qualifier phải trượt. |
| WF-20 Lead-to-Sales | qualified opt-in lead | score → dedup → route CRM → activity → status feedback → attribution | Phiếu giao Sales có consent. Rút RFQ trước bàn giao phải dừng. |
| WF-21 Client Feedback & Change | edit request | record → SOW/scope check → impact and price/time → change approval → tasks → deliver | Phiếu sửa theo revision. Feedback khách A không đổi bản khách B. |
| WF-22 Incident & Recovery | error/provider outage/security | detect → block dangerous action → alert → retry/rollback → audit → postmortem | Incident có owner. Thiếu journal đủ scope sau recovery point thì BLOCKED. |
| WF-23 Weekly/Monthly Operations | schedule | client update → deadlines → spent vs plan → QA failures → billing status → exec report | Bàn giao tuần. Ghi việc trễ, rework, ai nhận và hạn mới. |
| WF-24 Subscription Lifecycle | billing event | subscription → entitlement → proration → invoice/refund → renewal/dunning → graceful limit | Hồ sơ gói, thu/hoàn và đối soát. Replay callback không thu hai lần. |

## 49 module trong charter

Cột mốc ghi **kiểm kê lịch sử tại main #48**. “Thành phần” xác nhận một phần đã có mã. “Đặc tả” là giới hạn bằng chứng tại mốc đó. Các lần chạy và nghiệm thu sau #48 được ghi ở [tổng hợp theo revision](AMC-ROADMAP.md). Workflow trong bảng là điểm bắt đầu thử theo ma trận phân công, một module có thể phục vụ thêm luồng khác.

| ID | Module | Workflow tham chiếu | Mốc #48 | Việc nhỏ và tín hiệu nghiệm thu |
|---|---|---|---|---|
| SAA-01 | Website thương mại & đăng ký | WF-13 | Thành phần | Đăng ký → xác minh → vào đúng workspace. Thử đăng ký trùng. |
| SAA-02 | Identity/Access | WF-22 | Thành phần | Thu hồi phiên đang dùng. Lần truy cập sau phải bị chặn. |
| SAA-03 | Tenant Lifecycle | WF-02 | Thành phần | Chuyển workspace. Nguồn và brand phải đổi đúng chủ. |
| SAA-04 | Company Builder | WF-23 | Thành phần | Giao một mục tiêu cho đội có skill phù hợp. Thử vai trò thiếu grant. |
| SAA-05 | Subscription & Billing | WF-24 | Đặc tả | Đổi gói và hủy. Đối chiếu entitlement theo kỳ trước khi cấp việc. |
| SAA-06 | Usage & Cost | WF-24 | Thành phần | Giữ chỗ, settle usage đúng một lần. Timeout chưa kiểm chứng giữ hold. |
| SAA-07 | Marketplace nội bộ | WF-23 | Thành phần | Ghim skill, duyệt nâng revision, rollback và phát lại fixture cũ. |
| SAA-08 | Workspace / Team | WF-23 | Thành phần | Mời editor một brand. Thử mở bản nháp thuộc brand khác. |
| SAA-09 | Support/Admin | WF-10, WF-22 | Đặc tả | Báo sự cố → owner → SLA → xác nhận điều kiện khôi phục. |
| AGY-01 | Client CRM | WF-01, WF-14, WF-20 | Thành phần | Hai form gửi cùng lead. Đối soát consent và tránh tạo hai contact. |
| AGY-02 | Discovery & Brief | WF-01 | Thành phần | Xác nhận vấn đề, người dùng, hạn sử dụng. Trả brief thiếu P1. |
| AGY-03 | Commercial | WF-01 | Đặc tả | Thay đổi giá hoặc phạm vi SOW. Yêu cầu signoff đúng revision. |
| AGY-04 | Client Portal | WF-21 | Thành phần | Bàn giao snapshot đúng client. Thử mở lại sau thu hồi quyền. |
| AGY-05 | Project/PMO | WF-06 | Thành phần | Chia work order theo dependency. Một đầu vào trễ phải cập nhật việc phụ thuộc. |
| AGY-06 | Account Operations | WF-23 | Thành phần | Đổi account owner. Người mới truy được lần hẹn và việc còn mở. |
| AGY-07 | Service Finance | WF-23 | Thành phần | Đối soát phí dịch vụ, rework và khoản chưa đo theo khách. |
| AGY-08 | Feedback & Change | WF-21 | Thành phần | Sửa claim thương mại. Tạo revision và xin người có quyền duyệt lại. |
| MKT-01 | Market Intelligence | WF-03 | Thành phần | Gắn quan sát với trích đoạn/ngày. Kiểm kết luận khi rút nguồn. |
| MKT-02 | Audience & Customer Journey | WF-03 | Thành phần | Phân khúc theo tình huống mua. Ghi thiên lệch và câu hỏi phân biệt. |
| MKT-03 | Brand Management | WF-02, WF-15 | Thành phần | Duyệt claim theo brand/locale. Thử tái dùng claim của brand khác. |
| MKT-04 | Product Marketing & GTM | WF-05 | Thành phần | So hai định vị theo nhu cầu. Bàn giao Sales battlecard có qualifier. |
| MKT-05 | Marketing Strategy | WF-04 | Thành phần | Chọn một phương án với phản chứng và điều kiện đảo quyết định. |
| MKT-06 | Integrated Campaign | WF-05, WF-06 | Thành phần | Lập lịch ngược từ thời điểm dùng. Thiếu nguồn hoặc owner thì dừng. |
| MKT-07 | Content & Editorial | WF-07 | Thành phần | Editor sửa lời. QA và Sales lần được từng claim về revision. |
| MKT-08 | Creative Asset Studio | WF-08 | Thành phần | So brief, ảnh, lời thoại, phụ đề, license và kích thước hiển thị. |
| MKT-09 | Social & Community | WF-09, WF-10 | Thành phần | Phân loại bình luận được phép đọc. Khiếu nại có owner tiếp nhận. |
| MKT-10 | Paid Media / Ads | WF-12 | Thành phần | Khóa forecast, cap và owner trước mọi hành động có thể phát sinh chi. |
| MKT-11 | SEO/GEO | WF-11 | Thành phần | Đối chiếu trang với structured data theo SKU. Tách biến thể với thành phần. |
| MKT-12 | Website & CRO | WF-13 | Thành phần | Kiểm CTA trên mobile, lỗi form, consent và event sau submit. |
| MKT-13 | CRM & Lifecycle | WF-14, WF-20 | Thành phần | Chuyển RFQ đúng người. Loại người rút consent trước lần gửi tiếp. |
| MKT-14 | PR & Influence | WF-15 | Đặc tả | Duyệt quyền hình ảnh, claim và phát ngôn KOL trước khi bàn giao. |
| MKT-15 | Ecommerce/Trade | WF-16 | Thành phần | Tách tổng món/thùng và số từng SKU. Thiếu định lượng thì chuyển Catalog. |
| MKT-16 | Marketing Data Hub | WF-11, WF-16, WF-17 | Thành phần | Đối chiếu snapshot với event theo ID, timezone và revision. |
| MKT-17 | Analytics & Attribution | WF-18, WF-19 | Thành phần | Tính lại numerator/denominator và dedup trên đúng cohort. |
| MKT-18 | Reporting & Intelligence | WF-18 | Thành phần | Mỗi nhận định có số liệu và giới hạn. Hoàn tiền xuất hiện đúng kỳ. |
| MKT-19 | Budget & Optimization | WF-04, WF-12, WF-19 | Thành phần | Tính burn và phần chưa đo. Yêu cầu duyệt lại khi đổi cap. |
| MKT-20 | Localization & Regional | WF-07 | Thành phần | Đổi locale và đơn vị. Bản dịch giữ giá, đối tượng và qualifier. |
| AIO-01 | AI Director Command Center | WF-04 | Thành phần | Chia mục tiêu thành việc có owner, đầu vào, đầu ra và điều kiện dừng. |
| AIO-02 | Orchestration | WF-06 | Thành phần | Nhận lại công việc sau pause. Replay chỉ có một checkpoint. |
| AIO-03 | Agent Registry | WF-23 | Thành phần | Thử sai fingerprint hoặc skill bị rút. Ghi lý do từ chối. |
| AIO-04 | Model Gateway | WF-24 | Thành phần | Đối soát response không hoàn chỉnh. Chỉ settle khi xác minh được usage. |
| AIO-05 | Tools/Connectors Gateway | WF-09, WF-17 | Thành phần | Đổi đích hoặc thu hồi quyền sau preview. Dừng trước tác động ngoài. |
| AIO-06 | Knowledge & Memory | WF-02, WF-03 | Thành phần | Rút nguồn sau khi mint manifest. Kiểm lại quyền lúc giao kết quả. |
| AIO-07 | Human-in-the-loop | WF-12, WF-21 | Thành phần | Hiển thị diff cho đúng reviewer. Sửa điều khoản làm chữ duyệt cũ hết hiệu lực. |
| AIO-08 | Artifact/Version | WF-07, WF-08 | Thành phần | Truy revision và digest của các bản, từ nguồn đến export. |
| AIO-09 | Evals & QA | WF-19, WF-23 | Thành phần | Khóa rubric, giữ mẫu số, first return, ca đỏ và quyết định chấm. |
| AIO-10 | Security & Audit | WF-22 | Thành phần | Tách scope ở dữ liệu và audit. Nhật ký chỉ chứa thông tin được phép. |
| AIO-11 | Scheduling & Incident | WF-22 | Thành phần | Kiểm lease, deadline và phục hồi khi một việc tổng hợp dừng giữa chừng. |
| AIO-12 | Usage Economics | WF-24 | Thành phần | Đối soát reservation, hạn mức, settlement và khoản chưa đo. |

## 37 vai trò của phòng Marketing

Catalog khai báo 37 vai trò logic với trạng thái tổng thể `specification_only`. Các invocation như Director, Research, Strategy, Content, SEO và Storyboard được đánh giá theo adapter, phiên bản và workflow ở [sổ năng lực](evaluation/DEPARTMENT-CAPABILITY-REGISTER.md). Khi cùng một AI đánh giá dưới nhiều góc nhìn, ghi đúng danh tính reviewer. QA và người tiếp nhận cần độc lập theo protocol của từng work order.

| ID catalog | Phòng | Việc giao → người nhận và tiêu chí |
|---|---|---|
| ai-managing-director | Ban điều hành | Chọn ưu tiên và owner → PO nhận quyết định. |
| ai-marketing-operations-director | Ban điều hành | Cân lịch liên phòng → trưởng campaign nhận workback schedule. |
| ai-resource-project-manager | Ban điều hành | Phân bổ việc và dependency → editor biết đầu vào nào đang trễ. |
| ai-executive-assistant | Ban điều hành | Ghi quyết định và hạn → Director thấy việc chưa đóng. |
| ai-business-development | Khối khách hàng và kinh doanh | Xác minh nhu cầu → account nhận brief discovery. |
| ai-solutions-consultant | Khối khách hàng và kinh doanh | Trả lời phần có nguồn → Sales/Catalog biết phần cần xác minh. |
| ai-account-director | Khối khách hàng và kinh doanh | Chốt scope và người nhận → PM bàn giao đúng client. |
| ai-client-success | Khối khách hàng và kinh doanh | Theo dõi phản hồi sử dụng → account nhận yêu cầu sửa. |
| ai-commercial-proposal-specialist | Khối khách hàng và kinh doanh | Soạn SOW và điều kiện → người có thẩm quyền ký. |
| ai-market-researcher | Khối Insights, Strategy & Brand | Phân tích thị trường có nguồn → strategist nhận insight có giới hạn. |
| ai-consumer-insights-analyst | Khối Insights, Strategy & Brand | Đề xuất giả thuyết khách hàng → planner nhận câu hỏi phân biệt. |
| ai-competitor-intelligence | Khối Insights, Strategy & Brand | So đối thủ cùng quy cách → GTM nhận battlecard. |
| ai-marketing-strategist | Khối Insights, Strategy & Brand | Chọn hành động và điều kiện chuyển hướng → Director duyệt. |
| ai-brand-strategist | Khối Insights, Strategy & Brand | Đối chiếu lời hứa với brand kit → editor nhận claim được dùng. |
| ai-product-marketing-gtm | Khối Insights, Strategy & Brand | Chuyển dữ kiện thành định vị → Sales có hướng dẫn dùng đúng nguồn. |
| ai-customer-journey-planner | Khối Insights, Strategy & Brand | Gắn hành động vào giai đoạn mua → CRO nhận journey. |
| ai-creative-director | Khối Creative & Content | Duyệt concept theo brief → designer nhận yêu cầu và quyền tài sản. |
| ai-copywriter-content-strategist | Khối Creative & Content | Viết bản nháp có source map → editor nhận claim và qualifier. |
| ai-social-content-specialist | Khối Creative & Content | Soạn lịch và reply → chủ kênh duyệt đúng bối cảnh. |
| ai-visual-design | Khối Creative & Content | Thiết kế layout → Creative QA nhận file sửa được. |
| ai-video-storyboard | Khối Creative & Content | Tách scene, lời thoại, phụ đề → editor nhận storyboard. |
| ai-editorial-localization | Khối Creative & Content | Kiểm ngôn ngữ/đơn vị → reviewer nhận diff bản địa hóa. |
| ai-digital-asset-librarian | Khối Creative & Content | Quản lý revision và quyền tài sản → Catalog/Studio chọn đúng bản. |
| ai-performance-media-planner | Khối Activation & Growth | So kịch bản media → chủ ngân sách quyết cap. |
| ai-google-ads-specialist | Khối Activation & Growth | Soạn chiến dịch Google → media planner nhận bản nháp kiểm đích. |
| ai-meta-ads-specialist | Khối Activation & Growth | Kiểm placement và creative Meta → chủ tài khoản duyệt. |
| ai-tiktok-linkedin-channel-specialist | Khối Activation & Growth | Kiểm thông số TikTok/LinkedIn → editor nhận phiên bản theo kênh. |
| ai-seo-geo-specialist | Khối Activation & Growth | Kiểm intent, canonical, structured data → chủ site nhận đề xuất. |
| ai-website-cro-specialist | Khối Activation & Growth | Tối ưu CTA/form → QA kiểm trang, mobile và consent. |
| ai-crm-lifecycle-specialist | Khối Activation & Growth | Phân khúc có consent và định tuyến → Sales nhận RFQ. |
| ai-pr-influencer-event-coordinator | Khối Activation & Growth | Chốt quyền hình ảnh và phát ngôn → brand duyệt brief KOL/sự kiện. |
| ai-marketing-data-analyst | Khối Data, Governance & Quality | Đối soát nguồn và số thiếu → account nhận báo cáo kiểm được. |
| ai-attribution-experiment-analyst | Khối Data, Governance & Quality | Đánh giá attribution/nhiễu → strategist nhận quyết định có điều kiện. |
| ai-martech-tracking-specialist | Khối Data, Governance & Quality | Lập event, identity và dedup → analyst tái tính được KPI. |
| ai-content-qa | Khối Data, Governance & Quality | Kiểm claim, revision, CTA → Sales nhận bản QA xác nhận. |
| ai-policy-brand-compliance | Khối Data, Governance & Quality | Kiểm policy, scope và brand → chủ kênh nhận trạng thái cho phép/dừng. |
| ai-cost-capacity-analyst | Khối Data, Governance & Quality | Đối soát phí và công → finance nhận giá thành và phần chưa đo. |

Nguồn đối chiếu trong Git · [Product Spec](PRODUCT_SPEC_V1.md) · [Workflow catalog](../catalog/workflows.json) · [Role catalog](../catalog/agent_roles.json).
