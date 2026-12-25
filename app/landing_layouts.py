"""Opt-in layouts for approved landing content, without remote assets."""

from html import escape
from pathlib import Path
from typing import Literal, get_args

Layout = Literal["project", "specification", "quick"]
STATIC = Path(__file__).parent / "static"


def render(layout: Layout, copy, seo, plan, projection, form, bridge):
    if layout not in get_args(Layout):
        raise ValueError("Unknown landing layout")
    vi = projection["locale"] == "vi-VN"

    def t(vietnamese, english):
        return vietnamese if vi else english

    def txt(value):
        return escape(str(value), quote=True)

    product = plan.get("sku", "")
    brand = projection.get("brand", "")
    mast = " · ".join(txt(value) for value in (brand, product) if value)
    usage = t("Ứng dụng", "Application") if plan["buyer_action"] == "rfq" else t("Dịch vụ", "Service")
    terms = t("Điều kiện áp dụng", "Applicable terms")
    benefit = f'<section class="usage"><h2>{usage}</h2><p>{txt(copy["benefit"])}</p></section>'
    commercial = copy["commercial_terms"]
    distinct = commercial.removeprefix(copy["benefit"] + "\n")
    region = projection.get("region")
    region_line = f'<p>{t("Phạm vi áp dụng", "Applicable area")}: {txt(region)}</p>' if region else ""
    facts = f'<section class="terms"><h2>{terms}</h2>{region_line}<p>{txt(distinct or commercial)}</p></section>'
    order = {"project": (benefit, facts, form), "specification": (facts, benefit, form),
             "quick": (form, facts, benefit)}
    # The long layouts put the page text before the form, so their header leads to it.
    jump = "" if layout == "quick" else f'<a href="#request">{txt(copy["call_to_action"])}</a>'
    tokens = (STATIC / "vendor/open-props/sizes.css").read_text(encoding="utf-8")
    license_text = (STATIC / "vendor/open-props/LICENSE").read_text(encoding="utf-8")
    css = (STATIC / "landing-layouts.css").read_text(encoding="utf-8")
    return f'''<!doctype html><html lang="{t("vi", "en")}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<title>{txt(seo["page_title"])}</title><meta name="description" content="{txt(seo["meta_description"])}">
<style>/* Open Props sizes · {license_text} */{tokens}{css}</style></head><body class="{layout}">
<main><div class="mast"><span>{mast}</span><small>{t("Bản thử nội bộ", "Internal preview")}</small></div>
<header><h1>{txt(copy["headline"])}</h1><p>{txt(copy["value_proposition"])}</p>{jump}</header>
<div class="panels">{''.join(order[layout])}</div></main><script>{bridge}</script></body></html>'''
