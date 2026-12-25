"""List every installed, pinned and vendored third-party component as CycloneDX 1.7 JSON, offline, and refuse what must not ship.

  python -X utf8 -m scripts.sbom --out sbom.json
Exit 0: clean. Exit 1: one PROBLEM line per reason on stderr; the list is written all the same. Exit 2: an input cannot be read
or the list cannot be written.
After a pin changes, one person with network access runs --refresh-advisories; it sends public package names and versions only.
"""

import argparse
import datetime
import hashlib
from importlib import metadata
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
import uuid

OSV = "https://api.osv.dev/v1/query"
VENDORED = re.compile(r"(^|/)(vendor|vendors|third_party|node_modules)/|\.(ttf|otf|eot|woff2?|wasm|min\.m?js|min\.css)$", re.I)
REQUIREMENT = re.compile(r"([A-Za-z0-9][\w.-]*)(?:\[[^\]]*\])?\s*((?:(?:==|>=|<=|!=|<|>)\s*[\w.!+]+\s*,?\s*)*)")
VERSION = re.compile(r"v?(?:(\d+)!)?(\d+(?:\.\d+)*)(?:[-_.]?(alpha|beta|a|b|c|rc|post)[-_.]?(\d*))?(?:\.?(dev)(\d*))?(?:\+([\w.]+))?")
STAGES = {"a": -3, "alpha": -3, "b": -2, "beta": -2, "c": -1, "rc": -1, "post": 1}
UNKNOWN, FORBIDDEN, OK = "no known licence", "forbidden licence", "ok"


def plain(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def order(version):
    """Sort key of a version (PEP 440). An unreadable version is an error, never a pass."""
    found = VERSION.fullmatch(version.strip().lower())
    if not found:
        raise ValueError(f"cannot read the version {version!r}")
    epoch, release, stage, number, dev, dev_number, local = found.groups()
    release = tuple(int(part) for part in re.sub(r"(\.0+)+$", "", release).split("."))
    level = STAGES[stage] if stage else -4 if dev else 0
    return int(epoch or 0), release, level, int(number or 0), not dev, int(dev_number or 0), local or ""


def allows(spec, version):
    for operator, wanted in re.findall(r"(==|>=|<=|!=|<|>)\s*([\w.!+]+)", spec):
        have, limit = order(version), order(wanted)
        if not {"==": have == limit, "!=": have != limit, ">=": have >= limit, "<=": have <= limit, ">": have > limit,
                # 10.0rc1 is not below 10
                "<": have < limit and not (have[:2] == limit[:2] and limit[2] == 0)}[operator]:
            return False
    return True


def read_pins(files):
    pins, waiting, seen = {}, list(files), set()
    while waiting:
        path = waiting.pop(0).resolve()
        if path in seen:
            continue
        seen.add(path)
        for line in path.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"(^|\s)#.*", "", line).strip()
            if include := re.fullmatch(r"-[rc]\s+(\S+)", line):
                waiting.append(path.parent / include[1])
            elif line:
                found = REQUIREMENT.fullmatch(line)
                if not found:
                    raise ValueError(f"cannot read the requirement {line!r} in {path.name}")
                pins.setdefault(plain(found[1]), []).append((found[1], re.sub(r"\s", "", found[2])))
    if not pins:
        raise ValueError("no requirement found")
    return pins


def exact_pin(specs):
    return next((found[1] for found in (re.search(r"==([^,]+)", spec) for spec in specs) if found), None)


def judge(text, policy):
    """The verdict on one licence statement and its canonical text. AND needs every part, OR needs one.

    An expression with brackets is not taken apart: it is unknown until a person adds it to "names" as a whole.
    """
    names = {key.lower(): value for key, value in policy["names"].items()} | {key.lower(): key for key in policy["allowed"]}
    text = " ".join(text.split())
    if text.lower() in names:
        return OK, names[text.lower()]
    choices = [[names.get(part.strip().lower()) for part in choice.split(" AND ")] for choice in text.split(" OR ")]
    if any(all(choice) for choice in choices):
        return OK, text
    return FORBIDDEN if any(re.search(rule, text, re.I) for rule in policy["forbidden"]) else UNKNOWN, text


