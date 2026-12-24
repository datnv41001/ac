# AD-59 part two — design brief for run 119 (16/12/2026)

Sandbox only. No real money, no customer, no price. Everything here is a reversible technical decision of the automation
(archive part B decision row 566: proration is a preview only, the rule «a plan change takes effect from the next period» stays).
Three pieces: (A) the proration preview, (B) the trial, (C) credits.

## 0. Text of the sheet amendment (Vietnamese, committed BEFORE any code; fields 8, 9 and 11 of the sheet of AD-59)

FIELD 8 (append): « Bổ sung ở lượt 119 ({TIME} ngày 16/12/2026), trước khi viết mã, cho phần hai: `POST /subscription/change/preview` nhận `plan_code` và `version` như yêu cầu đổi gói và trả `lines` (dòng «phần thời gian còn lại của kỳ hiện tại»: thời gian còn lại trên thời gian của kỳ nhân chênh lệch giá giả định, làm tròn nửa lên ở dòng, âm là tiền trả lại và dương là tiền trả thêm; dòng «mỗi kỳ kế»: chênh lệch giá của cả kỳ), `total_minor`, `effective_from` (lúc kết thúc kỳ hiện tại), `in_trial` (kỳ hiện tại là kỳ dùng thử thì dòng đầu bằng 0) và `note` nói rõ đây chỉ là phép tính và gói mới có hiệu lực từ kỳ kế tiếp; từ chối như yêu cầu đổi gói (gói không có 404, thuê bao đã hủy hoặc đã kết thúc 409, `version` cũ 409, gói đang dùng hoặc đang chờ 422); không khóa, không ghi, không sự kiện audit. Dùng thử: `trial_days` của `POST /subscription` (0 đến 30, mặc định 0); kỳ 1 là kỳ dùng thử dài `trial_days` ngày, cấp việc được trong hạn mức của gói và không có hóa đơn; `GET /subscription` trả thêm `trial_end`; gửi lại yêu cầu đăng ký trả thuê bao như đang có. Tín dụng: `POST /credits` nhận `kind` (`grant` cấp, `use` dùng, `expire` hết hạn), `amount_minor` (số nguyên dương), `invoice_id` (bắt buộc với `use`: hóa đơn `open` của tenant), `credit_id` (bắt buộc với `expire`: một dòng `grant` của tenant), `expires_at` (chỉ với `grant`), `note` và `request_key`; gửi lại cùng khóa cùng nội dung trả 200 và không ghi lần hai, cùng khóa khác nội dung 409; `use` chỉ nhận khi mọi hóa đơn mở có số nhỏ hơn đã được tín dụng đủ và tổng tín dụng của hóa đơn không vượt `total_minor`; số dư (tổng `grant` chưa hết hạn trừ `use` và `expire`) không bao giờ âm; vi phạm trả 409; hóa đơn đã dùng tín dụng không vô hiệu được (409); `GET /credits` trả sổ (mới nhất trước), `balance_minor`, `expired_minor` và các hóa đơn mở theo số với `credited_minor` và `due_minor`. »
Known limit to write into field 15 and the decision row (honest): the check «an invoice that carries credit is not voided» sits in the route
`void_invoice` and locks no row; on PostgreSQL a `use` and a `void` of the same invoice running at the same instant could both pass it.
A rule at the database level (replacing `amc_acl.invoice_void`) belongs to part three, when payments touch the same rows.

FIELD 9 (append, at most 330 characters so that the progress note of the records fits the cap of 500 of review 12): « Bổ sung ở lượt 119: `003_balance.sql` thêm cột `trial_end` vào `subscriptions` (ghi một lần lúc đăng ký), tạo `billing_credits` (chỉ thêm, ghi qua hàm `SECURITY DEFINER` giữ khóa của tenant) và giữ `trial_end` cố định ở `subscription_step`; dòng thanh toán lên `[1, 2, 3]`; trigger SQLite vào `GUARDS`. »

FIELD 11 (append, at most 290 characters): « Bổ sung ở lượt 119: tệp mới `tests/test_billing_balance.py` (phép toán thuần với số tay, xem trước, dùng thử, tín dụng; SQLite và nhánh lab), chạy kèm `tests/test_billing.py`, `tests/test_billing_invoicing.py`, `tests/test_body_identifier_inventory.py`; cổng khởi động đòi `[1, 2, 3]`. »

## A. The proration preview — `POST /api/tenants/{tenant_id}/billing/subscription/change/preview`

