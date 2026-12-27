"""Keep the source declaration separate from optional editorial context in a Studio suggestion."""

from .c3_assets import normalized


def description_suggestions(offers, groups, controls):
    """A bare, qualified benefit would still be rejected as a duplicate description.

    Only enrich the whole field. Never overwrite surrounding prose, change evidence
    offsets or splice an extra call to action into a sentence. Acceptance remains
    an explicit edit, followed by the ordinary evidence and quality checks.
    """
    description = groups.get("seo", {}).get("meta_description", "")
    context = controls.get("seo", {}).get("meta_description", "")
    if not description or not context:
        return offers
    copy = groups.get("copy", {})
    collisions = {normalized(copy.get(field, "")) for field in ("benefit", "commercial_terms")}
    result = []
    for offer in offers:
        if (offer["field"] == "studio.seo.meta_description" and offer["reason"] == "missing_qualifier"
                and normalized(offer["proposed"]) in collisions
                and not description[:offer["start"]].strip() and not description[offer["end"]:].strip()
                and description[offer["start"]:offer["end"]] == offer["original"]):
            # Keep the complete assertion first, on its own line, as required by the evidence parser.
            replacement = offer["proposed"] + "\n" + context
            size = len(description) - (offer["end"] - offer["start"]) + len(replacement)
            if size > 5000 or normalized(context) == normalized(offer["proposed"]):
                continue
            offer = {**offer, "proposed": replacement, "includes_brief_context": True}
        result.append(offer)
    return result
