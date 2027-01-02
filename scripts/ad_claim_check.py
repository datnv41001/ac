"""Measure which advertising sentences that need proof a word rule misses, and which harmless ones it stops (proposal G-17).

One AI wrote the sentences, the labels and the candidate rule. The numbers compare a rule with our reading of Thông tư 12/2026/TT-BVHTTDL,
Điều 3 khoản 1. They do not say what the law covers, and no lawyer has read the labels.

  python -X utf8 scripts/ad_claim_check.py tuning [--show]
  python -X utf8 scripts/ad_claim_check.py holdout

The rule in use is app/workforce_evidence.py (frozen). The candidate below lives here only: no screen and no check of the product uses it.
The labels were committed before the candidate (5c846fbb, then ddaf4411, 41 seconds apart): Git shows the order, not what the author had in mind.
The held-out part was written by a separate agent told to open no other file; that is our statement, nobody else can check it. The team
ran it once and kept the result; the reviewer repeated it unchanged and got the same totals. By now it is a regression check, not unseen data.
Known limit, left as it is because the held-out part has been seen: of each pattern only the first hit in a sentence is read, so a denied hit
hides a later one ("không phải tốt nhất, nhưng bền nhất")."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import text_hygiene  # noqa: E402
from app.workforce_evidence import assess  # noqa: E402

CASES = ROOT / "tests" / "evaluation" / "ad-claims"

# Words that assert the lead, one of a kind, or absoluteness. What stands around them decides whether the product is meant.
CLAIMS = (
    r"\b(?!(?:ít|thứ|thống|hợp|đồng|duy|độc|mới|sớm)\b)\w+ nhất\b(?! (?:là|định|thiết|trí|quán|\d))",
    r"(?<!mã )(?<!ngày )(?<!lần )\bduy nhất\b(?! (?:trong ngày|trong tuần|trong tháng|hôm nay|ngày|vào|từ|một lần|1 lần))",
    r"(?<!ở )(?<!tại )(?<!lô )(?<!nhà )(?<!bước )(?<!mục )(?<!phòng )\bsố (?:1|một)\b(?! (?:đường|phố|ngõ|ngách))",
    r"\bhàng đầu\b(?! tiên)", r"\bdẫn đầu\b", r"\btop ?1\b", r"\bno\. ?1\b", r"#1\b", r"\bnumber one\b", r"\bthe best\b", r"\bbest (?:of|in)\b", r"\bbest.in.class\b", r"\btop.quality\b",
    r"\bđộc nhất\b", r"\bđộc quyền\b", r"\bcó một không hai\b", r"\bvô địch\b", r"\b(?:không|ko) (?:có )?đối thủ\b",
    r"\btuyệt đối\b", r"\bvĩnh viễn\b", r"\bdứt điểm\b", r"\bkhông bao giờ\b", r"\b(?:sạch|hiệu quả|khỏi|an toàn|thành công) 100 ?%",
)
DENIED = r"\b(?:không|chưa|đừng|chẳng|ko)\b(?:\W+\w+){0,8}\W*$"
ASKED = r"\b(?:nào|sao|gì)\b[^.!?]*\?"


def bare(text):
    """Without accents: how many people type."""
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).replace("đ", "d")


def kinds(text):
    claims = assess({"sections": {"body": text_hygiene.comparable(text)}, "source_ids": []}, {})["claims"]
    return {kind for claim in claims for kind in claim["categories"]}


def current(text):
    return bool(kinds(text))


def candidate(text):
    for sentence in re.split(r"(?<=[.!?;])\s+|\n+", text_hygiene.comparable(text).casefold()):
        # A sentence typed without accents is read against the rule without accents.
        plain = bare(sentence) == sentence
        shape = bare if plain else str
        if re.search(shape(ASKED), sentence):
            continue
        for pattern in CLAIMS:
            found = re.search(shape(pattern), sentence)
            if found and not re.search(shape(DENIED), sentence[:found.start()]):
                return True
    # Price words, endorsements and guarantees stay with the rule in use; only its words of superiority are replaced.
    return bool(kinds(text) - {"superiority"})


def load(split):
    return json.loads((CASES / f"{split}-v1.json").read_text(encoding="utf-8"))


def measure(cases, rule):
    need, harmless = ([c for c in cases if c["label"] == label] for label in ("needs_proof", "harmless"))
    missed, stopped = [c["id"] for c in need if not rule(c["text"])], [c["id"] for c in harmless if rule(c["text"])]
    return {"needs_proof": len(need), "missed": len(missed), "harmless": len(harmless), "stopped": len(stopped), "missed_ids": missed, "stopped_ids": stopped}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("split", choices=("tuning", "holdout"))
    parser.add_argument("--show", action="store_true", help="print the sentences behind the counts")
    args = parser.parse_args(argv)
    cases = load(args.split)
    texts = {c["id"]: c["text"] for c in cases}
    for name, rule in (("current", current), ("candidate", candidate)):
        row = measure(cases, rule)
        print(f"{name}: missed {row['missed']} of {row['needs_proof']}, stopped {row['stopped']} of {row['harmless']} harmless")
        if args.show:
            for key in ("missed_ids", "stopped_ids"):
                for case in row[key]:
                    print(f"  {key[:-4]} {case} {texts[case]}")


if __name__ == "__main__":
    main()
