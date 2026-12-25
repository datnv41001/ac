"""Characters a reader cannot see. A hidden character or an odd space inside «tốt nhất» hides the claim from a text rule but not from
the customer. `hidden` names such characters for a person; `comparable` is the copy a rule reads. The text itself is never changed.

Not covered: look-alike letters of another alphabet, a claim split by a real line break, and words written without their accents."""
import re
import unicodedata

LIMIT = 20

# Unicode Default_Ignorable_Code_Point outside category Cf: joiners and fillers, variation selectors, the rest of the Tags block.
IGNORABLE = re.compile("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2065\u3164\ufe00-\ufe0f\uffa0\ufff0-\ufff8\U000e0000-\U000e0fff]")
# Category Cf, but drawn on the page: number and verse signs of Arabic, Syriac and Kaithi.
DRAWN = re.compile("[\u0600-\u0605\u06dd\u070f\u0890\u0891\u08e2\U000110bd\U000110cd]")
# These two are drawn as an empty space, so a rule must read a space there. The Braille blank is an ordinary space for a reader.
FILLERS = "\u3164\uffa0"
SPACES = re.compile("(?:[^\\S\n]|\u2800)+")

PICTURE = ("[\u00a9\u00ae\u203c\u2049\u2122\u2139\u2190-\u21ff\u2300-\u23ff\u24c2\u25a0-\u27bf\u2934\u2935\u2b00-\u2bff"
           "\u3030\u303d\u3297\u3299\U0001f000-\U0001faff]")
PART = PICTURE + "[\U0001f3fb-\U0001f3ff]?[\ufe0e\ufe0f]?"


def _tags(letters):
    return "".join(chr(0xE0000 + ord(c)) for c in letters) + "\U000e007f"


# Hidden characters with a job. Only England, Scotland and Wales have a flag made of tags: any other tag text is drawn as a black flag.
NEEDED = re.compile(
    "\U0001f3f4(?:" + "|".join(map(_tags, ("gbeng", "gbsct", "gbwls"))) + ")"
    "|[0-9#*]\ufe0f\u20e3"
    f"|{PART}(?:\u200d{PART})*"
    # One joiner after a letter of the Arabic, Indic, Myanmar, Khmer or Mongolian scripts is spelling.
    "|(?<=[\u0620-\u0dff\u1000-\u109f\u1780-\u18af])[\u200c\u200d]"
)


def _positions(text):
    needed = {i for match in NEEDED.finditer(text) for i in range(*match.span())}
    return [
        i for i, c in enumerate(text)
        if i not in needed and not c.isspace()
        and (IGNORABLE.match(c) or unicodedata.category(c) in ("Cf", "Cc") and not DRAWN.match(c))
    ]


def hidden(text):
    """`position` counts the characters (code points) of the text as it is stored, from 1. At most LIMIT items; `total` counts all."""
    found = _positions(text)
    items = [{"position": i + 1, "code": f"U+{ord(text[i]):04X}", "name": unicodedata.name(text[i], "UNNAMED CHARACTER")} for i in found[:LIMIT]]
    return {"total": len(found), "items": items}


def comparable(text, gap=""):
    """For matching only: never store it, show it as the text or compute a digest from it. No NFKC and no letter folding, so «½» stays.
    `gap` takes the place of a hidden character: with " " it is read as standing between two words."""
    drop = set(_positions(text))
    seen = "".join(" " if c in FILLERS else gap if i in drop else c for i, c in enumerate(text))
    return unicodedata.normalize("NFC", SPACES.sub(" ", seen.replace("\r\n", "\n")))
