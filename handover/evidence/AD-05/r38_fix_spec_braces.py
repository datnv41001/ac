"""Run 38: path parameters in route names (`{role}`, `{pid}`, …) are not template fields; the closing tool fills every
string with `format_map`, so they must be written with doubled braces to render as the single braces the documents use.
Usage: r38_fix_spec_braces.py <spec json> [--write]   (without --write it only reports)"""
import json
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
write = "--write" in sys.argv
PARAMETERS = ("campaign_id", "role", "pid", "ident", "did")
PATTERN = re.compile(r"(?<!\{)\{(" + "|".join(PARAMETERS) + r")\}(?!\})")


def fix(node):
    """Doubles the braces of every path parameter in every string of the spec; other fields ({X[...]}, {T[...]}) stay."""
    if isinstance(node, dict):
        return {key: fix(value) for key, value in node.items()}
    if isinstance(node, list):
        return [fix(value) for value in node]
    if isinstance(node, str):
        return PATTERN.sub(lambda match: "{{" + match.group(1) + "}}", node)
    return node


class Hole(dict):
    """A field the tool supplies (D, P, L, …): shown as «name» or, with an index, as «name[index]»."""

    def __missing__(self, key):
        return "«" + self.get("_name", "") + "[" + key + "]»"

    def __str__(self):
        return "«" + self.get("_name", "") + "»"


class Show(dict):
    """A stand-in for the tool's names: known maps get real values, every other field is shown between « »."""

    def __missing__(self, key):
        return Hole(_name=key)


spec = json.loads(path.read_text(encoding="utf-8"))
fixed = fix(spec)
changed = sum(1 for _ in PATTERN.finditer(json.dumps(spec, ensure_ascii=False)))
names = Show(T={"run": spec["run"], "today": "today"}, X=spec["facts"])
left, fields = [], set()


def render(node, where):
    if isinstance(node, dict):
        for key, value in node.items():
            render(value, where + "." + str(key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            render(value, where + "[" + str(index) + "]")
    elif isinstance(node, str):
        out = node.format_map(names)
        for match in re.finditer(r"«([^»]+)»", out):
            fields.add(match.group(1).split("[")[0])
            left.append((where, match.group(0)))
        for match in re.finditer(r"\{[a-z_]+\}", out):
            if match.group(0)[1:-1] not in PARAMETERS:
                left.append((where, "UNRENDERED " + match.group(0)))


render(fixed, "spec")
print("path parameters doubled:", changed)
print("fields outside T and X (the tool supplies them):", sorted(fields))
print("unexpected leftovers:", left)
if write:
    path.write_text(json.dumps(fixed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
    print("written")
else:
    print("nothing written")
