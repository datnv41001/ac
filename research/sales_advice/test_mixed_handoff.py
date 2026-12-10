"""Offline component integration and evidence export. Uses only public DEV fixtures."""
import argparse
import copy
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import runpy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.sales_advice import carton_assets

fixtures = runpy.run_path(str(Path(__file__).with_name("test_mixed.py")))
engine = fixtures["engine"]
digest = engine.canonical_hash
SCOPE = {"tenant": "dev-tenant", "client": "dev-client", "brand": "dev-brand"}
PLAN = {"buyer_action": "rfq", "selling_unit": "thùng", "product_id": fixtures["PARENT"]}


class Refused(ValueError):
    pass


def require(value, reason):
    if not value:
        raise Refused(reason)


def compose(data, advice):
    return carton_assets.compose(data, advice, PLAN["product_id"])


def page(content):
    return carton_assets.render_page(content, PLAN["product_id"])


class CustomerText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_script = False
        self.in_header = False
        self.header = []
        self.text = []
        self.description = []

    def handle_starttag(self, tag, attrs):
        if tag == "header":
            self.in_header = True
        if tag in ("script", "style"):
            self.in_script = True
        attributes = dict(attrs)
        if tag == "meta" and attributes.get("name") == "description":
            self.description.append(attributes.get("content"))

    def handle_endtag(self, tag):
        if tag == "header":
            self.in_header = False
        if tag in ("script", "style"):
            self.in_script = False

    def handle_data(self, data):
        if not self.in_script:
            lines = [line.strip() for line in data.splitlines() if line.strip()]
            self.text.extend(lines)
            if self.in_header:
                self.header.extend(lines)


snapshot = carton_assets.snapshot
source_bindings = carton_assets.source_bindings


def handoff(data):
    result = engine.advise(data)
    content = compose(data, result)
    html = page(content)
    return {"snapshot_sha256": snapshot(data, SCOPE), "bindings": source_bindings(data, result),
            "content": content, "html": html}


def sales_receive(delivery, current, scope):
    require(snapshot(current, scope) == delivery["snapshot_sha256"], "catalog_or_scope_changed")
    result = engine.advise(current)
    require(delivery["bindings"] == source_bindings(current, result), "source_binding_changed")
    approved = compose(current, result)
    require(delivery["content"] == approved, "content_outside_reviewed_fields")
    doc = CustomerText()
    doc.feed(delivery["html"].decode("utf-8"))
    doc.close()
    for claim in result["claims"]:
        require(claim["text"] in doc.text, "landing_claim_missing")
    if result["missing"]:
        qualifier = " ".join(result["missing"])
        require(qualifier in doc.header and doc.description == [qualifier], "landing_qualifier_missing")
    # The preview is deterministic. Additional copy anywhere needs another editorial review.
    require(delivery["html"] == page(approved), "landing_differs_from_reviewed_copy")
    return result


