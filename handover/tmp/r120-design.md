# AD-59 part two — the PAGE: design brief for run 120 (16/12/2026)

Sandbox only. No real money, no customer, no price. No API change in this run: the page uses the routes of part two as they
are (`POST /subscription/change/preview`, `GET /credits`, `POST /credits`, `trial_days` of `POST /subscription`, `trial_end`
of `GET /subscription`). Static files and tests lie OUTSIDE the runtime fingerprint: this run records NO fingerprint and runs
NO migrate. Label of the run: `AD-59f`. Previous records commit: `24b7299`. Item code of part two: `39e913e`.

## 0. Text of the sheet amendment (Vietnamese, committed BEFORE the page; fields 8 and 11 of the sheet of AD-59)

FIELD 8 (append): « Bổ sung ở lượt 120 ({TIME} ngày 16/12/2026), trước khi vẽ trang, cho trang của phần hai: mẫu đăng ký có ô «Số ngày dùng thử (0 đến 30)» gửi `trial_days`; thẻ thuê bao ghi «Dùng thử: đến …» và nói rõ kỳ dùng thử không có hóa đơn khi kỳ hiện tại là kỳ dùng thử; mục «Xem trước khi đổi gói» đứng dưới thẻ thuê bao, chỉ với `admin`, `owner` khi thuê bao đang dùng: chọn gói cần tính rồi bấm «Tính xem trước», trang ghi phần thời gian còn lại của kỳ hiện tại (ở kỳ dùng thử bằng 0 và ghi «kỳ dùng thử không tính tiền»), mỗi kỳ kế, tổng, lúc có hiệu lực và câu ghi chú của máy chủ; phép tính không ghi gì nên trang không đọc lại sau nó; mục «Tín dụng» đứng dưới mục «Hóa đơn»: `viewer` đọc, `admin` và `owner` ghi, `editor` không có mục; ghi số dư, số đã hết hạn, các hóa đơn mở với số đã dùng tín dụng và còn phải trả, sổ tín dụng mới nhất trước; mẫu «Ghi một dòng tín dụng» lấy loại (cấp, dùng, hết hạn), số tiền và trường đúng theo loại (hóa đơn mở còn nợ với «dùng»; lần cấp còn số với «hết hạn»; hạn và ghi chú với «cấp»); hóa đơn đã dùng tín dụng không có lệnh «Vô hiệu» và ghi lý do; từ chối 409 thì đọc lại trang trước, từ chối khác giữ nội dung đã gõ; không đổi API nên không có fingerprint mới (tệp dưới `app/static` và phép thử nằm ngoài fingerprint); không ghi tên tiền tệ. »

FIELD 11 (append, at most 300 characters): « Bổ sung ở lượt 120: hành trình Chromium thứ ba ở `tests/browser_billing.py` (dùng thử, xem trước, tín dụng: cấp, dùng theo thứ tự, hết hạn, trang mở từ trước; `editor`, `viewer`, người liên hệ của khách), đỏ trên trang cũ rồi xanh; ảnh và số đo ở `$W/evidence/AD-59/screens-120/`. »

## 1. Files of the item (exactly these four, nothing else)

- `app/static/billing-desk.js` (the desk of `#/billing`), `app/static/billing-desk.css`, `app/static/index.html` (two new
  containers), `tests/browser_billing.py` (a THIRD journey appended; the two existing journeys stay byte-identical).
- Test files of the targeted runs (unchanged): `tests/test_billing.py`, `tests/test_billing_invoicing.py`,
  `tests/test_billing_balance.py`, `tests/test_body_identifier_inventory.py`.

## 2. Hard constraints taken from the two existing journeys (read them: tests/browser_billing.py)

The existing journeys assert EXACT lists of buttons and use label lookups that match a SUBSTRING, case-insensitively:

- `desk.get_by_role("button")` must equal `["Đăng ký"]` while the tenant has no subscription, and must count 0 for a viewer.
- `card(page).get_by_role("button")` (the article inside `#billing-subscription`) must equal exactly
  `["Cấp việc", "Đổi gói", "Hủy thuê bao"]` for a decider with an active subscription, and `["Cấp việc"]` for an editor.
  => Every NEW control lives OUTSIDE the subscription card, in the two new containers, and is rendered only when the tenant
     has a subscription; a viewer gets no button and no form there; an editor gets neither section.
- `form.get_by_label("Gói")` on the subscribe form `.billing-new` must match ONE field: the label of the trial input must not
  contain the word «gói» in any case («Số ngày dùng thử (0 đến 30)» is fine).
