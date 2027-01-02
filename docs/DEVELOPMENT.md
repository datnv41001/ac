# Phát triển và kiểm thử AMC

[Khởi tạo qua Docker và PostgreSQL](SERVER.md) · [Onboarding](PR15-IDENTITY.md) · [Bản đồ nghiệp vụ](COMPANY-V2.md) · [Trạng thái triển khai](IMPLEMENTATION_STATUS.md)

## Thử nhanh trên SQLite

Cần Git, Python 3.12 và checkout riêng. Để đối chiếu runtime với CI, dùng CPython 3.12.16. Hướng dẫn này dành cho người vận hành được phép. Với vòng phát triển tự động, chỉ dùng lab đã xác minh theo [sổ](AMC-AUTO-DEV-LEDGER.md).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/init_env.py
python -m uvicorn app.main:app --no-proxy-headers --host 127.0.0.1 --port 8000
```

Windows PowerShell dùng `py -3.12 -m venv .venv` và `.\.venv\Scripts\Activate.ps1` cho hai dòng đầu. Chỉ dùng cấu hình phát triển trên máy riêng. Không thay khóa cũ. SQLite không kiểm được các chính sách theo hàng và hàng đợi PostgreSQL. Có thể dùng PostgreSQL cục bộ trên Windows khi đã cài công cụ PostgreSQL và chuẩn bị môi trường riêng.

```powershell
.\.venv\Scripts\python.exe scripts/start_local.py --pg-bin "C:\Program Files\PostgreSQL\16\bin"
```

## Thử một chiến dịch

1. Tạo tài khoản và xác minh qua hộp thư phát triển. Với agency, thêm khách hàng. Với đội nội bộ, chọn khách hàng có sẵn. Thêm thương hiệu và nguồn thông tin đã kiểm chứng.
2. Tạo chiến dịch có mục tiêu và brief. Chọn **Phân rã việc** để lập bảy tác vụ theo quy tắc. Xem lại biên nhận khi thử lại.
3. Với worker đã được cấp quyền riêng, đối chiếu mã brief và lượt chạy trước khi xếp việc. QA kiểm đúng phiên bản. Bản sửa cần duyệt lại, người tạo không tự duyệt.
4. Xem [V2-W02](V2-W02.md) và kiểm bản hàm PostgreSQL trước khi mở hộp thư. Với RFQ tổng hợp, kiểm quyền và người nhận qua [ca kiểm thử Sales](../tests/test_rfq_desk_authority.py). Lần đọc lại phải giữ đúng phiên bản, quyết định về định danh và không sinh lệnh mới. Trạng thái nhận việc chưa xác nhận đơn hàng.
5. Đăng nhập bằng Sales phụ trách, mở **Gợi ý tư vấn** trên phiếu trang đích và làm theo [V2-W03](V2-W03.md). Từ MS163, kiểm tra hàm `campaign-role-desk/5` sau khi chạy migration trong lab. Thử rút nguồn khi phiếu đang mở, kiểm tra lại trước khi ghi.

6. Thử [V2-W04](V2-W04.md) bằng hai tài khoản. Sửa giá đã duyệt, xác nhận cần duyệt lại rồi kiểm tra đơn và lý do trên phiếu sau khi tải lại. Trong lab, dùng `tests/test_rfq_quotes.py` và `tests/browser_rfq_quotes.py`.

7. Thử [V2-W05](V2-W05.md) trên hai biểu mẫu. Rút quyền ưu đãi, giữ hỗ trợ và giao lại phiếu sau khi đổi quyền nhân viên.
8. Mở [V2-W06](V2-W06.md) với quyền quản trị và vai trò được giao. Kiểm tra tháng trống, một khoản hoàn khác kỳ và bút toán ghi muộn.
9. Mở [V2-W01](V2-W01.md), duyệt phân bổ bằng tài khoản thứ hai. Đổi vùng, thử duyệt sai phiên bản và rút nguồn khi đang mở biểu mẫu.
10. Mở [V2-R01](V2-R01.md). Giao quyền cho người xem nội bộ, thử lập chỉ tiêu và chuyển quyền trước khi duyệt. Đọc lại ở cả hai phiên.
11. Thử [V2-R02](V2-R02.md) trong hộp thư. Kiểm mốc đúng hạn, lọc khi đang nhập, chuyển người, từ chối và rút đồng ý.
12. Thử [V2-R03](V2-R03.md) với 3, 5 và 11 hộp. Kiểm tra số lượng gốc, điều kiện giá, nguồn tồn kho, cấp lại quyền và xung đột báo giá.
13. Thử [V2-R04](V2-R04.md) với hai đơn, giao lại phiếu khi người cũ mất quyền, kiểm tra thời điểm mở, tìm kiếm, quyền theo biểu mẫu và phiên bản sau hoàn.
14. Thử [V2-R05](V2-R05.md) với nhóm lý do khi đóng cơ hội, gửi lại, thay quyền và xem khoản hoàn ở tháng kế. Kiểm hàm bàn giao /8.
15. Thử [V2-M01](V2-M01.md) khi một địa bàn thiếu, một nơi dư. Kiểm bản có 0 người, bản thiếu giả định, lệnh cũ và quyền duyệt.
16. Thử [V2-M02](V2-M02.md) khi thiếu mức đặt tối thiểu, sau tư vấn, tiếp nhận, mất quyền và rút đồng ý. So sánh nhiều vai trò.
17. Thử [V2-M03](V2-M03.md) với biến thể có điều kiện. Rút nguồn hoặc quyền, kiểm tra nháp cũ và phiếu khác.
18. Thử [V2-M04](V2-M04.md) khi có xung đột thanh toán sau khi duyệt, khi cấp lại quyền và khi mở bản cũ.
19. Thử [V2-M05](V2-M05.md) trên phiếu mở trước nâng cấp và phiếu mới. Kiểm phiên bản hàm bàn giao /9, quyền từng đơn, giao lại và xét độc lập.
20. Thử [V2-M06](V2-M06.md) với hai quản trị viên, mã trùng, số 0, hủy đơn và phê duyệt muộn. Đối chiếu tháng đóng phiếu trước và sau nâng cấp.
21. Thử [dự báo tháng tới](V2-M06-FORECAST.md) trước và đúng nửa đêm theo giờ Việt Nam. Kiểm tự duyệt, từ chối rồi lập lại, gửi lại lệnh sau khi đổi kỳ, hoàn tiền và quyền xem báo cáo. Đối chiếu cả dự báo 0 đồng lẫn tháng thiếu dự báo.
22. Mở [lịch sử dự báo](V2-M06-FORECAST.md) qua đầu năm, kiểm bản cuối, kỳ thiếu, số ròng 0 và tháng chỉ có hoàn tiền. Chạy nhóm API trên cả SQLite và PostgreSQL lab.
23. Kiểm `tests/test_forecast_variance.py` trên cả hai cơ sở dữ liệu và `tests/browser_variance.py` trên Chromium. Đối chiếu số 0, tháng thiếu, hai tháng bù trừ và giờ sang tháng ở Việt Nam.
24. Kiểm `tests/test_forecast_trace.py`, `tests/test_trace_math.py` và `tests/browser_trace.py`. Xác nhận tổng cuối trang, bút toán ghi muộn qua kỳ, quyền và mã phiên bản khi hai khoản bù trừ nhau.
25. Kiểm `tests/test_order_trace.py`, `tests/test_order_math.py` và `tests/browser_trace.py`. Mở đơn nhiều kỳ từ chứng từ hợp lệ. Kiểm phạm vi, lũy kế, ghi muộn và đơn hoàn nhiều lần.
26. Kiểm điều chỉnh toàn tháng, thay đổi giữa hai kỳ liền kề, hai chiều sửa giá, trang sau và số ròng từng đơn trong `tests/test_forecast_trace.py`, `tests/test_order_reductions.py`, `tests/test_reduction_math.py`, `tests/browser_trace.py` và `tests/browser_owner_overview.py`. Kiểm toàn tháng, đồng hạng, dấu phiên bản, phân trang và nhóm việc theo chiến dịch.

27. MS186 kiểm doanh thu ròng của hai tháng liền kề trong `tests/test_reduction_math.py`, `tests/test_order_reductions.py` và `tests/browser_trace.py`. Với PostgreSQL lab đã cấu hình, `tests/test_production_studios.py::test_restricted_production[False]` dùng hai tiến trình cũ xuyên nâng cấp để kiểm chặn ở lớp dữ liệu và kiểm nghiệp vụ trên API hiện tại.

28. MS187 kiểm chênh lệch số đơn và bình quân mỗi đơn bằng `tests/test_reduction_math.py`. Kiểm API có phân trang trên SQLite và PostgreSQL bằng `tests/test_order_reductions.py`, giao diện bằng `tests/browser_trace.py` và `tests/test_interface_style.py`. [Quy tắc làm tròn và tách biến động](V2-M06-FORECAST.md#số-đơn-và-bình-quân-mỗi-đơn).

29. MS188 kiểm xu hướng bằng `tests/test_reduction_math.py::test_six_month_order_trend_weights_closed_sales_and_preserves_gaps`. Trong `tests/test_forecast_history.py`, chọn hai ca kiểm quyền và đối chiếu bút toán với SQLite và PostgreSQL. Kiểm bảng thu gọn, số liệu bất nhất và hai thang đo trong `tests/browser_variance.py`, điều hướng trong `tests/browser_forecast_history.py`, quy chuẩn trong `tests/test_interface_style.py`. [Cách đọc](V2-M06-FORECAST.md#đơn-bán-theo-tháng).

30. MS189 kiểm mốc thời gian và số liệu bằng `tests/test_reduction_math.py::test_consecutive_six_month_windows_use_closed_months_and_exact_averages`. Chạy hai ca quyền và bút toán của MS188 trên SQLite và PostgreSQL, hai ca trình duyệt lịch sử và sai lệch, cùng kiểm giao diện và catalog. [Quy tắc so hai kỳ](V2-M06-FORECAST.md#so-sánh-hai-kỳ-sáu-tháng).

31. MS190 kiểm ba ca trong `tests/test_reduction_math.py` về xu hướng, hai kỳ liên tiếp và bình quân trước làm tròn. Kiểm quyền và số liệu 12 tháng trên hai DB bằng hai ca MS189 ở `tests/test_forecast_history.py`. Kiểm catalog, quy chuẩn giao diện, `tests/browser_variance.py` và `tests/browser_trace.py` do dùng chung phép tính. [Cách đối chiếu](V2-M06-FORECAST.md#tác-động-lên-doanh-thu-hai-kỳ).

32. MS191 kiểm ba ca về điều chỉnh bù trừ, xu hướng và hai kỳ trong `tests/test_reduction_math.py`. Kiểm quyền và đối chiếu 12 tháng trên SQLite, PostgreSQL bằng hai ca MS189 ở `tests/test_forecast_history.py`. Kiểm catalog và giao diện, gồm `tests/browser_variance.py` và `tests/browser_trace.py` do dùng chung phân loại bút toán. [Quy tắc phân nhóm](V2-M06-FORECAST.md#chi-tiết-điều-chỉnh-hai-kỳ).

33. MS192 kiểm [chênh lệch điều chỉnh theo cặp tháng](V2-M06-FORECAST.md#biến-động-điều-chỉnh-lớn-nhất). Giữ phạm vi chọn lọc MS191. Kiểm đồng hạng trái dấu qua năm, thiếu tháng, số lớn, tháng tạm tính, lịch sử ngoài bảng, phê duyệt, phím Escape và dữ liệu đổi trước khi mở bút toán.

34. MS193 kiểm xếp hạng và đối chiếu hai kỳ trong `tests/test_reduction_math.py`, hai ca quyền và 12 tháng của MS189, catalog, `tests/browser_variance.py`, `tests/test_interface_style.py` và `tests/test_pilot_evidence.py`. Dùng [hướng dẫn pilot WF-06](PILOT-WF06.md) để chạy thử phiếu giả lập.

35. MS194 kiểm [chuỗi WF-06](PILOT-WF06.md) ngoại tuyến bằng `python -m pytest -q tests/test_pilot_chain.py tests/test_pilot_evidence.py`. Với PostgreSQL lab, kiểm bản duyệt Studio trong `tests/test_pilot_chain_pg.py` và biên nhận Sales trong `tests/test_rfq_handoff.py`. Đây là hai nguồn kiểm riêng.

36. MS195 kiểm lệnh, dự toán và số dư [WF-06](PILOT-WF06.md) bằng `python -m pytest -q tests/test_pilot_chain.py tests/test_interface_style.py`. Kiểm cả dự toán đầu tiên, lần sửa bị chặn và báo cáo HTML.

37. MS196 kiểm [QA từng bản WF-06](PILOT-WF06.md) bằng `python -m pytest -q tests/test_pilot_chain.py tests/test_interface_style.py`. So các trạng thái đủ điều kiện, giữ lại và đã dùng. Kiểm bàn phím và bố cục thu gọn trên màn hình nhỏ.

41. MS200 kiểm căn cứ mỗi dòng bằng các phép thử MS199 và mẫu `--example-multi --require-basis`. Xem [WF-06](PILOT-WF06.md) để kiểm liên kết nhiều dòng, chi phí gộp và dữ liệu thiếu.
42. MS201 kiểm [hai sổ điều chỉnh](V2-M06-FORECAST.md#đối-chiếu-phần-còn-lại) với `tests/test_forecast_history.py` trên SQLite và PostgreSQL lab. Kiểm số học ở `tests/test_reduction_math.py`. Chạy Chromium bằng `tests/browser_variance.py` cùng `tests/test_interface_style.py`. Ca giao diện dùng phản hồi giả lập cho phần dư và thu hồi vai trò trong cơ sở dữ liệu thử.
43. MS202 kiểm [thứ tự trường WF-03](WF03-FIELD-ORDER.md) bằng nhà cung cấp mô phỏng. Bốn tệp kiểm thử thuần chạy cùng nhóm nhanh của CI. Không cần máy chủ mô hình.
44. MS203 kiểm tệp bàn giao bằng `tests/test_provenance_chain.py` và kiểm vòng đời phát hành bằng `tests/test_handoff_outcome.py`. Xem [biên nhận tối giản](AMC-STRATEGY-PROVENANCE-EVIDENCE.md#đối-chiếu-bàn-giao-ms203).
45. MS204 kiểm [việc chờ duyệt bộ nhớ](#bộ-nhớ-thương-hiệu-ms204) trên tổng quan. CI chạy hai ca API mới trên mỗi cơ sở dữ liệu và một hành trình trình duyệt.
46. MS205 kiểm [bàn giao bản dịch](#bàn-giao-bản-dịch-ms205) trong lab. CI nhánh chạy ba ca API mới trên SQLite, ca nguồn thay đổi trên PostgreSQL và ba hành trình Chromium.
47. MS206 kiểm [bản dịch chờ duyệt](#bản-dịch-chờ-duyệt-ms206) trong lab. CI nhánh thêm hai ca SQLite, một ca PostgreSQL và hành trình Chromium mở đúng bản từ Tổng quan.
48. MS207 kiểm [duyệt công cụ AI](#duyệt-công-cụ-ai-ms207). CI nhánh thêm hai ca trên cả SQLite và PostgreSQL cùng một hành trình Chromium.
49. MS208 kiểm [tác vụ chờ mô hình](#tác-vụ-chờ-mô-hình-ms208) và [phân quyền xem kết quả kinh doanh](AMC-UX-INVENTORY.md). CI nhánh thêm ba ca SQLite, một ca PostgreSQL và một hành trình Chromium.
50. MS209 kiểm [phạm vi bản giao](#đúng-bản-giao-ms209). CI nhánh thêm sáu ca Chromium trên SQLite.
51. MS210 kiểm [tìm phản hồi](#tìm-phản-hồi-ms210) qua API và trên Chromium với 101 tài liệu.
52. MS211 kiểm [hạn phản hồi](#hạn-phản-hồi-ms211), bản được gửi lại và bộ lọc kết hợp.
53. MS212 kiểm [thứ tự hạn phản hồi](#ưu-tiên-hạn-phản-hồi-ms212) và gửi lại khi đang chuyển trang.
40. MS199 kiểm sổ 06 bằng `python -m pytest -q tests/test_pilot_chain.py tests/test_pilot_evidence.py tests/test_interface_style.py`. [Hướng dẫn WF-06](PILOT-WF06.md) có ví dụ dữ liệu giả. Kiểm riêng sổ JSON bằng `--require-ledger` hoặc thêm bản Excel bằng `--workbook-06`.
39. MS198 kiểm ba bản QA và vòng Sales trả lại bằng cùng bộ lệnh MS197. Xem [kiểm kê ngoài mẫu pytest](AMC-TEST-DISCOVERY.md). Kiểm bảng bằng `python scripts/test_discovery_inventory.py --check` và logic bằng `python -m pytest -q tests/test_auto_tooling.py -k discovery_inventory`.
38. MS197 kiểm [lỗi QA và duyệt lại bản sửa](PILOT-WF06.md) bằng `python -m pytest -q tests/test_pilot_chain.py tests/test_interface_style.py`. Kiểm lỗi trùng loại, đoạn không đổi, biên nhận dùng lại, lệnh sai người, phí bản giữ và hậu kiểm.

## CI

| Sự kiện | Phạm vi |
|---|---|
| Đẩy mã lên `main` | `quick` kiểm [WF-01](WF-01.md) và [WF-02](WF-02.md) trên SQLite, Ruff, ma trận, ẩn dữ liệu, chiến dịch, RFQ, danh mục, giao diện và [phê duyệt WF-11](WF-11.md) trên PostgreSQL. `server-kit` dựng ZIP và kiểm dịch vụ trên runner riêng. `navigation-history` chạy độc lập trên SQLite và Chromium, kiểm đăng nhập, điều hướng, dự báo, lịch sử và sai lệch. `quick` kiểm thêm ba ca lịch sử, hai ca sai lệch ba ca truy nguyên, ba ca theo đơn và ba ca xếp hạng trên PostgreSQL. `navigation-history` kiểm thêm bút toán, đơn hàng và các luồng Sales trên SQLite và Chromium. `isolation` chạy song song trên PostgreSQL mới: cô lập tenant, danh tính, tiền, quyền và khóa. `browser-screens` chạy 20 tệp trình duyệt trước đây chưa có cổng. Giới hạn `quick` là 18 phút, `isolation` 20 phút, `browser-screens` 45 phút, `server-kit` và `navigation-history` 15 phút mỗi job, chưa tính chờ runner. |
| Chỉ cập nhật sổ, lưu trữ, lịch sử sổ hoặc HANDOFF trên `main` | Bỏ qua workflow Verify bootstrap. |
| Pull request | Chạy bộ đầy đủ trên mã đề xuất và bản ghép thử. Kiểm gói trên bản ghép. |
| Tag hoặc [Run workflow](https://github.com/datnv41001/ac/actions/workflows/ci.yml) | Kiểm gói và bộ đầy đủ trên phiên bản chọn. Dùng trước quyết định phát hành sau khi xác minh hạn mức và quyền. |

Bộ đầy đủ chia thành nhiều job song song. Mỗi job có PostgreSQL riêng.

- `api-tests` chạy các tệp ghi bằng chứng, các hành trình trình duyệt cũ, phép đo ngắt kết nối và diễn tập phục hồi.
- `api-parts` chạy phần còn lại của `tests/test_*.py`, chia ba phần bằng [`scripts/test_parts.py`](../scripts/test_parts.py).
- `identifier-sweep` thử mã của tổ chức khác ở mọi chỗ có thể gọi tên một bản ghi, trên SQLite và PostgreSQL, chia bốn phần. Mỗi lần đẩy, `isolation` chỉ kiểm bảng phân loại và phép thử đối chứng của nó.
- `upgrade-tests` chạy từng script nâng cấp trên cơ sở dữ liệu riêng. Một script lỗi không che script sau. Bảng kết quả nằm ở trang tóm tắt của lượt chạy, job vẫn đỏ.
- `browser-screens` chạy thêm các tệp trình duyệt còn lại.

Thêm tệp `tests/browser_*.py` thì gọi tên tệp trong `ci.yml`, hoặc ghi lý do trong `scripts/test_risk.py`. Sau đó chạy hai lệnh ghi bảng nêu trong [bảng rủi ro](AMC-TEST-RISK.md).

Đếm kết nối bị ngắt khi máy chủ gặp lỗi ngoài dự kiến: `python tests/measure_failed_answers.py --out <tệp.json>`. Phép đo đổi tên một bảng trong cơ sở dữ liệu thử để tạo lỗi thật. Sản phẩm không có tuyến cố ý gây lỗi.

Lượt mới thay lượt đang chạy của cùng PR hoặc cùng nhánh push. Giữ riêng tag và lượt thủ công. Bộ đầy đủ gồm thử API, trình duyệt và mô hình. Thí nghiệm có điều kiện riêng vẫn cần đúng sự kiện. Màu xanh của lượt nhanh chỉ áp dụng cho các ca đã chạy. Workflow không triển khai máy chủ thật.

```bash
python -m ruff check app tests migrations scripts
python scripts/acceptance_matrix.py --check
python scripts/workflow_matrix.py --check
python -m pytest -q
```

Dùng môi trường thử tách biệt và dữ liệu giả. PostgreSQL cần cấu hình lab riêng. Đọc [workflow thực tế](../.github/workflows/ci.yml) để đối chiếu điều kiện, thư viện trình duyệt và môi trường. Với thay đổi mã ứng dụng hoặc danh mục, kiểm `python scripts/auto_runtime_lock.py check` theo quy chế trước khi tích hợp. Không sửa tệp khóa bằng tay.

## Tài liệu kỹ thuật

- [Gia nhập workspace](PR16-ONBOARDING.md) · [Xác thực](IDENTITY-ADMISSION.md) · [Cách ly khách hàng](reviews/POSTGRES_CLIENT_ISOLATION_20261123.md)
- [Workforce](ADR-005-AI-WORKFORCE.md) · [QA theo phiên bản](ADR-007-QA-EVIDENCE-REVISION.md) · [Bản đồ tri thức](KNOWLEDGE_MAP.md)
- [Đối chiếu công nghệ](GITHUB_RESEARCH_AND_REUSE.md) · [Kiến trúc](ADR-001-OWN-SaaS-CORE.md) · [Đặc tả gốc](PRODUCT_SPEC_V1.md)

Giữ thông báo bản quyền Open Props theo MIT và Be Vietnam Pro theo OFL-1.1 khi phân phối. Kiểm phụ thuộc bằng [SBOM](../scripts/sbom.py) và [trạng thái giấy phép](../LICENSE-STATUS.md) trước khi tái sử dụng thương mại.

## Bộ nhớ thương hiệu MS204

Trong **Doanh nghiệp của bạn → Đang chờ quyết định**, chủ doanh nghiệp hoặc quản trị viên chọn **Xem xét bộ nhớ thương hiệu** để mở chiến dịch. Dùng phím Enter để đến bộ chọn chiến dịch. Kiểm nội dung tại mục *Điều đã học về thương hiệu*. Khi có bản nháp, chọn *Ở lại* để giữ bản nháp ở chiến dịch cũ.

- Việc chờ xử lý tính ở hiện tại, kể cả khi xem báo cáo tháng trước. Một dòng ứng với một thương hiệu trong phạm vi khách và tối đa 100 chiến dịch đang được tổng hợp. Liên kết chọn chiến dịch đầu tiên theo tên rồi mã. Thương hiệu chưa có chiến dịch trong tập này chưa có liên kết.
- Chỉ tính bản sửa mới nhất, do người khác viết và chưa có quyết định. Dòng tổng quan chỉ có tên thương hiệu, số đề xuất và đường dẫn. Khi có hơn 200 đề xuất cần xử lý, danh sách bộ nhớ ưu tiên 200 đề xuất mới nhất có thể xem xét và tổng quan ghi 200+. Tối đa 20 dòng quyết định thuộc mọi loại trên tổng quan.
- Mục hết hạn hoặc mất nguồn có thể bị từ chối. API kiểm lại nguồn, thời hạn, phiên bản và quyền khi duyệt. Người viết có thể rút đề xuất của mình tại màn chiến dịch.
- Mở liên kết chủ động chọn lại đúng chiến dịch. Làm mới nền giữ lựa chọn thủ công và biểu mẫu đang sửa.

Kiểm tra trong lab bằng hai ca có tên bắt đầu bằng `test_brand_memory_` ở `tests/test_owner_overview.py` và `tests/browser_owner_overview.py::test_owner_reopens_the_same_memory_link_after_a_manual_brand_change`. Đặt `OWNER_SHOTS` tới thư mục bằng chứng riêng để lưu ảnh và thời gian từ thao tác tới khi hiện đề xuất và tiêu điểm. Lùi về 25d7efaf theo quy trình Git nếu cần, giữ nguyên nhật ký nghiệp vụ.

## Bàn giao bản dịch MS205

Chủ doanh nghiệp hoặc quản trị viên chọn **Doanh nghiệp của bạn → Đối chiếu bản dịch**. Bộ lọc khách hàng đi theo liên kết. Cũng có thể mở **Bản giao → Bàn giao bản dịch**. Chọn tài liệu đã duyệt và ngôn ngữ đích. Nếu có một ngôn ngữ phù hợp, hệ thống tự chọn.

1. So lần sửa QA của bản gốc với nội dung và phiên bản dịch. Kiểm các cặp cần đối chiếu thủ công và mở quy đổi đơn vị nếu có.
2. Đọc từng điều kiện chưa nêu trong nội dung. Chỉ đánh dấu sau khi đã xác nhận. Nếu cần sửa, dừng và yêu cầu bản mới.
3. Chọn **Bàn giao bản dịch** để ghi nhận nội bộ. Không gửi ra ngoài. Nếu phản hồi không xác định, thử lại ngay tại màn này để dùng lại khóa của lần ghi trước. Khi bản hoặc quyền đã thay đổi, tải lại và kiểm tra lại từ đầu.

Danh sách tài liệu để tra cứu có thể bao gồm tài liệu chưa có bản dịch. Tổng quan chưa cộng bản dịch vào số quyết định. Mỗi lần chọn tài liệu, GET .../localizations/handover-candidates lấy bản mới nhất theo từng ngôn ngữ, loại bản đã bàn giao, bản lỗi và bản do chính người xem dịch. Máy chủ so lại tài liệu và bản yêu cầu đã phê duyệt. POST .../localizations/{lid}/handover kiểm lại dưới khóa và đối chiếu mã băm cùng các điều kiện được xác nhận. Nếu cùng nguyên văn được duyệt lại, lần sửa QA mới vẫn làm mất hiệu lực bản dịch cũ.

Kiểm trong lab bằng tests/test_localization.py, tests/browser_translation_handover.py, tests/browser_owner_overview.py và tests/test_interface_style.py. Đặt OWNER_SHOTS trỏ tới thư mục riêng để lưu ảnh và thời gian kiểm tra. Dùng dữ liệu giả và giữ biên nhận ngoài Git. Có thể lùi phần mã về ea87bcc2, giữ nguyên nhật ký nghiệp vụ.

## Bản dịch chờ duyệt MS206

Tại **Doanh nghiệp của bạn**, chọn khách hàng rồi **Bản dịch chờ duyệt**. Có thể để tất cả khách hàng. Đổi ngôn ngữ để thu hẹp danh sách. Kiểm tra chiến dịch, mã tài liệu và phiên bản trước khi mở. Nếu bản đã thay đổi, quay về danh sách, chọn **Kiểm tra lại** và đọc lại bản mới trước khi [bàn giao](#bàn-giao-bản-dịch-ms205).

- Chỉ chủ doanh nghiệp hoặc quản trị viên được đọc. Danh sách bỏ qua bản do chính người xem dịch, bản đã giao, bản bị chặn, bản có lần duyệt QA hoặc nguồn không còn phù hợp. Khi bản mới nhất không đạt, hệ thống không lấy bản cũ thay vào.
- GET `/api/tenants/{tenant_id}/translation-queue` nhận `client_id`, `locale` (vi-VN, en-US) và `offset` tùy chọn. Trả về thông tin nhận diện, không trả nội dung dịch. Mỗi trang kiểm tối đa 10 ứng viên. `total` là số bản đủ điều kiện trên trang. Khi có `next_offset`, tiếp tục kể cả khi trang hiện tại trống. Nếu danh sách thay đổi giữa hai lần đọc, nên kiểm tra lại từ đầu.
- Trong lab SQLite, 4 tài liệu giả cùng chiến dịch và cùng hồ sơ nguồn cần 91 SELECT trong một yêu cầu, so với 372 SELECT khi tra riêng. Với một tài liệu, danh sách cũng dùng 91 SELECT. Chưa đo tải nhiều hồ sơ khác nhau. Mỗi yêu cầu kiểm lại nguồn, mỗi lần ghi vẫn kiểm riêng và khóa như trước.

## Duyệt công cụ AI MS207

1. Trong **Doanh nghiệp của bạn**, chọn khách hàng hoặc tất cả, rồi chọn **Duyệt công cụ AI**. Mỗi trang xét tối đa 10 đề xuất. Nếu còn nút **Trang sau**, có thể đi tiếp cả khi một trang không có bản phù hợp.
2. Kiểm khách hàng, chiến dịch, vai trò và mã đề xuất. Mở đề xuất để xem lý do. So **Hiện dùng** với **Sau khi duyệt**. Danh sách mới thay toàn bộ danh sách cũ của vai trò trong chiến dịch. Công cụ không còn trong danh sách sẽ không được dùng qua quyền này.
3. Chỉ chủ doanh nghiệp hoặc quản trị viên khác người đề xuất được duyệt. Ghi lý do rồi chọn **Duyệt danh sách**. Khi một đề xuất được duyệt, các đề xuất khác cho phiên bản cũ hết hiệu lực. Nếu dữ liệu đã thay đổi, tải lại. Nếu chưa nhận đủ biên nhận, chọn **Thử lại** ngay tại màn này để gửi lại cùng quyết định và khóa.
4. Quyết định được ghi nội bộ. Màn này không tạo phiên, phát khóa, gọi công cụ hay chạy mô hình. Xem [quy trình công cụ và thu hồi](campaign-engine/SANDBOX-OPERATIONS.md).

Dưới `/api/tenants/{tenant_id}`, GET `/ai-tool-queue` nhận client_id và offset tùy chọn. total chỉ đếm bản đủ điều kiện trên trang, previous_offset và next_offset chỉ xuất hiện khi còn trang tương ứng. Danh sách không kèm ghi chú, nội dung công cụ, mã xác thực hay biên nhận. GET `/campaigns/{campaign_id}/ai-tools/{role}/proposals/{proposal_id}` yêu cầu client_id, kiểm lại phiên bản và định nghĩa trước khi trả chi tiết. POST decisions giữ nguyên kiểm tra độc lập dưới khóa. Khi có thay đổi đồng thời, tải lại từ đầu để cập nhật các trang.

## Tác vụ chờ mô hình MS208

Tại **Cho chủ doanh nghiệp**, chọn khách hàng hoặc tất cả, mở **Việc chờ mô hình** trong phần rủi ro. Danh sách phản ánh hiện tại, độc lập với tháng của các chỉ số. Chọn **Xem tác vụ** để đọc lại nguyên nhân và hai chính sách.

- **Đang áp dụng** là quyết định đã gắn với tác vụ. Mặc định là chờ mô hình. Tác vụ trên nhóm worker và quy trình không hỗ trợ mẫu chỉ có thể chờ.
- **Thương hiệu** là quyết định hiện hành. Cùng lựa chọn nhưng khác phiên bản vẫn cần đối chiếu. Chủ doanh nghiệp hoặc quản trị viên quyết định cho thương hiệu. Biên tập viên mới có thể áp dụng quyết định cho tác vụ đang chờ có hỗ trợ mẫu.
- **Mở báo cáo** tải đúng mã tác vụ kể cả khi nằm ngoài danh sách 100 lượt mới nhất. Nếu việc đã tiến triển hoặc quyền thay đổi, kiểm tra lại danh sách. Xem báo cáo không tự đổi chính sách, chạy mô hình hoặc ghi thêm lượt xử lý.

Dưới `/api/tenants/{tenant_id}`, GET `/model-waits` nhận client_id và offset tùy chọn. Chỉ tác vụ queued có sự kiện xử lý cuối là waiting mới được xét. Khi tìm sự kiện này, bỏ qua dòng routing_policy. Mỗi trang xét tối đa 10 tác vụ, total chỉ tính bản được xem trên trang. Dùng next_offset nếu có, kể cả khi trang trống. GET `/model-waits/{rid}` bắt buộc client_id và kiểm lại phạm vi, quyền và trạng thái. Chỉ trả thông tin nhận diện, lý do chuẩn hóa và chính sách rút gọn. Không gửi nội dung brief hoặc nhật ký.

## Đúng bản giao MS209

- **Phê duyệt**. Đối chiếu khách, thương hiệu, chiến dịch và mã bản trước khi mở hàng chờ. Người tạo và người sửa gần nhất cần một người khác duyệt. Đổi bản đã gửi sẽ đổi liên kết. Tải lại rồi đăng nhập bằng tài khoản còn quyền để xem đúng phiên bản.
- **Bản giao**. Chọn **Xem bản đã gửi** để mở phiên bản mới nhất trên dòng. Nếu khách đã phản hồi bản cũ rồi agency gửi lại, chọn **Xem bản khách đã phản hồi** để đối chiếu. **Mở bản cần sửa** chọn đúng tài liệu làm việc và bỏ phần xem bản gửi trước.
- **Khách nhận**. Mã bản trên cổng khách dùng để phân biệt các tài liệu trùng tên. Chỉ trả nội dung được chia sẻ theo quyền hiện hành. Một liên kết không cấp thêm quyền.
- **Giới hạn**. Danh sách phiên bản dùng **Xem thêm bản bàn giao**. Phản hồi trên màn Bản giao có [bộ lọc và phân trang](#tìm-phản-hồi-ms210). Nhãn nội bộ phản ánh danh mục hiện tại, không khôi phục tên lịch sử.

Kiểm trong lab với dữ liệu giả. Chạy từ gốc repo trong môi trường đã cài phụ thuộc trình duyệt và Chromium.

```bash
python -m pytest -q tests/browser_review_scope.py tests/browser_handoff_outcome.py tests/browser_change_points.py tests/browser_run_again.py::test_a_refused_document_is_sent_again_from_the_desk tests/test_interface_style.py
```

Đặt `AMC_MS209_SCREENSHOTS` trỏ ra ngoài checkout nếu cần sáu ảnh và thời gian mở bản. Kiểm lại quyền khách, biên nhận và phản hồi trên cả SQLite và PostgreSQL theo quy trình lab của sổ mục 5. Không cần đổi dữ liệu hoặc cấu trúc bảng khi lùi giao diện về `67fb0b9b`.

## Tìm phản hồi MS210

Trong **Bản giao**, chọn khách. Nhập một phần tiêu đề hoặc ý kiến của khách rồi nhấn **Enter** hoặc **Tìm bản giao**. Có thể gõ tiếng Việt không dấu. Chọn **Xem thêm bản giao** ở cuối danh sách để đọc trang tiếp. **Xóa bộ lọc** trở về tất cả khách. Nút làm mới không gian làm việc giữ bộ lọc đã áp dụng và bắt đầu lại ở trang đầu.

- Tìm trên tiêu đề hiện tại và ý kiến thuộc quyết định gần nhất của mỗi tài liệu (duyệt, từ chối hoặc yêu cầu sửa). Nếu gửi lại và còn chờ khách, vẫn tìm thấy ý kiến ở bản trước. Bình luận, bản nháp chưa gửi và các quyết định cũ hơn không thuộc phạm vi tìm kiếm.
- Bản trả sửa được xếp trước, sau đó theo thời điểm gửi mới nhất. Khi có thay đổi ở trang khác, làm mới để cập nhật thứ tự. Bộ lọc chỉ áp dụng cho màn Bản giao. Phần kết quả của Đội ngũ AI vẫn theo trang đầu chung.
- API nội bộ `GET /api/tenants/{tenant_id}/handoffs` nhận `client_id`, `q` tối đa 160 ký tự, `limit` từ 1 đến 100 (mặc định 100) và `cursor`. Dùng nguyên giá trị `next` khi `more` đúng. Giữ cùng bộ lọc. Khi hết trang, `next` là null. Nếu mốc bị gửi lại, đổi nhóm hoặc ra ngoài phạm vi, máy chủ trả 422. Bỏ con trỏ và tìm lại. Không đưa dữ liệu nhạy cảm vào từ khóa hoặc lưu chuỗi truy vấn vào nhật ký truy cập.
- Chỉ nhân viên trong không gian làm việc được đọc. Loại bản nội bộ do quy trình hướng dẫn sản phẩm tạo trước khi tìm và phân trang. Giữ nguyên quyền xem địa chỉ người phản hồi và quyền gửi lại. Không có migration mới.

```bash
python -m pytest -q tests/test_handoff_outcome.py -k "handoffs_ or internal_guide_producer or every_other_end or only_the_staff or customers_decision_reaches"
python -m pytest -q tests/browser_handoff_search.py tests/browser_handoff_outcome.py tests/browser_run_again.py::test_a_refused_document_is_sent_again_from_the_desk tests/browser_review_scope.py::test_same_title_and_version_keep_each_clients_review_and_feedback_separate tests/test_interface_style.py
```

Kiểm nhánh PostgreSQL trong lab theo sổ mục 5. Với Chromium, đặt `AMC_MS210_SCREENSHOTS` trỏ ra ngoài Git để thu ảnh ở 390, 820 và 1440 px. Lùi đồng thời giao diện, máy chủ và tệp ghi nhận môi trường về `fcdb4078` nếu cần.

## Hạn phản hồi MS211

Trong **Bản giao**, chọn **Trạng thái phản hồi**. Kết quả cập nhật ngay và kết hợp với khách hàng, tiêu đề hoặc ý kiến đang tìm. Làm mới để cập nhật khi đến hạn. **Xóa bộ lọc** đặt lại cả ba trường.

| Nhóm | Tham số `state` của [GET handoffs](../app/handoff_outcome.py) | Điều kiện ở lần gửi hiện tại |
|---|---|---|
| Khách trả sửa | `returned_by_customer` | Khách từ chối hoặc yêu cầu sửa. |
| Quá hạn | `customer_deadline_passed` | Chưa có quyết định, đã đến hoặc qua hạn. |
| Chờ khách | `with_customer` | Chưa có quyết định, vẫn còn hạn. |

Bình luận giữ nguyên thời hạn. Khi gửi lại, bản mới chuyển sang **Chờ khách**. Ý kiến lần trước vẫn tìm được và có liên kết đến bản gốc. Bỏ tham số `state` để xem tất cả, kể cả bản đã duyệt, đã hủy hoặc đang sửa.

Mỗi yêu cầu dùng một mốc UTC. Máy chủ áp dụng bộ lọc trước khi tìm không dấu và phân trang. Nếu nhận 409 do bản giao đổi giữa hai lần đọc hoặc 422 do con trỏ không còn hợp lệ, tìm lại từ trang đầu với cùng bộ lọc. Khi đổi bộ lọc, bỏ con trỏ cũ.

Kiểm bằng dữ liệu giả, đặt `AMC_MS211_SCREENSHOTS` ngoài Git khi cần thu ảnh. Chỉ chạy dòng PostgreSQL trong lab đã cấu hình theo mục 5 của sổ.

```bash
python -m pytest -q tests/test_handoff_outcome.py -k '(handoffs_ or every_other_end or only_the_staff or customers_decision_reaches or unanswered_version or internal_guide_producer) and sqlite'
AMC_TEST_PG=1 python -m pytest -q tests/test_handoff_outcome.py -k '(handoffs_ or every_other_end) and postgres'
python -m pytest -q tests/browser_handoff_search.py tests/browser_run_again.py::test_a_refused_document_is_sent_again_from_the_desk tests/test_interface_style.py
```

Lùi đồng bộ máy chủ, giao diện và tệp ghi nhận môi trường về `a6ef4757` nếu cần. Không thay đổi cấu trúc dữ liệu.

## Ưu tiên hạn phản hồi MS212

Trong **Bản giao**, chọn **Chờ khách**. Hạn trả lời gần nhất đứng trước và được in đậm ngay trên giờ gửi. Có thể chọn một khách hoặc tìm theo từ khóa. **Xem thêm bản giao** tiếp tục theo thứ tự này. Các nhóm khác giữ thứ tự cũ.

[GET handoffs](../app/handoff_outcome.py) với `state=with_customer` xếp hạn tăng dần, rồi mã biên nhận tăng dần khi trùng hạn. Cả hai khóa đều áp dụng trước khi giới hạn số dòng. Dùng nguyên giá trị `next` cho `cursor` cùng bộ lọc. Khi đổi bộ lọc hoặc nâng cấp từ MS211, bắt đầu lại ở trang đầu.

Khi bản ở mốc chuyển trang hết hạn hoặc được gửi lại, mốc cũ bị từ chối. Nếu gửi lại khiến một tài liệu đã xem xuất hiện lần nữa ở trang sau, chọn **Tìm lại** để đọc từ đầu và giữ bộ lọc. Danh sách không tự cập nhật theo thời gian thực. Làm mới để nhận các thay đổi khác.

Kiểm với dữ liệu giả, đặt `AMC_MS212_SCREENSHOTS` ngoài Git để thu sáu ảnh. Chỉ chạy dòng PostgreSQL trong lab đã cấu hình theo mục 5 của sổ.

```bash
python -m pytest -q tests/test_handoff_outcome.py -k '(handoffs_ or internal_guide_producer or every_other_end or only_the_staff) and sqlite'
AMC_TEST_PG=1 python -m pytest -q tests/test_handoff_outcome.py -k '(handoffs_ or every_other_end) and postgres'
python -m pytest -q tests/browser_handoff_search.py::test_waiting_handoffs_show_nearest_deadline_before_newer_shares tests/browser_handoff_search.py::test_filter_handoffs_by_current_response tests/test_interface_style.py
python -m pytest -q tests/browser_handoff_search.py::test_waiting_handoffs_show_nearest_deadline_before_newer_shares tests/browser_handoff_search.py::test_find_customer_decision_beyond_a_hundred_documents tests/browser_run_again.py::test_a_refused_document_is_sent_again_from_the_desk -k 'waiting_handoffs or 390'
```

Nếu cần, lùi đồng bộ API, giao diện và tệp ghi nhận môi trường về `01535e19`. Không đổi cấu trúc dữ liệu.

## Chuỗi từ kế hoạch tới câu trả lời của khách (AD-39)

Cần PostgreSQL lab với cơ sở dữ liệu tên bắt đầu bằng `amc_test`, đã chạy migration, và Chromium. Hành trình tự nhập `catalog/research-strategy-v3.json` vào cơ sở dữ liệu đó. Mặc định dùng máy giả, không gọi mô hình.

```sh
AMC_TEST_PG=1 AMC_CHAIN_EVIDENCE="$EVIDENCE" python -m pytest -q -s tests/browser_strategy_chain.py
```

Chạy với mô hình đã ghim bằng cùng lệnh, thêm các biến sau. Mỗi lần gọi mô hình bốn lượt.

| Biến | Giá trị |
|---|---|
| `AMC_CHAIN_MODEL` | `pinned` |
| `AMC_LOCAL_MODEL_URL` | Địa chỉ loopback, kết thúc bằng `/v1` |
| `AMC_EVAL_MODEL_FILE` | Tệp trọng số đã ghim |
| `AMC_CHAIN_CONTAINER` | Tên container mô hình đang mở địa chỉ trên |
| `AMC_CHAIN_KNOWN_ANSWER` | Tệp JSON có `key`, `variant`, `payload` của một yêu cầu đã lưu kết quả |

Giữ thư mục bằng chứng ngoài Git. Cách đọc kết quả và giới hạn ở [bằng chứng truy nguồn](AMC-STRATEGY-PROVENANCE-EVIDENCE.md#từ-kế-hoạch-đã-duyệt-tới-câu-trả-lời-của-khách-ad-39).

## Đo truy vấn (AD-23)

`tests/measure_queries.py` tạo một tổ chức giả lập qua API (tối đa 60 đến 100 bản ghi mỗi danh sách), đọc 49 danh sách và màn hình tính toán, rồi ghi số câu lệnh, thời gian và mã băm của câu trả lời. Hai bản mã đọc cùng một tệp SQLite nên so được trực tiếp. Số câu lệnh không phụ thuộc máy. Thời gian thì có.

```bash
python -X utf8 tests/measure_queries.py --db measure.db --code <bản trước> --out before.json
python -X utf8 tests/measure_queries.py --db measure.db --out after.json
python -X utf8 tests/measure_queries.py --compare before.json after.json
python -m pytest -q tests/test_query_counts.py
```

Trước là `cb3cdda4`. Mỗi bản được đo ba lượt xen kẽ trên cùng dữ liệu. Thời gian là trung vị của ba lượt trên SQLite, máy đang chạy việc khác, nên các màn hình không đổi cũng lệch tới hơn bốn lần giữa các lượt. Cả 49 câu trả lời giống nhau sau khi che các trường ghi thời điểm của chính yêu cầu.

| Danh sách | Dòng | Câu lệnh trước | Câu lệnh sau | Trung vị trước (ms) | Trung vị sau (ms) |
|---|---|---|---|---|---|
| Đối soát phí dịch vụ của một khách | 32 | 359 | 18 | 410 | 24 |
| Brief hợp tác KOL | 30 | 216 | 9 | 122 | 34 |
| Phạm vi công việc | 100 | 206 | 8 | 144 | 24 |
| Báo giá | 60 | 156 | 9 | 104 | 28 |
| Sự cố | 60 | 126 | 8 | 98 | 36 |
| Đối chiếu callback thanh toán, 30 hoá đơn | 10 | 103 | 15 | 69 | 23 |
| Bàn khách tiềm năng | 60 | 86 | 14 | 79 | 26 |
| Sổ tín dụng | 15 | 86 | 14 | 54 | 28 |
| Hoá đơn | 30 | 73 | 14 | 62 | 20 |
| Yêu cầu hỗ trợ | 60 | 66 | 7 | 39 | 22 |
| Cờ tính năng | 60 | 66 | 7 | 60 | 21 |
| Hợp đồng | 40 | 46 | 7 | 39 | 28 |
| Thanh toán | 30 | 36 | 7 | 38 | 18 |

Các danh sách này từng hỏi thêm từ một đến mười một câu lệnh cho mỗi dòng. Nay phần con của cả danh sách được đọc chung (`database.children`). `tests/test_query_counts.py` giữ quy tắc: tổ chức có 12 bản ghi không được dùng nhiều câu lệnh hơn tổ chức có 4.

Giới hạn và việc còn lại:

- Danh sách bản sửa tri thức, danh mục sản phẩm và mục tiêu doanh nghiệp vẫn hỏi một hoặc hai câu lệnh mỗi dòng. Trang dừng ở 100, 50 và 50 dòng. Phần tóm tắt tri thức nằm trong tệp đóng băng. Bài kiểm không cho con số này tăng.
- Các danh sách thương mại, hỗ trợ và hoá đơn chưa phân trang, nên dung lượng trả về vẫn tăng theo số dòng.
- Chưa đo thời gian trên PostgreSQL. Ở đó mỗi câu lệnh còn thêm một lượt đi về qua mạng.
- Đề xuất chỉ mục, chưa làm vì phiên bản dữ liệu giữ ở 27. `memberships(user_id)`: lúc đăng nhập, việc tìm tổ chức của một người đang quét cả bảng (`SCAN memberships`), có chỉ mục thì thành `SEARCH`. `knowledge_commands(tenant_id, campaign_id trong result)`: sổ của một chiến dịch đang được lọc từ mọi lệnh của khách hàng, có chỉ mục thì đọc đúng chiến dịch. Kế hoạch được xem trên SQLite. Cần xem lại bằng `EXPLAIN` trên PostgreSQL trước khi quyết định.

## Mã đã bỏ và mã giữ lại (AD-22)

Ứng viên được tìm bằng `ast`, `ruff` và bộ quét tên trong HTML, JS, CSS. Một mục chỉ bị bỏ khi không còn tên của nó trong `app`, `scripts`, `tests`, `migrations`, `catalog`, `docs`, kể cả tên viết dạng chuỗi, và khi tệp không bị đóng băng hoặc ghim mã băm.

| Ứng viên | Bằng chứng | Quyết định |
|---|---|---|
| `schemas.StrategyDraft`, `revision_rounds.charges`, `influence_execution_models.KINDS`, `webhooks.PROTOCOL`, `billing_payments.Gateway` | Tên chỉ còn ở dòng định nghĩa. `StrategyDraft` có thêm trong bản vá lịch sử `docs/reviews/starter-fixes.patch`, không được chạy. `charges` trong phản hồi API là khoá khác | Bỏ |
| `__all__` ở 10 tệp `*_models.py` | Không có `import *` nào trong kho | Bỏ |
| Các lớp CSS `hero`, `hero-orb`, `eyebrow`, `metric-grid`, `nav-title`, `top-pill`, `two-col`, `scope-note`, `context-label`, `knowledge-card` | Không có trong chuỗi nào của HTML, JS, Python, kể cả tiền tố ghép tên. So từng quy tắc trước và sau: các quy tắc còn lại giữ nguyên nội dung và thứ tự | Bỏ |
| Hàm gắn trigger SQLite, giống nhau ở 11 tệp | Lược đồ SQLite tạo trước và sau có cùng 531 đối tượng, 192 trigger, cùng mã băm | Gộp vào `database.sqlite_guards` |
| `clock` ở 5 tệp, `stamp` ở 4 tệp, hàm đổi sang UTC ở 4 tệp | Cùng thân hàm | Gộp vào `desk_time`, dùng `knowledge_store.aware` |
| `_store` ở `ad_accounts` và `optimization_questions` | Cùng kiểm quyền người duyệt | Gộp vào `campaign_planner.approver_store` |
| `AFTER_SHARE` ở `knowledge_watch` | Cùng bảng với `handoff_outcome` | Dùng chung một bảng |
| `lead_desk.onboarding_for`, `weekly_report.approved_report`, `revops.source_action`, `c3_releases.roles`, `registry.release` | Chỉ bài kiểm gọi, và bài kiểm đó giữ một quy tắc của sản phẩm | Giữ |
| `video_storyboard.is_run`, `c3_assets.render`, `c3_marketing.ROLES`, `knowledge_store.aware` trùng với `delivery.as_utc` | Tệp đóng băng hoặc đang do nhóm khác sửa | Giữ |
| Hàm JS ngắn như `node`, `add`, `when` lặp ở nhiều màn hình | Mỗi màn hình là một mô-đun độc lập. Tệp dùng chung sẽ thêm ràng buộc thứ tự tải, không làm mã đơn giản hơn | Giữ |
| 31 mã vai trò chỉ có trong `catalog/` và `owner-tools.js` | Nhãn danh mục được bảo vệ | Giữ |
| `engineering/`, `research/`, `docs/evaluation/` | Hồ sơ bằng chứng lịch sử | Giữ |