- Body = the body of the plan change (`plan_code`, `version`; the `Change` model of `app/billing.py`). Admin or owner (`staff(db, user, tenant_id, "admin")`).
- NOTHING is written: no row lock, no `settle()`, no audit event. The period in force comes from `window()` on the last written period (pure).
- Refusals mirror `change_plan`: unknown plan 404 «Resource not found»; a subscription that is not active (or nothing in force) 409; another `version` 409; the plan in force or already waiting 422.
- Pure function in the new module `app/billing_balance.py`:
  `prorated(price_from, price_to, remaining, length) -> int`: `(remaining / length) * (price_to - price_from)` in integer arithmetic,
  rounded half up on the line and away from zero for a negative difference: `q = (abs(diff) * rem * 2 + len) // (2 * len)` with rem and len in
  microseconds of the two timedeltas; `remaining` is clamped to `0..length`.
- Answer: `{"now": iso, "period": n, "plan_from": code, "plan_to": code, "period_days": d, "remaining_seconds": int,
  "effective_from": iso (the end of the period in force), "in_trial": bool, "priced": bool,
  "lines": [{"kind": "remaining", "amount_minor": prorated or 0 in a trial period}, {"kind": "next_period", "amount_minor": price_to - price_from}],
  "total_minor": sum of the lines, "written": false, "applies": "next_period",
  "note": "Chỉ là phép tính xem trước: không đổi thuê bao, không ghi gì; theo quy tắc hiện hành gói mới có hiệu lực từ kỳ kế tiếp."}`
  In a trial period both lines are still returned; the `remaining` line is 0 and `priced` is false (nothing is invoiced for a trial).
- Hand numbers for the tests (prices of the catalogue: starter 199000, team 799000, scale 2990000; 30-day periods):
  starter -> team with 10 days left: 600000 * 10/30 = 200000; with 7 days left: 140000; whole period: 600000; nothing left: 0.
  team -> starter with 10 days left: -200000. Rounding: prorated(0, 100, 1 day, 8 days) = 13 (12.5 up); prorated(100, 0, 1 day, 8 days) = -13.

## B. The trial

- `Subscribe` gains `trial_days: int = Field(default=0, ge=0, le=30)`.
- `subscribe()`: when `trial_days > 0`, period 1 ends at `now + timedelta(days=trial_days)` and the subscription row carries
  `trial_end = that moment`; otherwise `trial_end` is None and period 1 is one plan period as today.
- `view()` returns `"trial_end"` (ISO or None). A request sent again returns the subscription as it is (today's rule: same plan,
  active, version 1, no waiting plan).
- Work is granted in the trial period under the plan's limit (no change needed in `grant_work`).
- No invoice for the trial period: `open_missing_drafts()` in `app/billing_invoicing.py` skips the period whose end equals the
  subscription's `trial_end` (compare as aware UTC datetimes through `zone()`).
- Database: `ALTER TABLE public.subscriptions ADD COLUMN trial_end timestamptz;` plus
  `CHECK (trial_end IS NULL OR trial_end > created_at)`; the column is never updated (the column grant already lists the updatable
  columns); `CREATE OR REPLACE FUNCTION amc_acl.subscription_step()` = the body of 001 with one more fixed column
  (`OR NEW.trial_end IS DISTINCT FROM OLD.trial_end`). The file `001_subscription.sql` itself is not edited.

## C. Credits — an append-only ledger of the tenant

- Table `public.billing_credits`: id varchar(36) PK, tenant_id varchar(36) NOT NULL, kind varchar(8) NOT NULL
  CHECK IN ('grant','use','expire'), amount_minor integer NOT NULL CHECK (> 0), invoice_id varchar(36) NULL
  REFERENCES public.billing_invoices(id), credit_id varchar(36) NULL REFERENCES public.billing_credits(id), note varchar(160)
  NOT NULL DEFAULT '', expires_at timestamptz NULL, request_key varchar(96) NOT NULL, request_digest varchar(64) NOT NULL,
  created_by varchar(36) NOT NULL REFERENCES public.users(id), created_at timestamptz NOT NULL;
  UNIQUE (tenant_id, id); UNIQUE (tenant_id, request_key); CHECK of the shape per kind:
  grant: invoice_id NULL, credit_id NULL; use: invoice_id NOT NULL, credit_id NULL, expires_at NULL;
  expire: invoice_id NULL, credit_id NOT NULL, expires_at NULL.