- No new button name may contain «Đăng ký», «Cấp việc», «Đổi gói», «Hủy thuê bao», «Phát hành», «Vô hiệu», «Thêm tỷ lệ thuế».
- `#billing-invoices form` and `#billing-invoices button` must count 0 for a viewer.
- The page is audited as a whole (`#billing-desk`) at 1440, 820 and 390 px, light and dark, reduced motion: no horizontal
  overflow, contrast passes. Grid tracks need `minmax(0,1fr)`; long text needs `overflow-wrap:anywhere`.
- Keep `from browser_c3_content_gate import client, local_api` and the whole decorator line of a journey
  (`@pytest.mark.parametrize("api", ["sqlite"], indirect=True)`).
- A journey appended to the file keeps its own names: screenshot stages start with `balance-`, the observation file is
  `browser-observations-balance.json`.

## 3. The page (app/static)

a) Subscribe form (`.billing-new`): one more field, a number input «Số ngày dùng thử (0 đến 30)», min 0, max 30, step 1,
   default 0, sent as `trial_days` with the plan. Existing lookups on this form keep working.
b) Subscription card: when the subscription carries `trial_end`, one line «Dùng thử: đến <moment>» (the day-first `moment()`
   of the invoice section); while the current period is the trial (period 1 and its end equals `trial_end`) the line adds
   «kỳ dùng thử: không có hóa đơn». No new button on the card.
c) Container `#billing-preview` after `#billing-subscription`: section «Xem trước khi đổi gói» (h3 `billing-preview-title`),
   only for `admin`/`owner` with an active subscription; a form `.billing-preview` with a select «Gói cần tính» (the plans
   that are neither the plan in force nor the one waiting) and the button «Tính xem trước». On submit: POST
   `/subscription/change/preview` with `{plan_code, version}` (the version this page read); the answer is drawn, the page is
   NOT read again (nothing was written): «Phần thời gian còn lại của kỳ hiện tại: <money>» (with «kỳ dùng thử không tính
   tiền» when the line is 0 and `in_trial`), «Mỗi kỳ kế: <money>», «Tổng của kỳ tới: <money>», «Có hiệu lực từ: <moment>»,
   then the server's `note` word for word. A negative amount is written with a leading minus and the words «tiền trả lại», a
   positive one «trả thêm». The notice (`#billing-notice`) says «Đã tính xem trước: không ghi gì». Focus returns to the
   button. Refusals: 409 → the page is read again first (the subscription moved on or is cancelled); any other refusal keeps
   the chosen plan and shows the message.
d) Container `#billing-credits` after `#billing-invoices`: section «Tín dụng» (h3 `billing-credits-title`) for the roles
   that read the invoice section (`viewer`, `admin`, `owner`); hidden for an editor. It reads `GET /credits` with the page
   (a failure is told inside the section, as the invoice section does). Content: «Số dư tín dụng: <money> · Đã hết hạn:
   <money>»; «Hóa đơn mở (n)»: one line per open invoice «Hóa đơn số N · tổng cộng <money> · đã dùng tín dụng <money> · còn
   phải trả <money>»; «Sổ tín dụng (n)», newest first: «Cấp · <money>» + «hết hạn <moment>» when it has an expiry + the note
   + «lúc <moment> bởi <who>»; «Dùng · <money> · cho hóa đơn số N» (the number from the open invoices; the id when the
   invoice is not among them); «Hết hạn · <money> · của lần cấp <first 8 of the id>».
   For a decider the form `.billing-credit` «Ghi một dòng tín dụng»: select «Loại» (Cấp / Dùng / Hết hạn), number «Số tiền
   (đơn vị tiền nhỏ)» (> 0), and the fields of the chosen kind only: «Cấp» → «Hết hạn sau (giờ máy của bạn)» (datetime-local,
   optional, sent as an instant with the zone of the browser, as the tax rate does) and «Ghi chú»; «Dùng» → «Hóa đơn» (the open
   invoices that still owe something, in number order) and «Ghi chú»; «Hết hạn» → «Lần cấp» (the grants of the ledger with
   what each still carries: amount less the expires written against it; only those with something left) and «Ghi chú». Fields
   of another kind are removed from the tab order and not required (the form helper sets `required` on every field: unset it
   for a conditional field). Button «Ghi tín dụng». The request key follows the rule of the tax rate: one key per content, a
   new key when the content changes (`crypto.randomUUID()`). POST `/credits`; on success the page is read again, the notice
   says «Đã ghi tín dụng: <Loại> <money>…» and the focus returns to the button «Ghi tín dụng»; a 409 reads the page again
   first (the server's Vietnamese reason is shown); any other refusal keeps what was typed.
e) Invoice section: an issued invoice whose `credited_minor` is above 0 (read from `GET /credits`) offers no «Vô hiệu» form;
   it says «Hóa đơn này đã dùng tín dụng nên không vô hiệu được.».
