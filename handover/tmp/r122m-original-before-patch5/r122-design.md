# AD-59 part three — design brief for run 122 (16/12/2026)

Sandbox only. No real money, no customer, no network connection, no secret. Everything here is a reversible technical
decision of the automation. This run = sheet amendment, migration `004_payments.sql`, code, tests, ONE fingerprint before
the lab migrate, the lab arm. The page of part three, the mutation measurement and the fixed acceptance journey of part
three belong to LATER runs (nothing of them here).
Model to read first: `migrations/billing/003_balance.sql`, `app/billing_balance.py` (route `add_credit`: the PostgreSQL arm
calls a SECURITY DEFINER function and maps sqlstate + marker to a Vietnamese 409; the SQLite arm repeats the same checks in
Python), `tests/test_billing_balance.py` (helpers `staff`, `key`, `refused`, `audit_of`, fixture `lab`, `before_the_write`).

## 0. Text of the sheet amendment (Vietnamese, committed BEFORE any code; fields 8, 9 and 11 of the sheet of AD-59)

FIELD 8 (append): « Bổ sung ở lượt 122 ({TIME} ngày 16/12/2026), trước khi viết mã, cho phần ba. Cổng thanh toán: một giao diện `Gateway` trong `app/billing_payments.py` và đúng một cổng giả định `AssumedGateway` chạy trong tiến trình: trả lời tất định theo `simulated_outcome` của yêu cầu, không mở kết nối mạng, không bí mật; mã tham chiếu của lần thành công là hash của tenant, hóa đơn và khóa yêu cầu; sự kiện của nhà cung cấp chỉ vào qua bộ nhận webhook của `AD-56` (phần ba không sửa bộ nhận đó). Thanh toán: `POST /invoices/<invoice_id>/payments` nhận `amount_minor` (số nguyên dương, không vượt số còn phải trả của hóa đơn), `simulated_outcome` (`succeeded` hoặc `failed`), `request_key` và `note`; chỉ `admin`, `owner`; một dòng `pending` được ghi rồi quyết định trong cùng một giao dịch (thành công thì `succeeded`, thất bại thì `failed`); gửi lại cùng khóa cùng nội dung trả 200 và không ghi lần hai, cùng khóa khác nội dung 409; hóa đơn phải là hóa đơn `open` của tenant (nháp, đã vô hiệu hoặc đã trả đủ trả 409); `GET /payments` trả các lần thanh toán (mới nhất trước) kèm các yêu cầu hoàn tiền của lần đó. Hóa đơn `open` thành `paid` khi tín dụng đã dùng cộng các lần ghi thành công trừ các lần hoàn tiền đã ghi đủ `total_minor`; luật này ở cơ sở dữ liệu (trigger của hóa đơn chỉ nhận `open` sang `paid` khi đủ, `paid` về `open` khi một lần hoàn tiền được ghi làm thiếu); hóa đơn đã dùng tín dụng hoặc đã có lần thanh toán thành công không vô hiệu được — luật này chuyển xuống cơ sở dữ liệu (`invoice_void` giữ khóa tư vấn của tenant rồi từ chối). Nhắc nợ: `billing_dunning_policies` của tenant (ba khoảng ngày từ 1 đến 60, tăng dần, mặc định 3, 7, 14; `POST /dunning/policy` nhận `retry_days` và `expected_version`, 0 khi chưa có); một lần thanh toán thất bại đưa thuê bao đang dùng sang `past_due` ngay và mở lịch ba lần thử tính từ lần thất bại theo chính sách của tenant (`billing_dunning_attempts`); trong thời gian `past_due` việc vẫn được cấp; `POST /dunning/run` nhận `simulated_outcome` (câu trả lời của cổng giả định cho mọi lần đến hạn) và chạy các lần đến hạn theo đồng hồ của máy chủ: thành công thì ghi một lần thanh toán đủ số còn phải trả, hóa đơn `paid`, các lần còn lại dừng, thuê bao về `active`; thất bại thì ghi lần thử; hết lịch mà hóa đơn vẫn mở thì thuê bao `unpaid`: không cấp việc (403), không mở kỳ và hóa đơn mới, vẫn thanh toán được (thế thì về `active`) và hủy được; `GET /dunning` trả các lần thử và chính sách. Hoàn tiền: `POST /payments/<payment_id>/refunds` nhận `amount_minor`, `reason`, `request_key` (chỉ với lần `succeeded`); `POST /refunds/<refund_id>/decide` nhận `decision` (`approve` hoặc `reject`), `note`, `expected_version`; `POST /refunds/<refund_id>/record` nhận `reference`, `expected_version`; số tiền không vượt số đã ghi là thành công của lần thanh toán trừ các yêu cầu đã duyệt hoặc đã ghi (kiểm lúc xin và lúc duyệt); một lần hoàn tiền được ghi làm hóa đơn `paid` thiếu thì hóa đơn mở lại, không tự mở lịch nhắc nợ. Thêm trạng thái `past_due`, `unpaid` của thuê bao và `paid` của hóa đơn; `editor` không có thao tác nào, `viewer` đọc; mỗi thao tác ghi của nhân viên đúng một sự kiện audit. »