- RLS ENABLE and FORCE. amc_runtime: SELECT only (read policy: staff of the tenant, like `billing_invoice_read`). The owner of
  the table writes through one function: policies `billing_credit_owner_read` (SELECT, true) and `billing_credit_owner_add`
  (INSERT, WITH CHECK (true)) TO CURRENT_USER — the pattern of `billing_tax_rates` in `002_invoicing.sql`.
- Trigger `amc_acl.billing_credit_fixed()` BEFORE UPDATE OR DELETE -> 55000 (append-only).
- Trigger `amc_acl.billing_credit_first()` BEFORE INSERT: an `invoice_id` or `credit_id` that belongs to another tenant -> 42501.
- Function `amc_acl.credit_add(p_tenant varchar, p_kind varchar, p_amount integer, p_invoice varchar, p_credit varchar,
  p_expires timestamptz, p_key varchar, p_note varchar, p_actor varchar) RETURNS boolean`, SECURITY DEFINER, search_path=pg_catalog:
  1. `amc_acl.authenticated_actor()`, `p_tenant = current_setting('amc.tenant_id',true)`, `p_actor = current_setting('amc.user_id',true)`,
     role IN ('admin','owner') else 42501 (as `billing_tax_rate_add`).
  2. Hold the tenant's writes one at a time until commit: the advisory lock of the tenant, as `invoice_open_draft` does in 002.
  3. Same request key in the tenant: same kind, amount, invoice, credit, expires, note -> RETURN false (nothing written);
     anything else -> RAISE 23505 'The request key was already used for other content'.
  4. grant: amount > 0; expires_at NULL or later than the clock.
  5. use: the invoice is `open` and of the tenant (else 55000 'credit_invoice_open'); every open invoice of the tenant with a
     smaller number has SUM(uses) = its total_minor (else 55000 'credit_order'); SUM(uses of this invoice) + amount <= total_minor
     (else 55000 'credit_invoice'); the balance below stays >= 0 after the amount (else 55000 'credit_balance').
  6. expire: the row is a `grant` of the tenant; amount <= grant.amount - SUM(expires of that grant) (else 55000 'credit_expire');
     the balance stays >= 0 (else 55000 'credit_balance').
  7. balance = SUM(amount of grants whose expires_at is NULL or > clock_timestamp()) - SUM(uses) - SUM(expires).
  8. INSERT with gen_random_uuid()::text and clock_timestamp(); RETURN true. GRANT EXECUTE TO amc_runtime; REVOKE FROM PUBLIC.
- Route `POST /credits` (admin or owner; 201 when written, 200 when the same request comes again): PostgreSQL arm calls the
  function; `except DBAPIError`: 23505 -> 409 (constraint `uq_billing_credits_request`: «Khoá yêu cầu đã được dùng, hãy gửi yêu cầu
  lần nữa»; otherwise «Khoá yêu cầu đã được dùng cho nội dung khác»); 55000 -> 409 with a Vietnamese text chosen by the marker at
  the start of the database message (`credit_invoice_open` -> «Tín dụng chỉ dùng cho hóa đơn đã phát hành», `credit_order` ->
  «Cấp tín dụng cho các hóa đơn mở trước đó trước», `credit_invoice` -> «Tín dụng không vượt số tiền của hóa đơn», `credit_balance` ->
  «Số dư tín dụng không đủ», `credit_expire` -> «Số hết hạn không vượt phần còn lại của lần cấp»); anything else is raised again.
  SQLite arm: the same checks in Python (no concurrency on SQLite; the unique constraint catches a key arriving twice at once).
  One audit event per written entry (`billing.credit_recorded`, kind, amount, invoice, credit).
- Route `GET /credits` (every reader of the tenant): `{"entries": [... newest first ...], "balance_minor": n, "expired_minor": n,
  "invoices": [{"invoice_id", "number", "total_minor", "credited_minor", "due_minor"} for the open invoices in number order]}`.
- SQLite guards in `GUARDS` of `app/billing_models.py`: append-only and the shape of a row (kind, positive amount, references of
  the same tenant).

## Files

- `migrations/billing/003_balance.sql` (ends with `INSERT INTO amc_acl.billing_versions VALUES (3);`).
- `migrations/billing_contract.py`: `[1, 2, 3]`; `tests/test_billing.py` keeps its gate test true (read lines 440-463).
- `app/billing_models.py`: `Subscription.trial_end`, `BillingCredit`, guards, `__all__`.
- `app/billing.py`: trial. `app/billing_invoicing.py`: skip the trial period. `app/billing_balance.py`: preview and credits.
- `app/main.py`: include the new router.
- `tests/test_billing_balance.py` (new) and the identifier inventory (`tests/test_body_identifier_inventory.py`).