def controls(data, out=None):
    def forged_page(d):
        c = copy.deepcopy(d["content"])
        c["buyer_copy"]["benefit"] += " Mỗi mã có 6 món."
        d["html"] = page(c)  # Native renderer accepts it. QA must refuse it.

    def redact_qualifier(d):
        c = copy.deepcopy(d["content"])
        c["buyer_copy"]["value_proposition"] = "Quy cách đã được xác nhận."
        d["html"] = page(c)

    def forged_seo(d):
        c = copy.deepcopy(d["content"])
        c["seo_fields"]["meta_description"] = "Đã xác nhận mỗi mã có 6 món."
        d["html"] = page(c)

    def changed_handle(d):
        d["bindings"][0]["sources"][0]["source_id"] = "same-count-different-document"

    def forged_content(d):
        d["content"]["buyer_copy"]["headline"] = "Chia đều mọi mã"
        d["html"] = page(d["content"])

    def revoke(current):
        r = current["records"][0]
        r["state"] = "superseded"
        r["record_sha256"] = digest({k: v for k, v in r.items() if k != "record_sha256"})

    def revise(current):
        r = current["records"][0]
        r["revision"] = "v4"
        r["record_sha256"] = digest({k: v for k, v in r.items() if k != "record_sha256"})

    tests = [
        ("addition_in_real_landing", forged_page, None, None, "landing_differs_from_reviewed_copy"),
        ("missing_warning", redact_qualifier, None, None, "landing_qualifier_missing"),
        ("seo_invented_split", forged_seo, None, None, "landing_qualifier_missing"),
        ("same_value_other_source", changed_handle, None, None, "source_binding_changed"),
        ("changed_editor_copy", forged_content, None, None, "content_outside_reviewed_fields"),
        ("withdrawal_in_transit", None, revoke, None, "catalog_or_scope_changed"),
        ("identical_value_new_revision", None, revise, None, "catalog_or_scope_changed"),
        *((k + "_mismatch", None, None, k, "catalog_or_scope_changed") for k in SCOPE),
    ]
    evidence = []
    for label, mutate, update, scope_key, expected in tests:
        d = handoff(data)
        current = copy.deepcopy(data)
        scope = SCOPE.copy()
        if mutate:
            mutate(d)
        if update:
            update(current)
        if scope_key:
            scope[scope_key] = "other"
        try:
            sales_receive(d, current, scope)
        except Refused as ex:
            require(str(ex) == expected, "incorrect_refusal")
            evidence.append({"case": label, "expected": expected, "observed": str(ex), "sales_delivered": False,
                             "submitted_html_sha256": sha256(d["html"]).hexdigest(),
                             "current_snapshot": snapshot(current, scope), "submitted_snapshot": d["snapshot_sha256"]})
            if out:
                dest = out / "negative" / label
                dest.mkdir(parents=True)
                (dest / "submitted.html").write_bytes(d["html"])
                write(dest / "receipt.json", evidence[-1])
        else:
            raise AssertionError("quality_gate_permitted:" + label)
    return evidence


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_cases(out=None):
    receipts = []
    for label, question, rows, expected, expected_ids in fixtures["cases"]():
        data = fixtures["input_for"](question, rows)
        flow = handoff(data)
        result = sales_receive(flow, data, SCOPE)
        actual = {s["source_id"] for binding in flow["bindings"] for s in binding["sources"]}
        require(result["decision"] == expected and actual == expected_ids, "dev_oracle")
        require(all(c["text"] in flow["content"]["customer_preview"]["body"] for c in result["claims"]),
                "native_content_preview_lost_claim")
        require(all(x in flow["content"]["customer_preview"]["body"] for x in result["missing"]),
                "native_content_preview_lost_qualifier")
        receipt = {"case": label, "scope": SCOPE, "snapshot": flow["snapshot_sha256"],
                   "source_bindings": flow["bindings"], "decision": result["decision"],
                   "content_sha256": digest(flow["content"]), "html_sha256": sha256(flow["html"]).hexdigest(),
                   "sales_sha256": digest(result), "checks": ["DEV decision and sources", "Content preview",
                   "Landing visible claims and conditions", "SEO and exact approved HTML", "current source at Sales"]}
        receipts.append(receipt)
        if out:
            dest = out / label
            dest.mkdir()
            write(dest / "catalog.json", data)
            write(dest / "content.json", flow["content"])
            (dest / "landing.html").write_bytes(flow["html"])
            write(dest / "sales.json", result)
            write(dest / "receipt.json", receipt)
    rejected = controls(fixtures["input_for"](fixtures["BOTH"], [fixtures["rec"]("T", "tổng số món", "12")]), out)
    if out:
        write(out / "results.json", {"cases": receipts, "negative_controls": rejected,
                                    "scope": "synthetic component handoff; no publish or CRM"})
    return receipts, rejected


class MixedHandoffTests(unittest.TestCase):
    def test_native_previews_and_synthetic_handoff(self):
        cases, rejected = run_cases()
        self.assertEqual(len(cases), 27)
        self.assertEqual(len(rejected), 10)


if __name__ == "__main__":
    if "--evidence" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--evidence", type=Path, required=True)
        dest = parser.parse_args().evidence
        dest.mkdir(exist_ok=False)
        receipts, negatives = run_cases(dest)
        print(len(receipts), "handoffs;", len(negatives), "rejected controls")
    else:
        unittest.main(verbosity=2)