FIELD 9 (append, at most 330 characters so that the progress note of the records fits the cap of 500 of review 12): « Bổ sung ở lượt 122: `004_payments.sql` tạo `billing_payments`, `billing_refunds`, `billing_dunning_attempts`, `billing_dunning_policies` (RLS ENABLE và FORCE, `amc_runtime` chỉ đọc; ghi qua hàm `SECURITY DEFINER`: `payment_add`, `refund_add`, `refund_decide`, `refund_record`, `dunning_run`, `dunning_policy_set`), thêm `past_due`, `unpaid` cho thuê bao và `paid` cho hóa đơn; dòng thanh toán lên `[1, 2, 3, 4]`; trigger SQLite vào `GUARDS`. »

FIELD 11 (append, at most 290 characters): « Bổ sung ở lượt 122: tệp mới `tests/test_billing_payments.py` (cổng giả định, thanh toán, hoàn tiền, nhắc nợ, vai trò; SQLite và nhánh lab), chạy kèm ba tệp phép thử thanh toán đã có và tệp kiểm kê mã định danh; cổng khởi động đòi `[1, 2, 3, 4]`. »

## A. States and the one formula

- Subscription: `active`, `canceled`, `ended` (001) plus `past_due`, `unpaid` (004). Moves kept by `subscription_step()`:
  `active` -> `active` (same plan, or the waiting plan takes over), `canceled`, `past_due`;
  `past_due` -> `active`, `unpaid`, `canceled`; `unpaid` -> `active`, `canceled`; `canceled` -> `ended` (as today).
  Every other move is refused (42501); an ended subscription stays ended (55000). On a move to `past_due`, `active` or
  `unpaid` the plan in force and the waiting plan do not change (NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NOT
  DISTINCT FROM OLD.pending_plan, ended_at NULL); a move to `canceled` keeps the plan in force and clears the waiting plan,
  as today (NEW.pending_plan IS NULL). Version = old + 1 on every move.
  `past_due` = active with a debt: periods, draft invoices and grants continue. `unpaid` = frozen: no grant (403), no new
  period and no new draft; it pays again (-> `active`) or is cancelled.
- Invoice: `draft`, `open`, `void` (002) plus `paid` (004; new column `paid_at`). Moves kept by `billing_invoice_step()`:
  `draft` -> `open` (as today); `open` -> `paid` only when covered (below) >= total_minor; `open` -> `void` only when the
  invoice carries NO credit `use` and NO `succeeded` payment; `paid` -> `open` only when covered < total_minor (a recorded
  refund made it short) — nothing else moves on these three moves except status, version and paid_at.
- covered(invoice) = SUM(amount of credit rows `use` of the invoice)
  + SUM over its `succeeded` payments of (amount_minor - SUM(amount of its `recorded` refunds)).
  due = total_minor - covered. A payment never exceeds due; an invoice is `paid` exactly when covered >= total_minor.
- Rule moved to the database (promised by the design row of part two): `amc_acl.invoice_void` takes the tenant's advisory
  lock BEFORE reading the row and refuses with marker `invoice_void_covered` when the invoice has a credit `use` or a
  `succeeded` payment; the trigger keeps the same rule for a direct UPDATE. A void also stops the scheduled attempts of
  that invoice and reconciles the subscription (below).

## B. Tables of `migrations/billing/004_payments.sql` (ends with `INSERT INTO amc_acl.billing_versions VALUES (4);`)

All four: RLS ENABLE and FORCE; `REVOKE ALL ... FROM PUBLIC,amc_runtime; GRANT SELECT ... TO amc_runtime;` (no write grant
at all: every write goes through a SECURITY DEFINER function). Policies: `<name>_read` FOR SELECT TO amc_runtime USING
(actor AND tenant_id=current_setting('amc.tenant_id',true) AND member_role IN ('viewer','editor','admin','owner'));
`<name>_owner_read` FOR SELECT TO CURRENT_USER USING (true); `billing_payment_owner_add` FOR INSERT TO CURRENT_USER
WITH CHECK (tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());
`billing_payment_owner_change` FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true) (same three for refunds and
attempts and the policy: read / add / change). Index on (tenant_id, created_at) where there is a created_at.

