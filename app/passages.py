"""Where a passage of one text is in a later version of that text. The passage is known by its words, by what stands around them and by its lines
in the old text, never by its position alone. When it cannot be told apart, it is reported as changed or gone, not as found."""
from collections import Counter
from functools import lru_cache
import re

from .review_changes import compare

CONTEXT = 64
PAIRS = 2500
REPEATS = 400  # a single letter in a long paragraph is not looked for
compared = lru_cache(maxsize=64)(compare)  # the points of one version ask for the same two texts


def _glued(text, start, end):
    """Whether the words go on beyond the passage: «20» is not found inside «200» or «20.000»."""
    return bool(re.search(r"\w[.,]?\Z", text[max(0, start - 2):start]) and text[start].isalnum()), bool(
        re.match(r"[.,]?\w", text[end:end + 2]) and text[end - 1].isalnum())


def _hits(text, quote, glued):
    """The places of the quote, or None when it is in the text too often to tell them apart."""
    found, at, seen = [], text.find(quote), 0
    while at >= 0:
        seen += 1
        if seen > REPEATS:
            return None
        if _glued(text, at, at + len(quote)) == glued:
            found.append(at)
        at = text.find(quote, at + 1)
    return found


def _alike(old, at, new, to, size):
    """How many characters before and after the two places are the same."""
    before = after = 0
    while before < CONTEXT and min(at, to) > before and old[at - 1 - before] == new[to - 1 - before]:
        before += 1
    while after < CONTEXT and at + size + after < len(old) and to + size + after < len(new) and old[at + size + after] == new[to + size + after]:
        after += 1
    return before + after


def _find(old, at, quote, glued, new):
    """The place of the marked words in the new lines, or None when another passage of the old lines fits that place as well or better."""
    olds, news = _hits(old, quote, glued), _hits(new, quote, glued)
    if not news or olds is None:
        return None
    best = max(news, key=lambda to: _alike(old, at, new, to, len(quote)))
    mine = _alike(old, at, new, best, len(quote))
    rival = max((_alike(old, other, new, best, len(quote)) for other in olds if other != at), default=-1)
    return best if mine > rival or mine == rival and len(news) >= len(olds) else None


@lru_cache(maxsize=64)
def _owners(old_lines, new_lines):
    """For each new line the number of the old line it shares most words with, -1 when it is like none of them, None when it is blank."""
    olds, owners = [Counter(line.split()) for line in old_lines], []
    for line in new_lines:
        words = Counter(line.split())
        likeness = [2 * (words & old).total() / max(1, words.total() + old.total()) for old in olds]
        best = max(likeness)
        owners.append(None if not words else likeness.index(best) if best >= .5 else -1)
    return owners


def _successors(old_lines, mine, new_lines):
    """The new lines [from, to) that took the place of the old lines `mine`, when a changed block holds other old lines too. Each new line follows
    the old line it shares most words with; a line like none of them was written anew and stands for a marked line without a follower."""
    if len(old_lines) == len(mine) or len(old_lines) * len(new_lines) > PAIRS:
        return 0, len(new_lines)
    owners = _owners(tuple(old_lines), tuple(new_lines))
    kept = [n for n, owner in enumerate(owners) if owner in mine] or [n for n, owner in enumerate(owners) if owner == -1]
    return (kept[0], kept[-1] + 1) if kept else (0, 0)


def place(old, start, end, new):
    """{state, line, before, after}: the full lines the passage stood in and the lines that are there now. `here`: the same words at their place;
    `changed`: other text took their place; `moved`: the same words in lines that are new elsewhere; `gone`: nothing is left of them."""
    quote, glued = old[start:end], _glued(old, start, end)
    old_lines, new_lines = old.split("\n"), new.split("\n")
    first, last = old.count("\n", 0, start), old.count("\n", 0, end - 1)
    blocks = [(b["before_line"] - 1, b["before_line"] - 1 + len(b["before"]), b["after_line"] - 1, b["after_line"] - 1 + len(b["after"]))
              for b in compared(old, new)]

    def shifted(line):
        return line + sum((j2 - j) - (i2 - i) for i, i2, j, j2 in blocks if i2 <= line)

    def found(state, at, until):
        return {"state": state, "line": at + 1 if until > at else None, "before": old_lines[first:last + 1], "after": new_lines[at:until]}

    touched = [b for b in blocks if b[0] <= last and b[1] > first]
    if not touched:
        return found("here", shifted(first), shifted(last) + 1)
    (i, _, j, _), (_, i2, _, j2) = touched[0], touched[-1]
    low, at = (i, j) if i <= first else (first, shifted(first))
    high, until = (i2, j2) if i2 > last else (last + 1, shifted(last) + 1)
    region = "\n".join(new_lines[at:until])
    to = _find("\n".join(old_lines[low:high]), start - len("\n".join(old_lines[:low])) - (low > 0), quote, glued, region)
    if to is not None:
        line = at + region.count("\n", 0, to)
        return found("here", line, line + last - first + 1)
    elsewhere = [(j, "\n".join(new_lines[j:j2]), hit) for b in blocks if b not in touched for j, j2 in [b[2:]]
                 for hit in _hits("\n".join(new_lines[j:j2]), quote, glued) or ()]
    if len(elsewhere) == 1 and len(_hits(old, quote, glued) or ()) == 1:
        j, text, hit = elsewhere[0]
        line = j + text.count("\n", 0, hit)
        return found("moved", line, line + last - first + 1)
    start, stop = _successors(old_lines[low:high], range(first - low, last - low + 1), new_lines[at:until])
    return found("changed", at + start, at + stop) if "".join(new_lines[at + start:at + stop]).strip() else found("gone", 0, 0)