f) Everything written with `textContent`; the new state is reset in `scope()` like the other state; comments in the style of
   the file.

## 4. The third journey (appended to tests/browser_billing.py)

Clock of the journey: 2026-01-05 09:00 UTC; the browser runs in UTC. Plans: starter 199000, team 799000, scale 2990000
(minor units; `money()` writes 799000 as «7.990,00»). Expected amounts are computed by the page's formula in the test (the
hand numbers below only cross-check them).

1. The owner opens the desk: no subscription, the only button is «Đăng ký», the two new containers are not shown.
2. Subscribe to Team from the keyboard with 7 trial days: the card says «Dùng thử: đến 12/01/2026 09:00» and the trial
   sentence; the invoice section has no invoice (the API answers `[]` for `/invoices`). Audit «balance-trial».
3. Preview Scale during the trial: «kỳ dùng thử không tính tiền», remaining 0, «Mỗi kỳ kế: 21.910,00», total 21.910,00,
   effective from 12/01/2026 09:00, the server's note; the notice says nothing was written; `/subscription` still has no
   waiting plan. Timing step `preview_to_lines_ms`. Audit «balance-preview-trial».
4. The clock passes the trial (`clock.forward(8)`); a grant brings the periods to the clock: period 2 opens on Team with
   draft invoice 1. Preview Scale: remaining 2117967 («21.179,67»), next 2191000, total 4308967 («43.089,67»). Preview
   Starter: remaining −580000, next −600000, total −1180000, «tiền trả lại».
5. Issue invoice 1. `clock.forward(31)`, a grant opens period 3 with draft invoice 2; issue invoice 2. Two open invoices.
6. Grant 1.000.000 with the note «Quà tặng của sandbox»: balance «10.000,00», the ledger lists the grant. Timing step
   `credit_to_ledger_ms`. Audit «balance-credited».
7. «Dùng» 600.000 on invoice 2 → refused «Cấp tín dụng cho các hóa đơn mở trước đó trước» (409: the page is read again).
   «Dùng» 600.000 on invoice 1 → credited 6.000,00, due 1.990,00; balance 4.000,00.
   «Dùng» 500.000 on invoice 1 → refused «Tín dụng không vượt số tiền của hóa đơn».
   «Dùng» 199.000 on invoice 1 → invoice 1 fully credited; balance 2.010,00.
8. A second page of the owner, opened after the grant, chooses «Hết hạn» 1.000.000 of the grant. The first page expires
   50.000 («Đã hết hạn: 500,00», balance 1.510,00). The second page submits: refused «Số hết hạn không vượt phần còn lại của
   lần cấp» (409), the page is read again.
9. Invoice 1 offers no «Vô hiệu» and says why; the API refuses the void with 409.
10. The editor has neither new section (API: `GET /credits` 200, `POST /credits` 404, the preview 404). The viewer reads
    balance, open invoices and the ledger and is offered no button and no form. Audit «balance-read».
11. A client contact: `GET /credits`, `POST /credits` and the preview answer 404.
12. After the journey the API holds: `trial_end` = 2026-01-12T09:00:00Z, three periods, four credit entries
    (grant 1000000, use 600000, use 199000, expire 50000), balance 151000, expired 50000.
Every step by keyboard (`press("Enter")`), each action's focus checked, every stage audited at three widths in light and
dark as the second journey does (`audit`).

## 5. Proofs before the lock (on the clone `$W/tmp/r120-clone`)

- RED: the new journey alone against the OLD page must fail (log of its own: `$W/tmp/r120-w0/logs/AD-59f-journey-red.log`).
- GREEN: the three journeys together with the new page (each attempt its own log label):
  `env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs tests/browser_billing.py`
  with `AMC_BILLING_SCREENSHOTS` pointing to a folder under `$W/tmp/`.
- The four unit test files on SQLite: expect 20 passed, 21 skipped.
- `"$PY" -m ruff check tests/browser_billing.py` clean.