1. `public.billing_payments`: id varchar(36) PK; tenant_id NOT NULL REFERENCES public.tenants(id); invoice_id NOT NULL
   REFERENCES public.billing_invoices(id); amount_minor integer NOT NULL CHECK (> 0); status varchar(9) NOT NULL
   CHECK IN ('pending','succeeded','failed'); simulated_outcome varchar(9) NOT NULL CHECK IN ('succeeded','failed');
   gateway varchar(16) NOT NULL CHECK (gateway = 'assumed'); reference varchar(80) NOT NULL DEFAULT ''; failure varchar(40)
   NOT NULL DEFAULT ''; note varchar(160) NOT NULL DEFAULT ''; request_key varchar(96) NOT NULL; request_digest varchar(64)
   NOT NULL CHECK (length(request_digest) = 64); created_by varchar(36) NOT NULL REFERENCES public.users(id);
   created_at timestamptz NOT NULL; decided_at timestamptz.
   `uq_billing_payments UNIQUE (tenant_id, id)`; `uq_billing_payments_request UNIQUE (tenant_id, request_key)`;
   `billing_payment_decided CHECK ((status = 'pending') = (decided_at IS NULL))`.
   Triggers: `billing_payment_first` BEFORE INSERT -> invoice of the same tenant else 42501 'A payment belongs to an
   invoice of its own tenant'; `billing_payment_step` BEFORE UPDATE -> everything fixed except status, reference, failure,
   decided_at, and only `pending` -> `succeeded` (reference <> '' AND failure = '') or `pending` -> `failed`
   (reference = '' AND failure <> ''); anything else 55000 'payment_state'; `billing_payment_fixed` BEFORE DELETE ->
   55000 'Payments are append-only'.
2. `public.billing_refunds`: id; tenant_id; payment_id NOT NULL REFERENCES public.billing_payments(id); amount_minor
   integer CHECK (> 0); status varchar(9) CHECK IN ('requested','approved','rejected','recorded'); reason varchar(200)
   NOT NULL CHECK (length(trim(reason)) > 0); version integer CHECK (> 0); request_key varchar(96); request_digest
   varchar(64) CHECK (length = 64); record_reference varchar(80) NOT NULL DEFAULT ''; created_by; created_at; decided_by
   varchar(36) REFERENCES public.users(id); decided_at; recorded_at.
   `uq_billing_refunds UNIQUE (tenant_id, id)`; `uq_billing_refunds_request UNIQUE (tenant_id, request_key)`;
   CHECK ((status = 'requested') = (decided_at IS NULL)); CHECK ((status = 'recorded') = (recorded_at IS NOT NULL)).
   Triggers: `billing_refund_first` (payment of the same tenant, 42501), `billing_refund_step` (fixed: everything except
   status, version, decided_by, decided_at, recorded_at, record_reference; only `requested` -> `approved` | `rejected`
   and `approved` -> `recorded`, else 55000 'refund_state'), `billing_refund_fixed` (DELETE -> 55000).
3. `public.billing_dunning_attempts`: id; tenant_id; invoice_id NOT NULL REFERENCES public.billing_invoices(id);
   payment_id NOT NULL REFERENCES public.billing_payments(id) (the failed payment that opened the schedule);
   attempt_no integer CHECK (BETWEEN 1 AND 3); scheduled_for timestamptz NOT NULL; state varchar(9) CHECK IN
   ('scheduled','done','stopped'); outcome varchar(7) NULL CHECK (outcome IN ('paid','failed')); created_at; decided_at.
   `uq_billing_dunning_attempts UNIQUE (tenant_id, id)`; `uq_billing_dunning_attempts_attempt UNIQUE (tenant_id,
   invoice_id, attempt_no)`; CHECK ((state = 'scheduled') = (decided_at IS NULL)); CHECK ((state = 'done') =
   (outcome IS NOT NULL)). Triggers: `billing_dunning_attempt_first` (invoice AND payment of the same tenant, 42501),
   `billing_dunning_attempt_step` (fixed: everything except state, outcome, decided_at; only `scheduled` -> `done` with an
   outcome or `scheduled` -> `stopped` without one, else 55000 'dunning_state'), `billing_dunning_attempt_fixed` (DELETE).
4. `public.billing_dunning_policies`: tenant_id varchar(36) PRIMARY KEY REFERENCES public.tenants(id); day_1, day_2, day_3
   integer CHECK (BETWEEN 1 AND 60); CHECK (day_1 < day_2 < day_3); version integer CHECK (> 0); updated_by varchar(36)
   NOT NULL REFERENCES public.users(id); updated_at timestamptz NOT NULL. Triggers: `billing_dunning_policy_step` BEFORE
   UPDATE (tenant_id fixed, version = old + 1, else 55000 'A policy is changed by its next version');
   `billing_dunning_policy_fixed` BEFORE DELETE (55000).
5. Altered tables: `ALTER TABLE public.subscriptions DROP CONSTRAINT subscriptions_status; ... ADD CONSTRAINT
   subscriptions_status CHECK (status IN ('active','canceled','ended','past_due','unpaid'));` and owner policies for the
   functions (the pattern 002 used on `subscription_periods`): `subscription_owner_read` FOR SELECT TO CURRENT_USER
   USING (true), `subscription_owner_change` FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true).
   `ALTER TABLE public.billing_invoices ADD COLUMN paid_at timestamptz, ADD CONSTRAINT billing_invoices_paid CHECK
   ((status = 'paid') = (paid_at IS NOT NULL));` drop and re-add `billing_invoices_status` with 'paid';
   `GRANT UPDATE (paid_at) ON public.billing_invoices TO amc_runtime;`.

## C. Functions (all `LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog`, guard first:
`amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true) OR p_actor IS
DISTINCT FROM current_setting('amc.user_id',true) OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner')` -> 42501;
then `PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));`; `REVOKE ALL ON FUNCTION ...
FROM PUBLIC; GRANT EXECUTE ON FUNCTION ... TO amc_runtime;`. A PL/pgSQL variable is never named like a column.)

