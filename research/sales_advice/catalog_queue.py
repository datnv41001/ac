"""Build a read-only Catalog work list from synthetic, QA-reviewed carton deliveries."""
from .editor_claim import ReviewerDenied, check_actor, digest, has_role, require


def catalog_followups(rows, scope, actor, grants):
    """Each row is (touchpoint reference, review desk, approved draft, current catalog).

    The caller identifies where this edition is used. Resolve authority separately
    at every receipt, even on a repeated reference to the same approved guide.
    """
    check_actor(actor, "sales", scope, grants)
    deliveries = {}
    reviewers = {}
    tasks = []
    shared = {}
    for reference, desk, draft, current in rows:
        check_actor(actor, "sales", scope, grants)
        require(isinstance(reference, str) and reference.strip() and reference not in deliveries,
                "invalid_or_duplicate_touchpoint")
        try:
            advice, reviewer = desk.receive_with_reviewer(draft, current, scope, actor, grants)
        except ReviewerDenied:
            deliveries[reference] = {"status": "DENIED"}
            continue
        reviewers[reference] = reviewer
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

    # The input iterator may change grants even as it yields its last row.
    # Recheck the QA who attested each receipt, including shared Catalog work.
    revoked = {ref for ref, qa in reviewers.items() if not has_role(qa, "qa", scope, grants)}
    if revoked:
        for ref in revoked:
            deliveries[ref] = {"status": "DENIED"}
        for task in tasks:
            task["touchpoints"] = [ref for ref in task["touchpoints"] if ref not in revoked]
        tasks = [task for task in tasks if task["touchpoints"]]
    check_actor(actor, "sales", scope, grants)
    return {"status": "DEV_INTERNAL_DRAFT", "authorization": "NONE",
            "deliveries": deliveries, "catalog_tasks": tasks}
