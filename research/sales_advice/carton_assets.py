"""Shared Catalog bindings and native DEV previews for mixed cartons."""
from app import c3_assets, production_landing
from . import advice as engine

digest = engine.canonical_hash


def claim_facts(advice):
    return [{"id": digest(c), "wording": c["text"]} for c in advice["claims"]]


def compose(data, advice, product, *, editor_text=None):
    facts = claim_facts(advice)
    headline = "Đối chiếu quy cách thùng " + product
    status = " ".join(advice["missing"]) or "Đã đối chiếu phần khách hỏi với quy cách hiện hành."
    projection = {"locale": data["locale"], "product": product,
                  "region": "Hồ sơ tổng hợp", "facts": facts}
    ids = [f["id"] for f in facts]
    checkpoints = {
        "content": {"sections": {"headline": headline, "value_proposition": status,
                                  "benefit": "Xem quy cách áp dụng bên dưới.",
                                  "call_to_action": "Đối chiếu nhãn và bảng kê"}, "source_ids": ids},
        "seo": {"sections": {"page_title": headline, "meta_description": status,
                              "search_intent": "Tra quy cách theo mã thùng."}, "source_ids": ids},
    }
    if editor_text is not None:
        checkpoints["content"]["sections"]["value_proposition"] = editor_text
        checkpoints["seo"]["sections"]["meta_description"] = " ".join(editor_text.split())
    return c3_assets.artifacts(c3_assets.LANDING, projection, checkpoints)


def render_page(content, product):
    facts = content["evidence_report"]["facts"]
    copy_fields = dict(content["buyer_copy"], commercial_terms="\n".join(f["text"] for f in facts)
                       or "Chưa xác nhận được số liệu cho câu hỏi này.")
    return production_landing.produce({"copy": copy_fields, "seo": content["seo_fields"]},
                                      {"product_id": product, "selling_unit": "thùng", "buyer_action": "rfq"},
                                      {"locale": "vi-VN"})[1]["landing.html"][1]


def snapshot(data, scope):
    engine.validate(data)
    return digest({"scope": scope, "catalog": data})


def source_bindings(data, advice):
    rows = {row["source_id"]: row for row in data["records"]}
    return [{"claim_id": digest(c), "sources": [
        {k: rows[s][k] for k in ("source_id", "sku", "scope", "revision", "record_sha256")}
        for s in c["source_ids"]]} for c in advice["claims"]]
