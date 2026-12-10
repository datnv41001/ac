"""Produce the offline editorial review pack from the original Mộc evidence."""
import hashlib
import json
from pathlib import Path

from app import business_intake, c3_assets, c3_studio, production_landing

ROOT = Path(__file__).resolve().parents[1]
FOLDER = Path("docs/evaluation/campaign-engine/workforce/acoustic-panel")
OUT = ROOT / "docs/evaluation/moc-rfq"
BASE = "9d456b213f9723ae31a714e6d409cc8f49ee3f70"
BLOBS = {
    "approved-inputs.json": "2f9bf7d93ffa1771267dbec1ba4afeeb4327563c",
    "journey.json": "524849ba0ef6bb8adf82985f2b94f02737732683",
    "landing-review.json": "ebcfd11b84329cbd4da0ef52bb21571f7f7a2a7d",
    "strategy-review.json": "4a14cf0e5e512a9da3ee509041db4478fd651070",
}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def read_sources(folder):
    sources = {}
    for name, blob in BLOBS.items():
        raw = (folder / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != blob:
            raise ValueError("Source differs from the registered Git blob: " + name)
        sources[name] = json.loads(raw)
    return sources


def build(folder=ROOT / FOLDER):
    sources = read_sources(folder)
    plan = sources["journey.json"]["plan"]
    inputs = sources["approved-inputs.json"]
    for role in ("strategy", "landing"):
        ref = plan["manifests"][role]
        matches = [s for s in inputs if (s["id"], s["digest"], s["workflow"]) ==
                   (ref["id"], ref["digest"], ref["workflow"])]
        if len(matches) != 1:
            raise ValueError("Unbound brief: " + role)
        if role == "landing":
            projection = matches[0]["projection"]
    groups = sources["landing-review.json"]["groups"]
    old_copy = groups["copy"]
    # The structured copy must retain every full approved declaration for Studio QA.
    prefix = old_copy["benefit"] + "\n"
    if not old_copy["commercial_terms"].startswith(prefix) or projection["facts"] != plan["commercial_facts"]:
        raise ValueError("Commercial wording or plan facts need editorial review")
    terms = old_copy["commercial_terms"][len(prefix):]
    copy = old_copy
    seo = {**groups["seo"], "page_title": c3_studio.compose(c3_assets.LANDING, projection)["seo"]["page_title"]}
    issues = c3_studio.quality_issues(c3_assets.LANDING, {"copy": copy, "seo": seo}, projection)
    if issues:
        raise ValueError(f"Studio copy/SEO needs revision: {issues}")
    contract = business_intake.issue(plan, projection,
        [business_intake.IntakeField(id=k) for k in ("box_count", "destination", "need_date")],
        {"purpose": "offline_editorial_preview", "historical_plan": plan["digest"]})
    artifacts = {}
    for layout in ("project", "specification", "quick"):
        _, files = production_landing.produce({"copy": copy, "seo": seo},
            {**plan, "intake_contract": contract}, projection, layout=layout)
        artifacts[layout + ".html"] = files["landing.html"][1]
    brief = {"brief_id": plan["manifests"]["landing"]["brief_id"], "audience": projection["audience"],
             "objective": projection["objective"], "region": projection["region"], "sku": projection["sku"],
             "manifests": plan["manifests"], "plan_revision": plan["revision"], "scope": plan["scope"]}
    editorial = {"origin": "Codex editorial DEV; archived WF-03/13 evidence; no new workforce run",
                 "brief": brief, "archived_strategy": sources["strategy-review.json"]["groups"]["strategy"],
                 "editor_decision": "Ưu tiên quy cách và điều kiện giá trước biểu mẫu. Với nhà thầu đã biết mã hàng, có thể đặt biểu mẫu lên trước. Chưa đo hiệu quả chuyển đổi.",
                 "copy": copy, "seo": seo, "intake": contract}
    artifacts["brief-content-seo.json"] = json_bytes(editorial)
    handoff = f"""# Phiếu Sales · {plan['sku']} · Bản chuẩn bị cho RFQ

**Trạng thái:** Chờ yêu cầu. Chưa có khách gửi form, số hộp thực tế, địa bàn thực tế hoặc consent thật. Bản nháp DEV sử dụng nguồn tổng hợp lịch sử.

| Sales cần biết | Giá trị có căn cứ | Nguồn |
|---|---|---|
| Ai và việc gì | {projection['audience']}. {projection['objective']}. | Brief WF-13, projection.audience và objective |
| Sản phẩm và phạm vi | {plan['product']}, {plan['sku']}. Phạm vi brief: {projection['region']}. | Brief WF-13, projection.product, sku, region |
| Ứng dụng | {old_copy['benefit']} | F1 và qualifier |
| Quy cách mua và giá | {terms} | F2, price, conditions và qualifier |
| Thông tin đợi khách | Số hộp dự kiến, khu vực giao hàng, thời điểm cần hàng và sự đồng ý gửi yêu cầu. | KPI của brief cho hai trường đầu. CRM kiểm ngày cần hàng và quyền phản hồi trong [missing_fields](../../../app/campaign_operations_crm.py). Hợp đồng tiếp nhận ghi cả ba trường và consent. |
| Khi nhận | Sales đối chiếu số hộp và địa bàn với phạm vi áp dụng, kiểm giá hiện hành trước khi báo. Thiếu một trường thì hỏi đúng trường đó. | F2, phạm vi brief và quyết định xử lý của editor |
| Khi cần Catalog | Chỉ chuyển phần cần xác minh nếu khách hỏi ngoài nguồn, ví dụ diện tích mỗi hộp hoặc hệ số tiêu âm. | F1/F2 chưa xác nhận hai đại lượng này |

Hai lựa chọn địa bàn trên form là địa điểm mô phỏng A/B. Chúng chỉ kiểm đường truyền dữ liệu. HN là phạm vi chiến dịch; địa bàn thực do khách cung cấp. Giá tham khảo lịch sử cần được xác nhận lại trước khi lập báo giá thật.

**Truy vết.** Brief {brief['brief_id']}, plan revision {plan['revision']}. [Nguồn WF-13 và facts](../campaign-engine/workforce/acoustic-panel/approved-inputs.json) · [Phạm vi plan và digest manifest](../campaign-engine/workforce/acoustic-panel/journey.json) · [Copy và SEO đã review](../campaign-engine/workforce/acoustic-panel/landing-review.json) · [Quyết định biên tập và schema form DEV](brief-content-seo.json).
"""
    artifacts["sales.md"] = handoff.encode()
    artifacts["sources.json"] = json_bytes({"commit": BASE, "path": FOLDER.as_posix(),
        "git_blobs": BLOBS, "plan_digest": plan["digest"], "manifests": plan["manifests"],
        "status": "DEV only; archived source validity is historical",
        "files_sha256": {k: hashlib.sha256(v).hexdigest() for k, v in artifacts.items()}})
    return artifacts


if __name__ == "__main__":
    for filename, data in build().items():
        (OUT / filename).write_bytes(data)
