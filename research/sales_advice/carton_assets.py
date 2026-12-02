"""Shared Catalog bindings and native DEV previews for mixed cartons."""
from html import escape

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
                                  "benefit": "Chỉ dùng số liệu bên dưới khi mã thùng và lô trên nhãn khớp với bảng kê.",
                                  "call_to_action": "Đối chiếu nhãn và bảng kê"}, "source_ids": ids},
        "seo": {"sections": {"page_title": headline, "meta_description": status,
                              "search_intent": "Tra quy cách theo mã thùng."}, "source_ids": ids},
    }
    if editor_text is not None:
        checkpoints["content"]["sections"]["value_proposition"] = editor_text
        checkpoints["seo"]["sections"]["meta_description"] = " ".join(editor_text.split())
    content = c3_assets.artifacts(c3_assets.LANDING, projection, checkpoints)
    # A lot is fit to show as applicable only when it supports a delivered claim.
    scopes = {source["scope"] for binding in source_bindings(data, advice)
              for source in binding["sources"] if source["sku"] == product}
    content["packing_check"] = {"scope": next(iter(scopes)) if len(scopes) == 1 else None,
                                "missing": list(advice["missing"])}
    return content


def render_page(content, product):
    """Read-only carton preview. Reuse Studio copy, SEO, evidence and Landing styles."""
    copy = content["buyer_copy"]
    seo = content["seo_fields"]
    check = content["packing_check"]
    instructions = [f"Đọc mã thùng trên nhãn và đối chiếu với {product}."]
    if check["scope"]:
        instructions.append(f"Kiểm tra mã lô trên nhãn và phạm vi của bảng kê: {check['scope']}.")
    else:
        instructions.append("Ghi lại mã lô trên nhãn để Sales tìm bảng kê hiện hành của đúng mã thùng và lô.")
    instructions.append("Trên bảng kê của lô này, tìm dòng của từng SKU và đọc số món trong một thùng.")
    if check["missing"]:
        instructions.append("Nếu thiếu dòng hoặc nhãn khác bảng kê, cung cấp mã thùng và mã lô cho Sales để chủ danh mục xác minh.")
    steps = "".join(f"<li>{escape(line)}</li>" for line in instructions)
    facts = "".join(f"<li>{escape(f['text'])}</li>" for f in content["evidence_report"]["facts"])
    verified = f"<h3>Dữ kiện đã xác nhận</h3><ul>{facts}</ul>" if facts else ""
    missing = ("<h3>Cần xác minh</h3><p>" + escape(" ".join(check["missing"])) + "</p>"
               if check["missing"] else "")
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>{escape(seo["page_title"])}</title><meta name="description" content="{escape(seo["meta_description"])}">
<style>{production_landing.CSS}</style></head><body><main><p class="banner">Bản thử nội bộ · Dữ liệu tổng hợp</p>
<header><h1>{escape(copy["headline"])}</h1><p>{escape(copy["value_proposition"])}</p>
<a href="#doi-chieu">{escape(copy["call_to_action"])}</a></header>
<section id="doi-chieu" tabindex="-1" aria-labelledby="packing-title"><h2 id="packing-title">Đối chiếu nhãn và bảng kê của {escape(product)}</h2>
<p>{escape(copy["benefit"])}</p><ol>{steps}</ol>{verified}{missing}</section></main></body></html>""".encode("utf-8")


def snapshot(data, scope):
    engine.validate(data)
    return digest({"scope": scope, "catalog": data})


def source_bindings(data, advice):
    rows = {row["source_id"]: row for row in data["records"]}
    return [{"claim_id": digest(c), "sources": [
        {k: rows[s][k] for k in ("source_id", "sku", "scope", "revision", "record_sha256")}
        for s in c["source_ids"]]} for c in advice["claims"]]
