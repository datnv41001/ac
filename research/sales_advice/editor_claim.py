"""Synthetic DEV editorial handoff. Actors and grants come from the lab operator."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import re

from . import advice as engine
from .carton_assets import compose, digest, render_page, snapshot, source_bindings


class Refused(ValueError):
    pass


class ReviewerDenied(Refused):
    """The reviewer of this edition no longer holds the scoped QA grant."""


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def has_role(actor, role, scope, grants):
    grant = grants.get(actor, {})
    return role in grant.get("roles", ()) and grant.get("scope") == scope


def check_actor(actor, role, scope, grants):
    require(has_role(actor, role, scope, grants), "role_denied")


def supported_copy(text, advice):
    """Allow an unchanged Sales reply or a bounded rewrite from complete source clauses."""
    if text == advice["customer_reply"]:
        return True
    facts = [c["text"] for c in advice["claims"]]
    if not facts:
        return False
    lines = text.split("\n")
    if lines[0] not in ("Quy cách đã đối chiếu", "Thông tin trên bảng kê"):
        return False
    if Counter(lines[1:1 + len(facts)]) != Counter(facts):
        return False
    closing = list(advice["missing"])
    if closing:
        # This particular next step applies only if Catalog is the decision owner.
        if {action["role"] for action in advice["next_actions"]} != {"catalog_owner"}:
            return False
        closing.append("Vui lòng đối chiếu nhãn và bảng kê của đúng lô.")
    return lines[1 + len(facts):] == closing


def payload_hashes(draft):
    return {"text": digest(draft["text"]), "content": digest(draft["content"]),
            "html": sha256(draft["html"]).hexdigest()}


class ReviewDesk:
    """One work order in memory, with the latest edition and QA held outside the delivery."""

    def __init__(self, document_id, product, scope):
        require(bool(document_id and product) and set(scope) == {"tenant", "client", "brand"}
                and all(scope.values()), "invalid_work_order")
        self._document = document_id
        self._product = product
        self._scope = dict(scope)
        self._revision = 0
        self._head = None
        self._approval = None

    @property
    def approval(self):
        return deepcopy(self._approval)

    def submit(self, catalog, scope, text, parent, actor, grants):
        require(scope == self._scope, "scope_changed")
        check_actor(actor, "editor", scope, grants)
        require(parent == self._head, "stale_parent")
        require(isinstance(text, str) and bool(text.strip()), "empty_copy")
        catalog_hash = snapshot(catalog, scope)
        require(catalog["locale"] == "vi-VN", "unsupported_locale")
        question = engine.norm(catalog["question"])
        identifiers = {word.rstrip(".") for word in re.findall(engine.SKU_CODE, question)}
        require(engine.norm(self._product) in identifiers, "product_changed")
        require("thùng hỗn hợp" in question or any(engine.carton_field(r)[0] for r in catalog["records"]),
                "outside_carton_study")
        advice = engine.advise(catalog)
        bindings = source_bindings(catalog, advice)
        require(all(s["sku"] == self._product for claim in bindings for s in claim["sources"]),
                "product_changed")
        content = compose(catalog, advice, self._product, editor_text=text)
        # A native field filter can withhold a proposal. Keep the current edition intact.
        require(content["buyer_copy"].get("value_proposition") == text
                and content["seo_fields"].get("meta_description") == " ".join(text.split()),
                "native_preview_differs")
        draft = {"text": text, "content": content, "html": render_page(content, self._product)}
        edition = {"schema": "amc.dev.carton-editorial/1", "document": self._document,
                   "product": self._product, "scope": dict(scope), "editor": actor,
                   "parent": parent, "revision": self._revision + 1,
                   "catalog_sha256": catalog_hash, "bindings": bindings,
                   "payload": payload_hashes(draft)}
        draft["edition"] = edition
        self._head = digest(edition)
        self._revision = edition["revision"]
        self._approval = None
        return draft

    def _current(self, draft, catalog, scope):
        require(scope == self._scope, "scope_changed")
        edition = draft["edition"]
        require(digest(edition) == self._head, "stale_edition")
        require(snapshot(catalog, scope) == edition["catalog_sha256"], "catalog_changed")
        require(payload_hashes(draft) == edition["payload"], "delivery_changed")
        advice = engine.advise(catalog)
        require(source_bindings(catalog, advice) == edition["bindings"], "source_binding_changed")
        return advice

    def approve(self, draft, catalog, scope, actor, grants):
        advice = self._current(draft, catalog, scope)
        check_actor(actor, "qa", scope, grants)
        require(actor != draft["edition"]["editor"], "self_review")
        require(supported_copy(draft["text"], advice), "copy_not_grounded")
        self._approval = {"qualification": "synthetic_dev_qa", "reviewer": actor,
                          "edition_sha256": self._head, "revision": self._revision}
        return self.approval

    def receive(self, draft, catalog, scope, actor, grants):
        advice, _ = self.receive_with_reviewer(draft, catalog, scope, actor, grants)
        return advice

    def receive_with_reviewer(self, draft, catalog, scope, actor, grants):
        """Return the approving identity to coordinators that recheck a batch at delivery."""
        advice = self._current(draft, catalog, scope)
        check_actor(actor, "sales", scope, grants)
        approval = self._approval
        require(approval is not None and approval["edition_sha256"] == self._head,
                "approval_missing")
        reviewer = approval["reviewer"]
        if not has_role(reviewer, "qa", scope, grants):
            raise ReviewerDenied("role_denied")
        return dict(advice, customer_reply=draft["text"]), reviewer
