"""WF-03 order evidence for parsed JSON. No prompt, property names or values are copied."""
from collections import Counter


def field_order(body, output=None):
    """Encode keys as positions in the sorted schema, independently of required[] and value equality."""
    record = {"request": None, "output": None, "status": "unavailable"}
    try:
        schema = body["response_format"]["json_schema"]["schema"]
    except (KeyError, TypeError):
        return record
    if not isinstance(schema, dict) or not isinstance(schema.get("properties"), dict):
        return record

    nested = []
    matches = True

    def visit(spec, value, path, *, template=False):
        nonlocal matches
        if not isinstance(spec, dict):
            return
        if spec.get("type") == "array":
            item = spec.get("items")
            # Scalar arrays such as source_ids have no child keys. Validation is a separate gate.
            if not isinstance(item, dict) or ("properties" not in item and item.get("type") != "array"):
                return
            if not isinstance(value, list) or not value:
                if not template and not isinstance(value, list):
                    matches = False
                visit(item, None, [*path, None], template=True)
            else:
                for index, child in enumerate(value):
                    visit(item, child, [*path, index])
            return
        props = spec.get("properties")
        if not isinstance(props, dict):
            return
        index = {key: i for i, key in enumerate(sorted(props))}
        requested = [index[key] for key in props]
        observed = [index.get(key, -1) for key in value] if isinstance(value, dict) else None
        pair = {"request": requested, "output": observed}
        if path:
            nested.append({"path": path, **pair})
        else:
            record.update(pair)
        if not template and requested != observed:
            matches = False
        for key, child in props.items():
            present = observed is not None and key in value
            visit(child, value[key] if present else None, [*path, index[key]], template=not present)

    visit(schema, output, [])
    if nested:
        record["nested"] = nested
    if record["output"] is not None:
        record["status"] = "match" if matches else "mismatch"
    return record


def order_counts(rows):
    """Old attempts have no order evidence. Never infer it from stored JSON or canonical digests."""
    counts = Counter({"match": 0, "mismatch": 0, "unavailable": 0})
    for row in rows:
        observation = row.get("field_order")
        status = observation.get("status") if isinstance(observation, dict) else None
        counts[status if status in ("match", "mismatch") else "unavailable"] += 1
    return dict(counts)
