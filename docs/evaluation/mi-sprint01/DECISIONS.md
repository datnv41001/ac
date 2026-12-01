# Bốn quyết định Research gửi cho editor

Các trích đoạn tiếng Anh dưới đây lấy từ lần chạy candidate xác định trên bốn brief đã biết. Phương pháp phỏng vấn và hai giả thuyết cho từng loại quyết định do Codex soạn trước. S1 và S2 chỉ có nghĩa bên trong từng brief. Cột nguồn trong JSON ghi case, handle và digest. [Đầu ra đầy đủ](candidate.json) · [Nguồn tổng hợp](r1/inputs-RS01.json) · [Bốn bản dựng nội dung r1 của editor](r1/03-WF03-STUDIO.md)

SHA-256 của đầu ra CLI: `03b9ad99eccab4dbb2a24ab28c0504d8e9ca83da27aa4689da9cd628b80170a4`.

## Tile

Contractor estimators preparing a tender for a clinic. **CTA trong brief** — Request a project quantity quote.

- **tile/S1 · fact** — A carton covers 1.44 square metres; the tender sheet lists 86 square metres before waste. Whole cartons only. Waste allowance needs estimator approval. Freight is quoted separately.
- **tile/S2 · observation** — Two of five synthetic tender worksheets list area but omit an allowance. Synthetic convenience sample; no population estimate.

**Hai giả thuyết cần phân biệt**

- *Explain the product in use* — The estimator cannot translate the stated area into a whole-carton request.
- *Clarify the offer before purchase* — The estimator can work out coverage but lacks authority to choose the waste allowance.

**Bằng chứng cần thu.** Ask the estimator to mark the next line on the tender sheet and identify who can approve it. Đơn vị quan sát đề xuất: two distinct eligible buying episodes with permission.

**Quy tắc khi cả hai tình huống đều có cùng tín hiệu**

- needs a worked quantity example → propose explain_use for internal review.
- waits for approval of the allowance → propose explain_terms for internal review.

Khi thiếu dữ kiện hoặc tín hiệu trái chiều: *hold and return to the commissioning owner*.

**Đo lường tham khảo.** qualified quantity request, unique eligible request, 14 days, one per request ID, includes the item and the buyer's requested next step. Nguồn lưu trữ chưa cấp quyền KPI. Candidate xuất `archive_reference_only` và để trống contract có hiệu lực.

## Delivery

Warehouse buyers arranging delivery to a site with a loading window. **CTA trong brief** — Submit a delivery-window RFQ.

- **delivery/S1 · fact** — The rack is delivered flat packed. The quote form accepts a site window and access note. Carrier availability requires written confirmation; unloading is excluded.
- **delivery/S2 · observation** — Three of six synthetic RFQs requested arrival before noon; none recorded carrier acceptance. Synthetic convenience sample; no population estimate.

**Hai giả thuyết cần phân biệt**

- *Explain the product in use* — The buyer needs help recording the site's receiving constraints.
- *Clarify the offer before purchase* — The buyer has the constraints but needs a carrier's written confirmation before proceeding.

**Bằng chứng cần thu.** Inspect the last eligible RFQ with permission. Which field stayed blank, and who owned the next step? Đơn vị quan sát đề xuất: two distinct eligible buying episodes with permission.

**Quy tắc khi cả hai tình huống đều có cùng tín hiệu**

- cannot specify the site access or window → propose explain_use for internal review.
- has supplied access and awaits carrier confirmation → propose explain_terms for internal review.

Khi thiếu dữ kiện hoặc tín hiệu trái chiều: *hold and return to the commissioning owner*.

**Đo lường tham khảo.** qualified delivery RFQ, unique eligible request, 10 days, one per request ID, includes the item and the buyer's requested next step. Nguồn lưu trữ chưa cấp quyền KPI. Candidate xuất `archive_reference_only` và để trống contract có hiệu lực.

## Counter

Shop supervisors choosing a printer for relabelling returns at a shared counter. **CTA trong brief** — Request a label demonstration.

- **counter/S1 · fact** — The device prints a sample from a supplied text file. A sample roll is available at the counter. Demonstration by appointment. No throughput or compatibility guarantee.
- **counter/S2 · observation** — Two of four synthetic demo notes mention switching label formats during a shift. Synthetic convenience sample; no population estimate.

**Hai giả thuyết cần phân biệt**

- *Explain the product in use* — The supervisor needs to see the supplied text printed during the shift task.
- *Clarify the offer before purchase* — The supervisor understands the sample but needs to arrange who attends the appointment.

**Bằng chứng cần thu.** Walk through the latest demo enquiry. Ask to see the requested sample or the scheduling step that held it up. Đơn vị quan sát đề xuất: two distinct eligible buying episodes with permission.

**Quy tắc khi cả hai tình huống đều có cùng tín hiệu**

- first seeks a sample output to inspect → propose explain_use for internal review.
- has a sample and seeks an appointment arrangement → propose explain_terms for internal review.

Khi thiếu dữ kiện hoặc tín hiệu trái chiều: *hold and return to the commissioning owner*.

**Đo lường tham khảo.** confirmed demonstration request, unique eligible request, 7 days, one per request ID, includes the item and the buyer's requested next step. Nguồn lưu trữ chưa cấp quyền KPI. Candidate xuất `archive_reference_only` và để trống contract có hiệu lực.

## Check

Retail purchasing leads comparing readers for receiving stock at the service counter. **CTA trong brief** — Request a side-by-side counter trial.

- **check/S1 · fact** — The counter kit includes a reader and a printed sample card. Trials use the shop's sample labels. Host connection must be checked at the trial. No claim about scan speed or error reduction.
- **check/S2 · observation** — In three synthetic enquiry notes, two buyers asked whether a damaged label could be included. Synthetic convenience sample; no population estimate.

**Hai giả thuyết cần phân biệt**

- *Explain the product in use* — The buyer wants a repeatable comparison with the shop's own label conditions.
- *Clarify the offer before purchase* — The buyer has identified the labels but needs to verify the host setup before a trial.

**Bằng chứng cần thu.** Ask what the buyer would bring to the counter and what they must check before trying the reader. Đơn vị quan sát đề xuất: two distinct eligible buying episodes with permission.

**Quy tắc khi cả hai tình huống đều có cùng tín hiệu**

- needs a repeatable label comparison → propose explain_use for internal review.
- has the labels and first checks the host setup → propose explain_terms for internal review.

Khi thiếu dữ kiện hoặc tín hiệu trái chiều: *hold and return to the commissioning owner*.

**Đo lường tham khảo.** confirmed comparison request, unique eligible request, 21 days, one per request ID, includes the item and the buyer's requested next step. Nguồn lưu trữ chưa cấp quyền KPI. Candidate xuất `archive_reference_only` và để trống contract có hiệu lực.