- `amc_acl.billing_covered(p_tenant varchar, p_invoice varchar) RETURNS integer` — the formula of section A. Plain helper
  (not DEFINER), `REVOKE ALL ... FROM PUBLIC,amc_runtime` (used inside the functions only).
- `amc_acl.billing_reconcile(p_tenant varchar) RETURNS void` — two UPDATEs on public.subscriptions:
  (1) `past_due` -> `unpaid` when an OPEN invoice of the tenant carries attempts and none of them is `scheduled`;
  (2) `past_due` or `unpaid` -> `active` when NO open invoice of the tenant carries an attempt.
  Not granted to amc_runtime.
- `amc_acl.payment_add(p_tenant varchar, p_invoice varchar, p_amount integer, p_outcome varchar, p_reference varchar,
  p_failure varchar, p_key varchar, p_note varchar, p_now timestamptz, p_actor varchar) RETURNS boolean` (true = written):
  shape (outcome in set, amount > 0, note <= 160, `succeeded` = reference <> '' AND failure = '', `failed` = reference =
  '' AND failure <> '') else 42501 'A payment carries the answer of the gateway'; same request key in the tenant: same
  invoice, amount, outcome, note -> RETURN false, else 23505 'The request key was already used for other content';
  invoice of the tenant (else 42501 'The invoice is not part of this tenant'), `paid` -> 55000 'payment_paid', not `open`
  -> 55000 'payment_invoice_open'; amount > due -> 55000 'payment_amount'; INSERT the row `pending` (id
  gen_random_uuid()::text, created_by p_actor, created_at p_now, digest = sha256 of invoice:amount:outcome:note, built
  the way `credit_add` builds its digest); `succeeded`: row -> `succeeded` (reference, decided_at p_now); covered >= total
  -> invoice `paid` (version + 1, paid_at p_now) and its `scheduled` attempts -> `stopped`; `billing_reconcile`.
  `failed`: row -> `failed` (failure, decided_at p_now); when the invoice has NO `scheduled` attempt: read the policy of
  the tenant (its row, else 3, 7, 14) and INSERT attempts 1, 2, 3 with scheduled_for = p_now + day_n (created_at p_now);
  subscription `active` -> `past_due` (version + 1). RETURN true.
- `amc_acl.refund_add(p_tenant, p_payment, p_amount, p_reason, p_key, p_now, p_actor) RETURNS boolean`: shape (amount > 0,
  reason trimmed non-empty, <= 200); replay rule (content payment:amount:reason); payment of the tenant (else 42501 'The
  payment is not part of this tenant'), not `succeeded` -> 55000 'refund_payment'; amount > payment.amount - SUM(refunds
  of it in `approved` or `recorded`) -> 55000 'refund_amount'; INSERT `requested`, version 1. RETURN true.
- `amc_acl.refund_decide(p_tenant, p_refund, p_decision, p_note, p_version, p_now, p_actor) RETURNS boolean`: decision in
  ('approve','reject'), note <= 160 (42501); refund of the tenant (42501); version (55000 'refund_version'); status must be
  `requested` (55000 'refund_state'); `approve`: SUM(other refunds of the payment in `approved` or `recorded`) + amount <=
  payment.amount (else 55000 'refund_amount'); UPDATE status, decided_by p_actor, decided_at p_now, version + 1. RETURN true.
- `amc_acl.refund_record(p_tenant, p_refund, p_reference, p_version, p_now, p_actor) RETURNS boolean`: reference non-empty
  <= 80 (42501); tenant; version; status must be `approved` (55000 'refund_state'); UPDATE `recorded`, recorded_at p_now,
  record_reference, version + 1; when the invoice of the payment is `paid` and covered < total: invoice -> `open`
  (version + 1, paid_at NULL). No reconcile, no schedule. RETURN true.
- `amc_acl.dunning_policy_set(p_tenant, p_day1, p_day2, p_day3, p_version, p_now, p_actor) RETURNS boolean` (true =
  created): days valid (42501 'Three growing spaces of days, each from 1 to 60'); row exists: version must match (55000
  'policy_version'), UPDATE days, version + 1, updated_by, updated_at -> false; no row: p_version must be 0 (55000
  'policy_version'), INSERT version 1 -> true.
- `amc_acl.dunning_run(p_tenant, p_now, p_outcome, p_reference, p_failure, p_actor) RETURNS integer` (attempts run):
  answer shape as `payment_add` (42501); FOR each attempt of the tenant with state 'scheduled' AND scheduled_for <= p_now
  ORDER BY scheduled_for, invoice_id, attempt_no (FOR UPDATE): invoice not 'open' -> attempt 'stopped' (decided_at p_now);
  `succeeded` -> INSERT a payment (status 'succeeded', simulated_outcome 'succeeded', gateway 'assumed', amount = due,
  reference p_reference || ':' || attempt_no, note 'dunning', request_key 'dunning:' || attempt id, digest of 64 zeros,
  created_by p_actor, created_at p_now, decided_at p_now), attempt 'done' / 'paid'; covered >= total -> invoice 'paid'
  (paid_at p_now), its other 'scheduled' attempts -> 'stopped', reconcile; counts + 1. `failed` -> attempt 'done' /
  'failed'; counts + 1. After the loop `billing_reconcile` (the exhausted schedule makes the subscription 'unpaid').
