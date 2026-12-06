"""Build a read-only Catalog work list from synthetic, QA-reviewed carton deliveries."""
from .editor_claim import check_actor, digest, require


def catalog_followups(rows, scope, actor, grants):
    """Each row is (touchpoint reference, review desk, approved draft, current catalog).

    The caller identifies where this edition is used. Resolve authority separately
    at every receipt, even on a repeated reference to the same approved guide.
    """
    check_actor(actor, "sales", scope, grants)
    deliveries = {}
    tasks = []
    shared = {}
    for reference, desk, draft, current in rows:
        require(isinstance(reference, str) and reference.strip() and reference not in deliveries,
                "invalid_or_duplicate_touchpoint")
        advice = desk.receive(draft, current, scope, actor, grants)
        edition = draft["edition"]
        edition_hash = digest(edition)
        deliveries[reference] = {"edition_sha256": edition_hash, "advice": advice}
        lots = {(row["sku"], row["scope"]) for row in current["records"]}
        shareable = advice["decision"] == "PARTIAL" and len(lots) == 1
        for action in advice["next_actions"]:
            if action["role"] != "catalog_owner":
                continue
            # Edition binds the document, buyer question, scope, source revisions
            # and reviewed copy. Action includes the precise condition for resuming.
            key = (edition_hash, digest(action))
            if shareable and key in shared:
                shared[key]["touchpoints"].append(reference)
                continue
            task = {"document": edition["document"], "revision": edition["revision"],
                    "product": edition["product"], "scope": dict(scope),
                    "source_scopes": sorted(lot for sku, lot in lots if shareable and sku == edition["product"]),
                    "edition_sha256": edition_hash, "action": action.copy(), "touchpoints": [reference]}
            tasks.append(task)
            if shareable:
                shared[key] = task
    return {"status": "DEV_INTERNAL_DRAFT", "authorization": "NONE",
            "deliveries": deliveries, "catalog_tasks": tasks}
