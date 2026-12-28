"""Opt-in, offline comparison of explicit SKU links. This is not proof of page ownership."""
import hashlib
import json
import re
from collections import defaultdict
from itertools import accumulate
from urllib.parse import urljoin, urlsplit

from .knowledge_authority import invalid


def address(raw, base=""):
    """Small public product URL vocabulary. Never return unparsed or rejected input."""
    if (not isinstance(raw, str) or not 0 < len(raw) <= 2048 or not raw.isascii()
            or re.search(r"[\x00-\x20\x7f\\#%@]", raw) or raw.startswith("//")):
        return None
    try:
        ref = urlsplit(raw)
        if ref.scheme and not ref.netloc or "//" in ref.path or not re.fullmatch(r"[\w./~-]*", ref.path):
            return None
        if "?" in raw and not re.fullmatch(r"(?:sku|variant|variant_id)=[A-Za-z0-9][A-Za-z0-9._-]{0,39}", ref.query):
            return None
        target = urlsplit(urljoin(base, raw) if base else raw)
        host, port = target.hostname, target.port
    except ValueError:
        return None
    if (target.scheme not in ("http", "https") or not host or len(host) > 253
            or port == 0 or target.netloc.endswith(":")
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in host.split("."))):
        return None
    if any(part in (".", "..") for part in target.path.split("/")):
        return None
    if port and port != {"http": 80, "https": 443}[target.scheme]:
        host += f":{port}"
    if base and (target.scheme, host) != (urlsplit(base).scheme, urlsplit(base).netloc):
        return None
    result = target._replace(netloc=host, path=target.path or "/").geturl()
    return result if len(result) <= 2048 else None


class PageURLs:
    def __init__(self, page_url):
        self.origin = address(page_url)
        if not self.origin:
            invalid("Provide a public HTTP(S) product page URL without credentials or private parameters")
        self.base = None
        self.links = []
        self.declared = defaultdict(set)
        self.shown = defaultdict(set)
        self.ambiguous = set()
        self.wrong_selector = set()
        self.count = 0

    def set_base(self, href):
        # Never let pasted markup change the trusted origin or choose between conflicting bases.
        value = address(href, self.origin)
        if not value or self.base and value != self.base:
            invalid("An unambiguous same-origin base URL is required")
        self.base = value

    def add(self, side, sku, raw):
        self.count += 1
        if self.count > 2000:
            invalid("Compare at most 2000 SKU links at a time")
        value = address(raw, self.base or self.origin)
        if value:
            query = urlsplit(value).query
            if query.startswith("sku=") and query[4:] != sku:
                self.wrong_selector.add(sku)
        side[sku].add(value)

    def declare(self, sku, node, many):
        if "url" in node:
            values = many(node["url"])
            for raw in values or [None]:
                self.add(self.declared, sku, raw.get("@id") if isinstance(raw, dict) else raw)

    def report(self, products, mismatches, advice, row, page_sha256, chunks):
        # territories() populated .near from visible data-sku and exact SKU text inside each link.
        # A surrounding card alone cannot make a generic navigation link a variant selector.
        # Count text containing a Unicode letter or number once, even when anchors are nested.
        labels = list(accumulate((any(c.isalnum() for c in text) for text, _ in chunks), initial=0))
        for element, href in self.links:
            if labels[element.first] == labels[element.last]:
                continue
            if len(element.near) == 1:
                self.add(self.shown, next(iter(element.near)), href)
            elif element.near:
                self.ambiguous.update(element.near)
        selectors = defaultdict(set)
        for sku, links in self.shown.items():
            for link in links - {None}:
                selectors[link].add(sku)
        for choices in selectors.values():
            if len(choices) > 1:
                self.ambiguous.update(choices)
        evidence = []
        for item in products:
            sku = item["sku"]
            left, right = self.shown[sku], self.declared[sku]
            visible, declared = sorted(left - {None}), sorted(right - {None})
            finding = item["url_check"] = {"page": visible, "structured_data": declared, "status": "unknown"}
            evidence.append([sku, finding])
            if None in left or None in right:
                problem = "unsafe_or_unsupported"
            elif sku in self.ambiguous or len(left) > 1 or len(right) > 1:
                problem = "ambiguous"
            elif sku in self.wrong_selector and left == right:
                problem = "ambiguous"
            elif not left or not right:
                if left or right:
                    reason = "not_on_page" if not left else "not_in_structured_data"
                    advice.append(row(sku, "url", reason, visible, declared))
                continue
            else:
                item["compared"].append("url")
                if left == right:
                    finding["status"] = "match"
                    continue
                problem = "differs"
            finding["status"] = "mismatch"
            mismatches.append(row(sku, "url", problem, visible, declared))
        payload = json.dumps([self.origin, page_sha256, evidence], sort_keys=True, separators=(",", ":"))
        return {"page_url": self.origin, "url_evidence_sha256": hashlib.sha256(payload.encode()).hexdigest()}