- Replaced with CREATE OR REPLACE (never DROP: the triggers of 001 and 002 keep their functions): `amc_acl.subscription_step()`
  (section A), `amc_acl.billing_invoice_step()` (section A: markers 'invoice_void_covered', 'invoice_uncovered',
  'invoice_covered', all 55000; the draft branch and the tax snapshot stay as they are), `amc_acl.invoice_void(...)` (the
  advisory lock first; the marker 'invoice_void_covered'; stops the scheduled attempts; reconcile).

## D. Python

- `app/billing_payments.py` (new): `Charge` and `Answer` (frozen dataclasses), `class Gateway(Protocol)` with
  `charge(self, charge: Charge) -> Answer`, `class AssumedGateway` (the ONE gateway in process: `seed =
  sha256(f"{tenant_id}:{invoice_id}:{request_key}").hexdigest()[:16]`; `succeeded` -> Answer('succeeded',
  f"assumed-{seed}", ''), otherwise Answer('failed', '', 'declined')), `GATEWAY = AssumedGateway()` (looked up through the
  module attribute at call time so a test can swap it). The module imports nothing that opens a connection.
  `REFUSALS` maps the markers of section C to Vietnamese texts: payment_invoice_open «Chỉ hóa đơn đã phát hành mới được
  thanh toán», payment_paid «Hóa đơn đã được trả đủ», payment_amount «Số tiền không vượt số còn phải trả của hóa đơn»,
  refund_payment «Chỉ hoàn tiền cho lần thanh toán thành công», refund_amount «Số hoàn tiền không vượt số đã ghi là thành
  công của lần thanh toán», refund_version «Yêu cầu hoàn tiền đã thay đổi từ lúc được đọc», refund_state «Yêu cầu hoàn tiền
  không còn ở trạng thái này», policy_version «Chính sách nhắc nợ đã thay đổi từ lúc được đọc», invoice_void_covered
  «Hóa đơn đã dùng tín dụng hoặc đã có lần thanh toán thành công nên không vô hiệu được». Same-key texts as the credits:
  «Khoá yêu cầu đã được dùng cho nội dung khác» (23505 from the function) and «Khoá yêu cầu đã được dùng, hãy gửi yêu cầu
  lần nữa» (23505 whose constraint name contains "request"). 23505 / 55000 with a known marker -> 409 after `db.rollback()`;
  anything else is raised again (one `except DBAPIError` per route).
  SQLite arm: the same checks and bookkeeping in Python (`covered_of(db, tenant_id, invoice_id)`, `reconcile(db, tenant_id,
  now)`, ...), the unique constraint catching a key arriving twice at once (IntegrityError -> the same 409).
- `app/billing.py`: `window()` returns None for `ended` and `unpaid` at its very top (before the in-force check, so
  `entitlement()` reads `none` for an unpaid subscription even inside its last period), and derives new periods for
  `active` and `past_due`;
  `settle()` returns None for `unpaid` before closing anything (nothing moves while unpaid); `grant_work` refuses with
  403 «Th thuê bao chưa thanh toán nên không cấp việc» when the status is `unpaid` (after the replay check, before
  `held is None`); `change_plan` refuses `past_due` / `unpaid` with 409 «Th thuê bao đang nợ hoặc chưa thanh toán nên không
  đổi gói» (before the existing checks); `cancel` accepts `active`, `past_due` and `unpaid` (the audit detail `ends_at` is
  the end of the last written period when nothing is in force). English messages of the other branches stay as they are.
- `app/billing_invoicing.py`: `invoice_view` gains `"paid_at"`; `void_invoice` refuses before any write, on both arms,
  when the invoice has a `succeeded` payment (409 «Hóa đơn đã có lần thanh toán thành công nên không vô hiệu được», next
  to the existing credit check and its message); the 55000 branch maps the marker 'invoice_void_covered' to the
  REFUSALS text; the SQLite arm stops the scheduled attempts of the invoice and reconciles after the void.
- `app/billing_balance.py`: `due_minor` of `GET /credits` also subtracts the covered amount of section A.
- `app/billing_models.py`: `Subscription.status` comment, `BillingInvoice.paid_at`, `BillingPayment`, `BillingRefund`,
  `BillingDunningAttempt`, `BillingDunningPolicy`, `__all__`; `GUARDS`: the two existing guards `subscription_step` and
  `billing_invoice_step` learn the new moves and the covered rule; new guards for the four tables mirroring section B
  (`_first`, `_step`, `_fixed`; the policy: `_step`, `_fixed`).
- `migrations/billing_contract.py`: docstring and `[1, 2, 3, 4]`.
- `migrations/apply.py`: register 004 next to 003 — apply `billing/004_payments.sql` when the version table reads
  `[(1,), (2,), (3,)]`, and refuse unless it reads `[(1,), (2,), (3,), (4,)]`.
