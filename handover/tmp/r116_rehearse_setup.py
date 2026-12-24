"""Run 116: build the temporary workspace `$W/tmp/r116-w` for the records rehearsal (a fresh copy every time; nothing outside it and
the given clone is touched). It copies the tools the closing script imports (byte-identical, hashes printed), the public logs it
reads (the release log of run 115, the run tally, an automation log, the model measures), and writes FICTITIOUS logs for this run
(lock copy with a masked token and a start after the release of run 115, the two model files, the targeted logs of both branches,
the fingerprint check/append with a fictitious 64-hex fingerprint, the migrate and ruff logs, and the default-suite log — complete
in the finished mode, only started in the `--suite-running` mode), a fictitious `lab/RUN.lock` whose 32-hex string is not a token of
any run, `backup/HEAD.txt`, and the stub item files under `stubs/` (a migration with 3 tables, RLS, policies, functions, triggers
and the three prices; a router with the six routes; a test file with ten test functions; the contract `[1, 2]`; the model file with
three classes and three GUARDS entries; the lock file of the registry with the fictitious fingerprint appended).
Usage: r116_rehearse_setup.py <W> <clone> [--suite-running] [--funcs-from <test file>]"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
RUNNING = "--suite-running" in sys.argv
FUNCS_FROM = Path(sys.argv[sys.argv.index("--funcs-from") + 1]) if "--funcs-from" in sys.argv else None


def opt(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


NEW_P, NEW_S = opt("--new-passed", 10), opt("--new-skipped", 10)  # the new test file's own SQLite contribution (fictitious or quoted from the code report)
TGT_P, TGT_S = opt("--targeted-passed", None), opt("--targeted-skipped", None)  # the three targeted files together
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r116-w"
PREV = "462654e"
RELEASE = "23:15:55"  # re-read from the copied release log below; asserted equal


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


# 1. a fresh workspace
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence", "tmp", "lab", "stubs"):
    (WS / sub).mkdir(parents=True)

# 2. the tools, byte-identical
out = []
for name in ("run_close.py", "run_docs_lib.py", "r116_sheet.py", "r116.py", "r116_messages.py"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    same = sha(SRC / name) == sha(WS / "tmp" / name)
    assert same, name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)} (identical to the original: {same})")

# 3. the public logs the script reads
shutil.copyfile(LOGS / "AD-59a-release.log", WS / "logs" / "AD-59a-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
shutil.copyfile(LOGS / "AD-59a-automation.log", WS / "logs" / "AD-59b-automation.log")
shutil.copyfile(LOGS / "AD-59a-model-before.txt", WS / "logs" / "AD-59b-model-before.txt")
shutil.copyfile(LOGS / "AD-59a-model-after.txt", WS / "logs" / "AD-59b-model-after.txt")
rel = (WS / "logs" / "AD-59a-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found and found.group(1) == RELEASE, found and found.group(1)
tally_lines = [l for l in (WS / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(tally_lines) == int((WS / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip()) == 27

# 4. the fictitious logs of this run
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now().strftime("%H:%M:%S")
LOCK_AT = "23:41:07"  # after the release of run 115 (23:15:55), before this rehearsal started
gap = (int(LOCK_AT[:2]) * 3600 + int(LOCK_AT[3:5]) * 60 + int(LOCK_AT[6:])) - (int(RELEASE[:2]) * 3600 + int(RELEASE[3:5]) * 60 + int(RELEASE[6:]))
assert 0 < gap // 60 <= 600, gap
FP = hashlib.sha256(b"r116 rehearsal: fictitious tree for the runtime fingerprint, not a fingerprint of any real code").hexdigest()
assert re.fullmatch(r"[0-9a-f]{64}", FP)
TOKEN = hashlib.sha256(b"r116 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / "AD-59b-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked 16 chars>\n", encoding="utf-8", newline="\n")
FUNCS = len(re.findall(r"^def test_\w+", FUNCS_FROM.read_text(encoding="utf-8"), re.M)) if FUNCS_FROM else 10
assert FUNCS >= 1, FUNCS
P, S = (TGT_P, TGT_S) if TGT_P is not None else (FUNCS + 6, FUNCS + 6)  # targeted: the three files together on SQLite
assert P is not None and S is not None
(WS / "logs" / "AD-59b-sqlite-1.log").write_text(
    f"tree 3c1f9e2a4b7d uncommitted=8 | AD-59 part one, targeted tests on SQLite, AMC_TEST_PG unset, started 23:52:10 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected {P + S} items\n"
    f"tests/test_billing_invoicing.py ........ss........ss\n"
    f"{P} passed, {S} skipped in 41.37s\n"
    f"pytest exit=0\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59b-lab-1.log").write_text(
    f"tree 3c1f9e2a4b7d uncommitted=8 | AD-59 part one, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started 23:58:41 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected {P + S} items\n"
    f"tests/test_billing_invoicing.py ................\n"
    f"{P + S} passed in 55.10s\n"
    f"pytest exit=0\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59b-lab-migrate.log").write_text(f"target amc-auto-pg (rehearsal log)\napplying billing/002_invoicing.sql to level 2\nMigrations and releases are current.\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59b-ruff.log").write_text("All checks passed!\n", encoding="utf-8", newline="\n")
FPLOG = (f"python                     : cpython-3.12.16\n"
         f"packages equal to pins     : True\n"
         f"fingerprint                : {FP}\n"
         f"already recorded           : False\n"
         f"released manifests         : 10 | contract names: 27\n"
         f"adapters in this build     : 28 | distinct digests: 14\n"
         f"recorded digests           : one adapter set per interpreter\n"
         f"reviewed_runtime() now     : same\n"
         f"frozen paths moved         : []\n")
(WS / "logs" / "AD-59b-fp-check.out").write_text(FPLOG + "RESULT: APPROVED\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59b-fp-append.out").write_text(FPLOG + "RESULT: RECORDED\n", encoding="utf-8", newline="\n")
COLL, PASS, SKIP = 1238 + NEW_P + NEW_S, 761 + NEW_P, 477 + NEW_S
if not RUNNING:
    (WS / "logs" / "AD-59b-default-1.log").write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started 00:12:34 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        f"...........................................................ss..ss..s.s  [ 92%]\n"
        f".sss.s.................s............................................   [100%]\n"
        f"{PASS} passed, {SKIP} skipped, 43 subtests passed in 1045.40s (0:17:25)\n"
        f"pytest exit=0\n", encoding="utf-8", newline="\n")
else:
    (WS / "logs" / "AD-59b-default-1.log").write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started 00:12:34 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n", encoding="utf-8", newline="\n")

# 5. the backup of the previous run and the fictitious lock of the lab
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")

# 6. the stub item files (fictitious code with the names and shapes of part one)
STUB = WS / "stubs"
lock = json.loads((CLONE / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
assert FP not in lock["fingerprints"] and len(lock["fingerprints"]) == 216
lock["fingerprints"][FP] = {"python": "cpython-3.12.16", "adapters": sorted({a for e in lock["fingerprints"].values() for a in e["adapters"]})[:3]}
(STUB / "registry-runtime.lock.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8", newline="\n")
(STUB / "002_invoicing.sql").write_text(
    "-- Run 116 rehearsal stub: part one of AD-59 (assumed prices, invoices, tax rates as tenant data).\n"
    "-- Fictitious content for the records rehearsal only; it is never applied to a database.\n\n"
    "CREATE TABLE public.billing_tax_rates (\n"
    "    id bigint PRIMARY KEY,\n"
    "    tenant_id bigint NOT NULL REFERENCES public.tenants(id),\n"
    "    name varchar(80) NOT NULL,\n"
    "    rate_per_mille integer NOT NULL CHECK (rate_per_mille BETWEEN 0 AND 1000),\n"
    "    effective_from timestamptz NOT NULL,\n"
    "    request_key text NOT NULL,\n"
    "    created_at timestamptz NOT NULL DEFAULT now(),\n"
    "    created_by text NOT NULL,\n"
    "    UNIQUE (tenant_id, effective_from)\n"
    ");\n"
    "CREATE TABLE public.billing_invoices (\n"
    "    id bigint PRIMARY KEY,\n"
    "    tenant_id bigint NOT NULL REFERENCES public.tenants(id),\n"
    "    period_id bigint NOT NULL REFERENCES public.subscription_periods(id),\n"
    "    number integer NOT NULL,\n"
    "    status varchar(12) NOT NULL CHECK (status IN ('draft','open','void')),\n"
    "    version integer NOT NULL DEFAULT 1,\n"
    "    subtotal_minor integer NOT NULL DEFAULT 0,\n"
    "    tax_name varchar(80),\n"
    "    tax_rate_per_mille integer,\n"
    "    tax_minor integer,\n"
    "    total_minor integer,\n"
    "    issued_at timestamptz, issued_by text, voided_at timestamptz,\n"
    "    void_reason varchar(200),\n"
    "    created_at timestamptz NOT NULL DEFAULT now(),\n"
    "    UNIQUE (tenant_id, period_id), UNIQUE (tenant_id, number)\n"
    ");\n"
    "CREATE TABLE public.billing_invoice_lines (\n"
    "    id bigint PRIMARY KEY,\n"
    "    tenant_id bigint NOT NULL REFERENCES public.tenants(id),\n"
    "    invoice_id bigint NOT NULL REFERENCES public.billing_invoices(id),\n"
    "    kind varchar(20) NOT NULL CHECK (kind IN ('period_price')),\n"
    "    label varchar(120) NOT NULL,\n"
    "    quantity integer NOT NULL CHECK (quantity = 1),\n"
    "    unit_amount_minor integer NOT NULL,\n"
    "    amount_minor integer NOT NULL,\n"
    "    period_start timestamptz NOT NULL,\n"
    "    period_end timestamptz NOT NULL,\n"
    "    created_at timestamptz NOT NULL DEFAULT now(),\n"
    "    UNIQUE (invoice_id, kind)\n"
    ");\n"
    "ALTER TABLE public.billing_tax_rates ENABLE ROW LEVEL SECURITY;\n"
    "ALTER TABLE public.billing_tax_rates FORCE ROW LEVEL SECURITY;\n"
    "ALTER TABLE public.billing_invoices ENABLE ROW LEVEL SECURITY;\n"
    "ALTER TABLE public.billing_invoices FORCE ROW LEVEL SECURITY;\n"
    "ALTER TABLE public.billing_invoice_lines ENABLE ROW LEVEL SECURITY;\n"
    "ALTER TABLE public.billing_invoice_lines FORCE ROW LEVEL SECURITY;\n"
    "CREATE POLICY billing_tax_rate_read ON public.billing_tax_rates FOR SELECT USING (tenant_id = current_tenant_id());\n"
    "CREATE POLICY billing_tax_rate_add ON public.billing_tax_rates FOR INSERT WITH CHECK (tenant_id = current_tenant_id());\n"
    "CREATE POLICY billing_invoice_read ON public.billing_invoices FOR SELECT USING (tenant_id = current_tenant_id());\n"
    "CREATE POLICY billing_invoice_add ON public.billing_invoices FOR INSERT WITH CHECK (tenant_id = current_tenant_id());\n"
    "CREATE POLICY billing_invoice_line_read ON public.billing_invoice_lines FOR SELECT USING (tenant_id = current_tenant_id());\n"
    "CREATE POLICY billing_invoice_line_add ON public.billing_invoice_lines FOR INSERT WITH CHECK (tenant_id = current_tenant_id());\n"
    "CREATE FUNCTION billing_tax_rate_add(p_tenant bigint, p_name varchar, p_rate integer, p_from timestamptz, p_key text, p_actor text)\n"
    "RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, amc_acl AS $$ BEGIN RETURN p_tenant; END $$;\n"
    "CREATE FUNCTION invoice_open_draft(p_tenant bigint, p_period bigint) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, amc_acl AS $$ BEGIN RETURN p_period; END $$;\n"
    "CREATE FUNCTION invoice_issue(p_tenant bigint, p_invoice bigint, p_version integer, p_actor text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, amc_acl AS $$ BEGIN RETURN; END $$;\n"
    "CREATE FUNCTION invoice_void(p_tenant bigint, p_invoice bigint, p_version integer, p_reason varchar, p_actor text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, amc_acl AS $$ BEGIN RETURN; END $$;\n"
    "CREATE TRIGGER billing_tax_rates_append_only BEFORE UPDATE OR DELETE ON public.billing_tax_rates FOR EACH ROW EXECUTE FUNCTION refusal();\n"
    "CREATE TRIGGER billing_invoices_transitions AFTER UPDATE ON public.billing_invoices FOR EACH ROW EXECUTE FUNCTION keep_transitions();\n"
    "CREATE TRIGGER billing_invoice_lines_append_only BEFORE UPDATE OR DELETE ON public.billing_invoice_lines FOR EACH ROW EXECUTE FUNCTION refusal();\n"
    "UPDATE public.billing_plans SET price_minor = 199000, price_kind = 'assumed' WHERE key = 'sandbox-starter';\n"
    "UPDATE public.billing_plans SET price_minor = 799000, price_kind = 'assumed' WHERE key = 'sandbox-team';\n"
    "UPDATE public.billing_plans SET price_minor = 2990000, price_kind = 'assumed' WHERE key = 'sandbox-scale';\n"
    "INSERT INTO amc_acl.billing_versions VALUES (2);\n", encoding="utf-8", newline="\n")
(STUB / "billing_invoicing.py").write_text(
    '"""Run 116 rehearsal stub: the invoicing and tax-rate routes of part one of AD-59 (fictitious)."""\n'
    "from fastapi import APIRouter\n\n"
    'router = APIRouter(prefix="/api/tenants/{tenant_id}/billing", tags=["Billing"])\n\n\n'
    '@router.get("/tax-rates")\ndef list_tax_rates(tenant_id: int):\n    return []\n\n\n'
    '@router.post("/tax-rates")\ndef add_tax_rate(tenant_id: int):\n    return {}\n\n\n'
    '@router.get("/invoices")\ndef list_invoices(tenant_id: int):\n    return []\n\n\n'
    '@router.get("/invoices/{invoice_id}")\ndef read_invoice(tenant_id: int, invoice_id: int):\n    return {}\n\n\n'
    '@router.post("/invoices/{invoice_id}/issue")\ndef issue_invoice(tenant_id: int, invoice_id: int):\n    return {}\n\n\n'
    '@router.post("/invoices/{invoice_id}/void")\ndef void_invoice(tenant_id: int, invoice_id: int):\n    return {}\n', encoding="utf-8", newline="\n")
names = ["a_declared_subscription_gets_exactly_one_draft_invoice_with_one_period_price_line",
         "issuing_increases_the_number_per_tenant_and_records_the_tax_in_force_with_the_three_totals",
         "a_tax_rate_added_after_issuing_does_not_alter_the_issued_invoice",
         "a_void_carries_a_reason_and_a_draft_or_a_void_invoice_cannot_be_issued",
         "a_stale_expected_version_is_refused_and_writes_nothing",
         "the_tax_rate_request_key_replays_the_same_row_and_a_different_content_is_refused",
         "roles_read_and_write_the_invoices_exactly_as_the_sheet_requires",
         "every_staff_write_leaves_exactly_one_audit_event_and_a_replay_leaves_none",
         "the_startup_gate_demands_billing_versions_1_and_2",
         "money_is_an_integer_everywhere_in_the_new_routes_and_models"]
(STUB / "test_billing_invoicing.py").write_text(
    '"""Run 116 rehearsal stub: the tests of part one of AD-59 (fictitious, ten functions, two branches each)."""\n\n\n'
    + "".join(f"def test_{name}(api):\n    assert api is not None\n\n\n" for name in names), encoding="utf-8", newline="\n")
models = (CLONE / "app" / "billing_models.py").read_text(encoding="utf-8")
models += (
    "\n\nclass BillingTaxRate:\n    \"\"\"r116 rehearsal stub: a tax rate of one tenant (append-only).\"\"\"\n\n    __tablename__ = \"billing_tax_rates\"\n\n\n"
    "class BillingInvoice:\n    \"\"\"r116 rehearsal stub: one invoice of one period.\"\"\"\n\n    __tablename__ = \"billing_invoices\"\n\n\n"
    "class BillingInvoiceLine:\n    \"\"\"r116 rehearsal stub: the period-price line of one invoice (append-only).\"\"\"\n\n    __tablename__ = \"billing_invoice_lines\"\n\n\n"
    "GUARDS = GUARDS + (\n"
    "    \"CREATE TRIGGER IF NOT EXISTS billing_tax_rates_append_only BEFORE UPDATE OR DELETE ON billing_tax_rates BEGIN SELECT RAISE(ABORT, 'tax rates are append only'); END\",\n"
    "    \"CREATE TRIGGER IF NOT EXISTS billing_invoice_lines_append_only BEFORE UPDATE OR DELETE ON billing_invoice_lines BEGIN SELECT RAISE(ABORT, 'invoice lines are append only'); END\",\n"
    "    \"CREATE TRIGGER IF NOT EXISTS billing_invoices_transitions AFTER UPDATE ON billing_invoices BEGIN SELECT RAISE(ABORT, 'only draft to open and open to void may change an invoice'); END\",\n"
    ")\n")
(STUB / "billing_models.py").write_text(models, encoding="utf-8", newline="\n")
(STUB / "main.py").write_text((CLONE / "app" / "main.py").read_text(encoding="utf-8") + "\n\n# r116 rehearsal stub: app.include_router(billing_invoicing.router) right after the billing router\n", encoding="utf-8", newline="\n")
(STUB / "test_billing.py").write_text((CLONE / "tests" / "test_billing.py").read_text(encoding="utf-8") + "\n\n# r116 rehearsal stub: the startup-gate test now encodes versions [1, 2]\n", encoding="utf-8", newline="\n")
(STUB / "test_body_identifier_inventory.py").write_text((CLONE / "tests" / "test_body_identifier_inventory.py").read_text(encoding="utf-8") + "\n\n# r116 rehearsal stub: the three new POST routes of part one are pinned here\n", encoding="utf-8", newline="\n")
contract = (CLONE / "migrations" / "billing_contract.py").read_text(encoding="utf-8")
assert contract.count(") == [1]") == 1, contract.count(") == [1]")
(STUB / "billing_contract.py").write_text(contract.replace(") == [1]", ") == [1, 2]"), encoding="utf-8", newline="\n")
apply_py = (CLONE / "migrations" / "apply.py").read_text(encoding="utf-8")
assert "002_invoicing" not in apply_py
(STUB / "apply.py").write_text(apply_py + "\n# r116 rehearsal stub: billing/002_invoicing.sql applied when billing_versions == [(1,)]; the line now requires [(1,), (2,)]\n", encoding="utf-8", newline="\n")
out.append(f"fictitious fingerprint {FP}")
out.append(f"fictitious lock token (32 hex, not a token of any run) {TOKEN}")
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 115 at {RELEASE}: gap {gap // 60} minutes)")
out.append(f"test functions in the {'given' if FUNCS_FROM else 'stub'} test file: {FUNCS}; targeted SQLite {P} passed, {S} skipped; lab {P + S} passed; default {COLL} collected, {PASS} passed, {SKIP} skipped, 43 subtests (new file alone: {NEW_P} passed, {NEW_S} skipped)")
out.append("default-suite log: " + ("complete (finished mode)" if not RUNNING else "started only (--suite-running mode)"))
out.append("backup/HEAD.txt: " + (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip())
print("\n".join(out))
print(f"r116-w ready under {WS}")