def licence_of(meta, policy):
    """Every statement in the metadata must be acceptable: a 'License: MIT' beside a GPL classifier is not a pass."""
    kinds = [c.split(" :: ")[-1] for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    judged = [judge(kind, policy) for kind in kinds if kind != "OSI Approved"]
    for text in reversed((meta.get_all("License-Expression") or []) + (meta.get_all("License") or [])):
        title, *body = text.strip().splitlines() or [""]
        verdict = judge(title, policy)
        if body and judge(text, policy)[0] == FORBIDDEN:
            verdict = FORBIDDEN, title
        if title:
            judged.insert(0, verdict)
    verdicts = [verdict for verdict, _ in judged] or [UNKNOWN]
    return next((bad for bad in (FORBIDDEN, UNKNOWN) if bad in verdicts), OK), [text for _, text in judged] or ["unknown"]


def licence_field(text, policy):
    if re.search(r" (AND|OR) ", text) and judge(text, policy)[0] == OK:
        return [{"expression": text}]
    return [{"license": {"id" if text in policy["allowed"] else "name": text}}]


def origin_of(dist, name, version):
    """Where the package came from. A direct address (PEP 610) is reduced so that no user, token or local folder leaks."""
    direct = json.loads(dist.read_text("direct_url.json") or "null")
    if not direct:
        return f"https://pypi.org/project/{name}/{quote(version)}/", False
    parts = urlsplit(direct["url"])
    if parts.scheme == "file":
        return "file:" + quote(parts.path.rstrip("/").split("/")[-1]), True
    return f"{parts.scheme}://{parts.hostname}{parts.path}", True


def package(name, version, licences, origin, pin, installed):
    ref = f"pkg:pypi/{plain(name)}@{quote(version, safe='')}"
    return {"type": "library", "bom-ref": ref, "name": name, "version": version, "licenses": licences, "purl": ref,
            "externalReferences": [{"type": "distribution", "url": origin}],
            "properties": [{"name": "amc:pin", "value": pin or "none"}, {"name": "amc:installed", "value": str(installed).lower()}]}


def packages(pins, sites, policy, advisories):
    components, problems, notes, hits, rows = {}, [], [], {}, []
    for dist in metadata.distributions(path=sites) if sites else metadata.distributions():
        name, version = dist.metadata["Name"], dist.metadata["Version"]
        if not name or not version:
            raise ValueError(f"an installed package has no name or version in its metadata: {getattr(dist, '_path', Path()).name}")
        rows.append((name, version, dist))
    present = {plain(name) for name, _, _ in rows}
    for key in pins.keys() - present:
        name, specs = pins[key][0][0], [spec for _, spec in pins[key]]
        rows.append((name, exact_pin(specs) or specs[0] or "any", None))
    for name, version, dist in sorted(rows, key=lambda row: (plain(row[0]), row[1])):
        key, specs = plain(name), [spec for _, spec in pins.get(plain(name), []) if spec]
        exact, say, wrong = exact_pin(specs), f"{name} {version}: ", None
        if dist is None:
            problems.append(say + f"differs from the pin {exact and '==' + exact or version}: not installed")
            component = package(name, version, licence_field("unknown", policy), f"https://pypi.org/project/{key}/", ",".join(specs), False)
        else:
            verdict, texts = licence_of(dist.metadata, policy)
            if verdict != OK:
                problems.append(say + f"{verdict} ({'; '.join(texts)[:120]})")
            origin, direct = origin_of(dist, key, version)
            wrong = next((spec for spec in specs if not allows(spec, version)), None)
            if wrong:
                problems.append(say + f"differs from the pin {wrong}")
            elif direct and specs:
                problems.append(say + f"differs from the pin {exact and '==' + exact or specs[0]}: not installed from the package index")
            component = package(name, version, licence_field(texts[0], policy), origin, ",".join(specs), True)
        for number, entry in enumerate(advisories["advisories"] if (dist or exact) and component["bom-ref"] not in components else ()):
            if plain(entry["package"]) == key and (order(version) in map(order, entry["versions"]) or any(
                    order(start) <= order(version) and (end is None or order(version) < order(end)) for start, end in entry["ranges"])):
                fix = "fixed in " + ", ".join(entry["fixed"]) if entry["fixed"] else "no fixed version known"
                problems.append(say + f"advisory {entry['id']} ({', '.join(entry['aliases'])}), {entry['severity']}, {fix}")
                hits.setdefault(number, {
                    "id": entry["id"], "source": {"name": "OSV", "url": f"https://osv.dev/vulnerability/{entry['id']}"},
                    "ratings": [{"severity": entry["severity"]}], "description": entry["summary"], "recommendation": fix,
                    "affects": []})["affects"].append({"ref": component["bom-ref"]})
        if exact and not wrong and advisories["checked"].get(key) != exact:
            problems.append(say + f"the advisory file of {advisories['checked_on']} does not cover this pinned version")
        elif not exact:
            notes.append(say + ("pinned to a range" if specs else "not pinned") + ", not covered by the advisory file")
        components.setdefault(component["bom-ref"], component)
    return list(components.values()), problems, notes, list(hits.values())


def digest(path):
    """SHA-256; text is hashed with LF so that a Windows checkout gives the same value."""
    data = path.read_bytes()
    return hashlib.sha256(data if b"\0" in data else data.replace(b"\r\n", b"\n")).hexdigest()


def vendored(root, policy):
    components, problems, recorded = [], [], set()
    for item in policy["vendored"]:
        say, parts = f"{item['name']} {item['version']}: ", []
        verdict, text = judge(item["licence"], policy)
        if verdict != OK:
            problems.append(say + f"{verdict} ({text})")
        for name, wanted in item["files"].items():
            recorded.add(name)
            have = digest(root / name) if (root / name).is_file() else None
            if have != wanted:
                problems.append(say + f"differs from the pin: {name} is {'changed' if have else 'missing'}")
            if have:
                parts.append({"type": "file", "name": name, "hashes": [{"alg": "SHA-256", "content": have}]})
        components.append({"type": "library", "bom-ref": f"vendored:{item['name']}", "name": item["name"], "version": item["version"],
                           "licenses": licence_field(text, policy), "externalReferences": [{"type": "vcs", "url": item["origin"]}],
                           "components": parts})
    for path in sorted((root / "app").rglob("*")):
        name = path.relative_to(root).as_posix()
        if VENDORED.search(name) and name not in recorded and path.is_file():
            problems.append(f"{name}: no known licence, no record in scripts/sbom_policy.json")
    return components, problems


def refresh(pins, target):
    """Ask OSV once per exact pin and store what names it. Records of one weakness under two ids become one."""
    exact = {key: found for key, rows in sorted(pins.items()) if (found := exact_pin([spec for _, spec in rows]))}
    kept = []
    for name, version in exact.items():
        query = {"version": version, "package": {"name": name, "ecosystem": "PyPI"}}
        with urlopen(Request(OSV, json.dumps(query).encode(), {"Content-Type": "application/json"}), timeout=30) as reply:
            body = json.load(reply)
        if body.get("next_page_token"):
            raise ValueError(f"the answer for {name} has more than one page")
        for record in sorted(body.get("vulns", []), key=lambda item: not item["id"].startswith("GHSA")):
            ranges, versions = [], []
            for part in record.get("affected", []):
                if plain(part.get("package", {}).get("name", "")) != name:
                    continue
                versions += [version] if version in part.get("versions", []) else []
                for events in (item["events"] for item in part.get("ranges", []) if item["type"] == "ECOSYSTEM"):
                    start = None
                    for event in events:
                        if "fixed" in event and start is not None:
                            ranges.append([start, event["fixed"]])
                        start = event.get("introduced")
                    if start is not None:
                        ranges.append([start, None])
            severity = record.get("database_specific", {}).get("severity", "unknown").lower()
            entry = {"id": record["id"], "aliases": sorted(record.get("aliases", [])), "package": name,
                     "severity": {"moderate": "medium"}.get(severity, severity), "summary": record.get("summary", ""),
                     "fixed": [end for start, end in ranges if end and order(start) <= order(version) < order(end)],
                     "versions": versions or [version], "ranges": ranges}
            twin = next((k for k in kept if k["package"] == name and {k["id"], *k["aliases"]} & {entry["id"], *entry["aliases"]}), None)
            if twin:
                twin["aliases"] = sorted({*twin["aliases"], entry["id"], *entry["aliases"]} - {twin["id"]})
                twin["fixed"] = twin["fixed"] or entry["fixed"]
            else:
                kept.append(entry)
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    target.write_text(json.dumps({"checked_on": today, "source": OSV, "checked": exact, "advisories": kept}, indent=1) + "\n",
                      encoding="utf-8", newline="\n")
    print(f"{len(exact)} pinned versions checked, {len(kept)} advisories stored in {target.name}", file=sys.stderr)
    return 0


def build(args):
    for site in args.site or []:
        if not Path(site).is_dir():
            raise ValueError(f"no such folder: {site}")
    files = [args.root / name for name in args.requirements] if args.requirements else sorted(args.root.glob("requirements*.txt"))
    pins, stored = read_pins(files), args.root / "scripts/sbom_advisories.json"
    if args.refresh_advisories:
        return refresh(pins, stored)
    policy = json.loads((args.root / "scripts/sbom_policy.json").read_text(encoding="utf-8"))
    advisories = json.loads(stored.read_text(encoding="utf-8"))
    components, problems, notes, weaknesses = packages(pins, args.site, policy, advisories)
    copied, more = vendored(args.root, policy)
    bom = {"$schema": "http://cyclonedx.org/schema/bom-1.7.schema.json", "bomFormat": "CycloneDX", "specVersion": "1.7", "version": 1,
           "metadata": {"component": {"type": "application", "bom-ref": "amc", "name": "amc"},
                        "properties": [{"name": "amc:python", "value": sys.version.split()[0]},
                                       {"name": "amc:advisories-checked-on", "value": advisories["checked_on"]}]},
           "components": components + copied}
    if weaknesses:
        bom["vulnerabilities"] = weaknesses
    # No clock and no random number: the same input gives the same file, so two lists can be compared.
    bom["serialNumber"] = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(bom, sort_keys=True))}"
    text = json.dumps(bom, indent=1) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    problems = list(dict.fromkeys(problems + more))
    for line in [f"NOTE {note}" for note in dict.fromkeys(notes)] + [f"PROBLEM {problem}" for problem in problems]:
        print(line, file=sys.stderr)
    print(f"{len(bom['components'])} components, {len(problems)} problems, advisory file of {advisories['checked_on']}", file=sys.stderr)
    return 1 if problems else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Third-party list in CycloneDX 1.7 JSON, with licence, pin and advisory checks.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--requirements", action="append", metavar="FILE", help="default: every requirements*.txt")
    parser.add_argument("--site", action="append", metavar="DIR", help="package folder to list instead of this interpreter")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--refresh-advisories", action="store_true", help="uses the network: public names and versions go to osv.dev")
    args = parser.parse_args(argv)
    try:
        return build(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, re.error) as error:
        print(f"ERROR {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
