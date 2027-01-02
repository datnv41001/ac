"""C5 · Every rule of a platform in catalog/platform-rules.json says where and when a person read it, and when it has to be read again."""
import re
from datetime import date, timedelta
from typing import get_args
from urllib.parse import urlsplit

import pytest

from app.post_board import Channel
from app.post_check import MEASURED, RULES

OFFICIAL = {"facebook": ("facebook.com", "meta.com"), "instagram": ("facebook.com", "instagram.com", "meta.com"), "tiktok": ("tiktok.com",), "youtube": ("google.com",),
            "zalo": ("zalo.me",), "linkedin": ("linkedin.com",), "website": ("google.com",)}


def test_every_channel_of_the_board_has_rules_and_every_rule_its_own_name():
    assert {r["channel"] for r in RULES} == set(get_args(Channel)) == set(OFFICIAL)
    assert len({r["id"] for r in RULES}) == len(RULES) and all(r["id"].startswith(r["channel"] + "-") for r in RULES)


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r["id"])
def test_a_rule_has_its_idea_a_short_quote_an_official_address_and_both_dates(rule):
    assert set(rule) - {"max"} == {"id", "channel", "topic", "idea", "quote", "url", "read_on", "reread_on"}
    assert re.search("[à-ỹđ]", rule["idea"]) and 0 < len(rule["quote"].split()) < 15
    address = urlsplit(rule["url"])
    assert address.scheme == "https" and any(address.hostname == host or address.hostname.endswith("." + host) for host in OFFICIAL[rule["channel"]])
    read, again = date.fromisoformat(rule["read_on"]), date.fromisoformat(rule["reread_on"])
    assert read <= date.today() + timedelta(days=1) and timedelta(0) < again - read <= timedelta(days=120)


@pytest.mark.parametrize("rule", [r for r in RULES if "max" in r or r["topic"] in MEASURED], ids=lambda r: r["id"])
def test_a_limit_a_machine_counts_is_the_number_in_the_quote_and_in_the_idea(rule):
    assert rule["topic"] in MEASURED and isinstance(rule["max"], int)
    for text in (rule["quote"], rule["idea"]):
        assert str(rule["max"]) in re.findall(r"\d+", re.sub(r"(?<=\d)[.,](?=\d{3})", "", text)), text