- `app/main.py`: include `billing_payments` router (same prefix `/api/tenants/{tenant_id}/billing`, tags ["Billing"]).
- `tests/test_billing.py` line ~444: the statements of the gate test become version 5 where version = 1 and VALUES (6).
- `tests/test_body_identifier_inventory.py`: NO new entry (no body of part three carries an identifier field: the invoice,
  the payment and the refund are path parameters); the test must stay green and runs with the targeted files.

## E. Routes (admin or owner write; `staff(db, user, tenant_id)` reads for every reader of the tenant, as `/credits`)

- `POST /invoices/{invoice_id}/payments` body `Payment` {amount_minor: int > 0, simulated_outcome: Literal["succeeded",
  "failed"], request_key: str (1..96), note: str = "" (<= 160)} -> 201 written / 200 same request again:
  `{"payment": view, "invoice_status": ..., "due_minor": ..., "subscription_status": ...}`; one audit event
  `billing.payment_recorded` (payment_id, invoice_id, amount_minor, outcome, subscription_status) when written.
- `GET /payments` -> `{"payments": [payment view, newest first]}`; payment view = id, invoice_id, amount_minor, status,
  simulated_outcome, gateway, reference, failure, note, created_by, created_at, decided_at, `refunds` [refund views].
- `POST /payments/{payment_id}/refunds` body `Refund` {amount_minor > 0, reason (1..200), request_key} -> 201 / 200;
  audit `billing.refund_requested`.
- `POST /refunds/{refund_id}/decide` body `Decision` {decision: Literal["approve", "reject"], note: str = "", expected_version:
  int} -> 200; audit `billing.refund_decided`.
- `POST /refunds/{refund_id}/record` body `Record` {reference (1..80), expected_version} -> 200 (adds `invoice_status`);
  audit `billing.refund_recorded`.
- `POST /dunning/run` body `Run` {simulated_outcome: Literal["succeeded", "failed"]} -> 200 `{"ran": n, "attempts":
  [attempt views], "subscription_status": ...}`; audit `billing.dunning_run` (ran) ONLY when ran >= 1.
- `GET /dunning` -> `{"attempts": [attempt view: id, invoice_id, payment_id, attempt_no, scheduled_for, state, outcome,
  created_at, decided_at] in schedule order, "policy": {"retry_days": [d1, d2, d3], "version": v}}`.
- `POST /dunning/policy` body `Policy` {retry_days: list[int]] of exactly three, expected_version: int >= 0} -> 201 created /
  200 changed `{"retry_days": [...], "version": ...}`; 422 «Ba khoảng ngày từ 1 đến 60, tăng dần» for a bad triple; audit
  `billing.dunning_policy_set`.
- Refusals: 404 «Resource not found» (other tenant's invoice / payment / refund; client contacts), 403 below the role,
  422 by the models, 409 by `REFUSALS`. Every write commits only after its audit row (the view is read in the transaction
  that holds the actor's proof, as the other routes do).

## F. Tests — `tests/test_billing_payments.py` (new; `api` fixture = both arms; `lab` = PostgreSQL only)

Hand numbers: starter plan 199000 a period, 20 grants a period, 30 days; no tax rate -> total 199000; START =
2026-01-05 09:00 UTC. A helper opens a subscription, settles, issues the draft (-> one `open` invoice of 199000).
1. the assumed gateway answers from the request alone (same request -> same answer; other key -> other reference), and
   the source of `app/billing_payments.py` imports nothing that opens a connection (no socket, http, urllib, requests).
2. a payment that succeeds pays the invoice (`paid`, `paid_at`), one audit event, subscription `active`.
3. two payments reach the total (100000 then 99000); a third is refused above what is due (409, nothing written).
4. the same request key writes once (200, same row, no second audit event); other content 409 — payments and refunds.
5. a failed payment makes the subscription `past_due` at once, work is still granted, three attempts at +3, +7, +14 days
   (`GET /dunning`, policy default 3, 7, 14).
6. the run does nothing before the first due time; `failed` at +3 and +7 keeps `past_due`; `failed` at +14 makes the
   subscription `unpaid`: grant 403, no new period after the period ends, `change_plan` 409, one audit event per run
   that ran something and none for a run that ran nothing.
7. a retry that succeeds at +3 pays the invoice (a payment of the due amount is recorded), the other attempts stop, the
   subscription is `active` again.
8. an `unpaid` subscription pays again through `POST /invoices/{id}/payments` (-> `active`) and can be cancelled.
9. the policy of the tenant decides the schedule (201 with expected_version 0 -> [1, 2, 5]; the next failure is scheduled
   at +1, +2, +5; an open schedule does not move; stale version 409; a bad triple 422).
10. a refund never exceeds what was recorded as success (above at request 409; two requests approved together exceed ->
    409 at the decide; stale version 409; a rejected request is not recorded 409; a request on a failed payment 409).
11. a recorded refund reopens the invoice it leaves short (50000 of 199000 -> `open`, `paid_at` None; subscription stays
    `active`; no attempt exists).
12. only staff of this tenant: `viewer` reads and gets 403 on every write; `editor` reads (as `/credits`) and gets 403 on
    every write; another tenant's admin and a client contact get 404; every staff write leaves exactly one audit event.
13. a void of an invoice that was paid is refused before any write (409); an invoice with only failed payments is voided
    and its schedule stops, the subscription is `active` again.
Lab only (`lab`): 14. raw SQL as amc_runtime: a direct INSERT, UPDATE and DELETE on each of the four tables -> 42501;
    the functions refuse a viewer session (42501); a direct UPDATE of an open invoice to `paid` without coverage ->
    55000 'invoice_uncovered'; a direct UPDATE of an active subscription to `unpaid` -> 42501; `amc_acl.invoice_void` on
    an invoice with a credit `use` -> 55000 'invoice_void_covered' (the rule now lives in the database), on an invoice
    with a succeeded payment -> the same marker. 15. a payment that lost the race for its request key is refused and
    records nothing (hook `SELECT amc_acl.payment_add(`, rival through raw psycopg with `%s` placeholders). 16. a failure
    of another kind (08006) is not turned into a refusal (500, nothing written). 17. the gate: the edited test of
    `tests/test_billing.py` stays true on `[1, 2, 3, 4]`.

## G. Files of the item

- `migrations/billing/004_payments.sql` (new), `migrations/billing_contract.py`, `migrations/apply.py`
- `app/billing_models.py`, `app/billing.py`, `app/billing_invoicing.py`, `app/billing_balance.py`,
  `app/billing_payments.py` (new), `app/main.py`
- `tests/test_billing_payments.py` (new), `tests/test_billing.py`
- (written under the lock, not by the code agent: `migrations/registry-runtime.lock.json`)

## I. Rows of archive part B of this run (Vietnamese; `{SHEET}` and `{ITEM}` are read from Git by the closing script)

Decision row (six cells: Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết):
- Việc quyết: «Thiết kế của phần ba AD-59, chốt khi phiếu được bổ sung trước mã ở `{SHEET}` và mã phần ba vào ở `{ITEM}`: một lần thanh toán giả định được ghi `pending` rồi quyết định trong cùng một giao dịch; một lần thất bại đưa thuê bao đang dùng sang `past_due` ngay (theo trường 10 của phiếu) và mở lịch ba lần thử theo chính sách của tenant (mặc định 3, 7, 14 ngày); `past_due` vẫn cấp việc; `unpaid` không cấp việc, không mở kỳ mới, nhưng thanh toán được và hủy được; luật «hóa đơn đủ số mới `paid`, thiếu thì mở lại» và «hóa đơn đã dùng tín dụng hoặc đã thanh toán thành công không vô hiệu được» ở mức cơ sở dữ liệu (trigger của hóa đơn và `invoice_void` giữ khóa tư vấn của tenant); một lần hoàn tiền được ghi làm hóa đơn thiếu thì hóa đơn mở lại mà không tự mở lịch nhắc nợ; một lần thử lại thành công ghi một lần thanh toán đủ số còn phải trả»
- Lý do: «Sandbox không có tiền thật nên mỗi bước phải kiểm được bằng số tay trên hai nhánh; cuộc đua giữa một lần dùng tín dụng (hay một lần thanh toán) và một lần vô hiệu của cùng hóa đơn chỉ chặn được ở cơ sở dữ liệu, mà phần hai ghi luật ở đường và không khóa dòng; lịch và cổng tất định để phép thử lặp được»
- Phương án đã loại: «để luật vô hiệu ở đường như phần hai; `past_due` chỉ khi hết lịch (cách đọc thứ hai của trường 6 và của quyết định 15/12/2026); `unpaid` kết thúc thuê bao luôn; tiến trình nền tự chạy nhắc nợ; hoàn tiền sửa số tiền của lần thanh toán»
- Rủi ro còn lại: «trường 6 và quyết định của lượt mở ghi «hết lịch thì `past_due` rồi `unpaid`» trong khi trường 10 ghi thất bại làm `past_due` ngay: thiết kế theo trường 10, đổi cách đọc thì phải chốt lại; một hóa đơn mở không có lần thanh toán nào không tự dừng cấp việc; một lần `use` của tín dụng chưa trừ các lần thanh toán thành công; người xin hoàn tiền cũng có thể tự duyệt; cổng thật có thể trả lời không đồng bộ nên giao diện sẽ phải mở rộng»
- Người quyết: «Vòng tự động (quyết định kỹ thuật, đảo ngược được)»

Erratum row (six cells; the archive only gains lines, the old row is not edited) — the full read of run 122 found by Git
that the part-one acceptance journey row is dated 15/12/2026 while the three commits it cites are of 16/12/2026:
- Việc quyết: «Đính chính ngày của dòng «Hành trình nghiệm thu cố định của phần một AD-59» ở lưu trữ phần B: dòng đó ghi 15/12/2026, nhưng nó được chốt ở lượt 118 (03:13 ngày 16/12/2026) và ba commit nó dẫn (`b9b207c`, `802bb3b`, `84c635d`) đều của ngày 16/12/2026, đọc từ Git»
- Lý do: «Bản đọc trọn sổ của lượt 122 thấy ngày của dòng không khớp với các commit mà chính dòng đó dẫn»
- Phương án đã loại: «Sửa dòng đã commit»
- Rủi ro còn lại: «Dòng cũ vẫn ghi ngày sai cho tới khi chủ dự án cho phép sửa một dòng đã commit»
- Người quyết: «Vòng tự động (đính chính, chỉ thêm dòng)»

Findings of the full read of run 122 (`tmp/agent-122-read.txt`), each verified by command in the main session:
- REPAIR in the row «Việc kế»: it says «9 quyết định ở lưu trữ phần B» for `AD-59`; part B holds 11 AD-59 rows before this
  run (lines 565 to 575: eight of the opening, the journey of part one, the design and the journey of part two) and 12
  after the decision row of this run. The number is measured by the closing script, never typed.
- RESOLVED, to state in the row «Lượt trước»: the sentence of the checkpoint «lượt 113 cùng giữ khóa 78 phút với lượt 109»
  is right; `evidence/AD-60/review14-facts.json` holds 78 for both labels (`AD-60p` = run 109, `AD-60t` = run 113); the
  «77» stands only in the text of review 14, and the correction row of run 116 already says so.
- EXPLAINED, to state in the row «Lượt trước»: `tests/test_billing_invoicing.py` measured 13 đạt 11 bỏ qua at run 116 and
  12 đạt 11 bỏ qua at run 117 because the targeted list of run 116 had three files (it also ran
  `tests/test_body_identifier_inventory.py`) and the list of run 117 two; no test function disappeared (8 in both commits).
- Report only (protected or left to the owner): the note under the owner table of section 10 still says the schedule is on;
  section 5 words the review cadence differently from the rule the ledger applies; the blocker row of section 11 has four
  cells for five columns.

## H. Known limits to state in the records (honest)

- Fields 6 and the design row of the opening say «hết lịch thì `past_due` rồi `unpaid`»; field 10 says a failed payment
  makes the subscription `past_due` and the end of the schedule makes it `unpaid`. This design follows field 10.
- An open invoice that never receives a payment attempt stops nothing (no attempt, no schedule).
- A credit `use` does not subtract succeeded payments: credits and payments are each checked against the invoice alone.
- A recorded refund reopens the invoice without opening a schedule.
- The one who asks for a refund may also decide it (no separation of duties in the sandbox).
- The webhook receiver of AD-56 is not touched: nothing of part three reads it.
- The lab runs 004 in the pre-lock rehearsal on the clone, before the lock.

## J. Corrections of the main session after reading the first version of the code (11:50)

- `dunning_run` reads every attempt again under its lock inside the loop: the rows of the loop were read before the stops
  the run itself makes, and a second stop of the same attempt would have been refused by the trigger of the attempt.
- A schedule that opens again on the same invoice is numbered after the last attempt the invoice carries (the rule of the
  attempt number is `attempt_no > 0`, no longer 1 to 3): a failed payment on an invoice whose schedule ran out, or on an
  invoice a recorded refund opened again, opens a new schedule instead of hitting the unique pair.
- Every failed payment moves an active subscription to `past_due`, whether or not it opened a schedule.
- A refund moves only at its next version (the trigger keeps it, as the SQLite guard already did).
- The replaced trigger of the invoice is SECURITY DEFINER (the decision of the SQL agent, kept): the trigger must read the
  covered amount of the invoice even when the runtime role fires it with a direct UPDATE.
- A plan that waits takes over at the next period of a subscription `past_due` exactly as of an active one (the reading
  «`past_due` is active with a debt»; the first version of the Python layer deferred the take-over, the test of the period
  rollover was seen red with it and is green now).
- The period policy and the period trigger of 001 accepted an active subscription only: 004 replaces both with the text of
  001 for `active` or `past_due`; the policy and the trigger of a grant refuse an `unpaid` subscription where 001 refused
  an ended one only (and the SQLite guard of a grant too).
- Staff below the role (`viewer`, `editor`) are refused on every write of part three with 404, as for an id that exists
  nowhere: the helper of the house (`staff(db, user, tenant_id, "admin")`) does so, as parts one and two do (the fixed
  journey of part two records the 404 of an editor). The brief asked for 403; that was a fault of the brief.
- Tests added by the main session (seen red first where the behaviour was missing): a late run that succeeds pays once
  and stops the rest; a new failure on an invoice that owed before opens a schedule numbered after the last (after the
  schedule ran out, and after a recorded refund opened the invoice again); a subscription `past_due` runs through the end
  of its period and the plan that waits takes over; (lab) the database refuses a grant to an `unpaid` subscription, its
  positive side first.
- SQLite only so far: the five targeted files 38 passed, 43 skipped (81 collected: the payments file 35 = 15 on both
  arms, 1 pure, 4 lab only); the PostgreSQL arm and the lab were NOT run: the lab is down (Docker Desktop's backend shut
  down at 10:45:06 on 16/12/2026, before the prompt of this run arrived).
