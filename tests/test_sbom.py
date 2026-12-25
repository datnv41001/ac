"""The third-party list: complete, in CycloneDX, offline, and refusing what must not ship."""

import hashlib
from importlib import metadata
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
# The command runs with every socket refused, so a pass also proves that it works offline.
OFFLINE = ("import runpy, socket, sys\n"
           "def refuse(*a, **k): raise RuntimeError('network used')\n"
           "socket.socket.connect = socket.getaddrinfo = refuse\n"
           "sys.argv = sys.argv[1:]\n"
           "runpy.run_path(sys.argv[0], run_name='__main__')\n")


def command(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", "-c", OFFLINE, str(ROOT / "scripts/sbom.py"), *map(str, args)],
                          capture_output=True, encoding="utf-8", cwd=ROOT, timeout=120)
    return done.returncode, json.loads(done.stdout) if done.stdout else None, done.stderr


def plain(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def install(site, name, version, *headers, **files):
    folder = site / f"{name.replace('-', '_')}-{version}.dist-info"
    folder.mkdir(parents=True)
    lines = ["Metadata-Version: 2.4", f"Name: {name}", f"Version: {version}", *headers]
    (folder / "METADATA").write_text("\n".join(lines) + "\n\nbody\n", encoding="utf-8")
    for file, content in files.items():
        (folder / f"{file}.json").write_text(json.dumps(content), encoding="utf-8")


@pytest.fixture
def shop(tmp_path):
    """A small clean project: two pinned packages, one range, one vendored stylesheet, an advisory file that covers the pins."""
    root, site = tmp_path / "shop", tmp_path / "site"
    vendor = root / "app/static/vendor/grid"
    vendor.mkdir(parents=True)
    (root / "scripts").mkdir()
    (vendor / "grid.css").write_bytes(b"a{}\n")
    (root / "requirements.txt").write_text("-c pins.txt\nLedger_Kit[fast]>=1,<3\n", encoding="utf-8")
    (root / "pins.txt").write_text("# pins\nledger-kit==2.1.0\nroute.map==0.9  # maps\n", encoding="utf-8")
    policy = json.loads((ROOT / "scripts/sbom_policy.json").read_text(encoding="utf-8"))
    policy["vendored"] = [{"name": "grid", "version": "4.0", "licence": "MIT", "origin": "https://example.org/grid",
                           "files": {"app/static/vendor/grid/grid.css": hashlib.sha256(b"a{}\n").hexdigest()}}]
    write(root / "scripts/sbom_policy.json", policy)
    write(root / "scripts/sbom_advisories.json", {"checked_on": "2026-12-25", "source": "https://api.osv.dev/v1/query",
                                                  "checked": {"ledger-kit": "2.1.0", "route-map": "0.9"}, "advisories": []})
    install(site, "ledger-kit", "2.1.0", "License-Expression: MIT")
    install(site, "route.map", "0.9", "License: BSD-3-Clause")
    return root, site


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def change(path, **values):
    write(path, json.loads(path.read_text(encoding="utf-8")) | values)


def run(shop, *more):
    return command("--root", shop[0], "--site", shop[1], *more)


def test_this_project_lists_everything_installed_and_pinned():
    code, bom, problems = command()
    assert (bom["bomFormat"], bom["specVersion"], bom["version"]) == ("CycloneDX", "1.7", 1)
    assert re.fullmatch(r"urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", bom["serialNumber"])
    listed = {(plain(c["name"]), c["version"]) for c in bom["components"]}
    installed = {(plain(d.metadata["Name"]), d.version) for d in metadata.distributions()}
    assert len(installed) > 30 and installed <= listed
    pins = {(plain(n), v) for f in ROOT.glob("requirements*.txt")
            for n, v in re.findall(r"^([\w.-]+)(?:\[.*?\])?==(\S+)", f.read_text(encoding="utf-8"), re.M)}
    assert len(pins) > 30 and pins <= listed
    assert {"open-props", "be-vietnam-pro"} <= {name for name, _ in listed}
    for item in bom["components"]:
        assert item["version"] and item["licenses"] and item["externalReferences"][0]["url"], item["name"]
    refs = [c["bom-ref"] for c in bom["components"]]
    assert len(refs) == len(set(refs))
    # Known weaknesses are reported to the owner; licences and pins of this checkout must be in order.
    others = [line for line in problems.splitlines() if line.startswith("PROBLEM") and "advisory" not in line]
    assert others == []
    assert code == (1 if "PROBLEM" in problems else 0)
    stored = json.loads((ROOT / "scripts/sbom_advisories.json").read_text(encoding="utf-8"))
    assert stored["checked"] == {name: version for name, version in sorted(pins)}
    named = {entry["id"] for entry in stored["advisories"]}
    assert named == {found["id"] for found in bom.get("vulnerabilities", [])} and all(name in problems for name in named)


def test_the_same_input_gives_the_same_bytes(tmp_path):
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    command("--out", first)
    command("--out", second)
    assert first.read_bytes() == second.read_bytes() and first.stat().st_size > 5000
    assert str(Path.home()) not in first.read_text(encoding="utf-8")


def test_a_clean_project_passes(shop):
    code, bom, problems = run(shop)
    assert (code, "PROBLEM" in problems) == (0, False), problems
    by_name = {c["name"]: c for c in bom["components"]}
    assert set(by_name) == {"ledger-kit", "route.map", "grid"}
    assert by_name["ledger-kit"]["purl"] == "pkg:pypi/ledger-kit@2.1.0"
    assert by_name["ledger-kit"]["licenses"] == [{"license": {"id": "MIT"}}]
    assert by_name["grid"]["components"][0]["hashes"][0]["alg"] == "SHA-256"
    assert "vulnerabilities" not in bom


def test_line_endings_of_a_checkout_do_not_matter(shop):
    (shop[0] / "app/static/vendor/grid/grid.css").write_bytes(b"a{}\r\n")
    assert run(shop)[0] == 0


@pytest.mark.parametrize("header, reason", [
    (None, "no known licence"),
    ("License: UNKNOWN", "no known licence"),
    ("Classifier: License :: OSI Approved", "no known licence"),
    ("License-Expression: LicenseRef-Internal", "no known licence"),
    ("License: MIT\nClassifier: License :: Other/Proprietary License", "no known licence"),
    ("License-Expression: AGPL-3.0-or-later", "forbidden licence"),
    ("License-Expression: MIT AND GPL-2.0-only", "forbidden licence"),
    ("License: GNU GPLv3", "forbidden licence"),
    ("License: MIT License\n        with the Commons Clause", "forbidden licence"),
    ("License-Expression: GPL-3.0-only OR LicenseRef-Internal", "forbidden licence"),
    ("License-Expression: (MIT OR Apache-2.0) AND PSF-2.0", "no known licence"),
    ("License: MIT\nClassifier: License :: OSI Approved :: GNU General Public License v3 (GPLv3)", "forbidden licence"),
    ("License: Elastic License 2.0", "forbidden licence"),
    ("License: ELv2", "forbidden licence"),
    ("License: Proprietary, ask sales\n        All rights reserved\nClassifier: License :: OSI Approved :: MIT License", "no known licence"),
    ("License: Sustainable Use License", "forbidden licence"),
    ("License-Expression: SSPL-1.0", "forbidden licence"),
    ("License: BUSL-1.1", "forbidden licence"),
])
def test_an_unknown_or_forbidden_licence_fails_and_is_still_listed(shop, header, reason):
    install(shop[1], "photo-tool", "5.0", *(header.split("\n") if header else ()))
    code, bom, problems = run(shop)
    assert code == 1 and f"PROBLEM photo-tool 5.0: {reason}" in problems
    assert "photo-tool" in {c["name"] for c in bom["components"]}


@pytest.mark.parametrize("header", ["License-Expression: GPL-3.0-only OR MIT", "License-Expression: MIT AND PSF-2.0",
                                    "License-Expression: mit", "Classifier: License :: OSI Approved :: BSD License"])
def test_an_acceptable_choice_passes(shop, header):
    install(shop[1], "photo-tool", "5.0", header)
    code, _, problems = run(shop)
    assert code == 0, problems
    assert "NOTE photo-tool 5.0: not pinned" in problems


def test_a_version_other_than_the_pin_fails(shop):
    install(shop[1], "Route_Map", "0.10", "License: MIT")
    code, bom, problems = run(shop)
    assert code == 1 and "PROBLEM Route_Map 0.10: differs from the pin ==0.9" in problems
    assert {c["version"] for c in bom["components"] if plain(c["name"]) == "route-map"} == {"0.9", "0.10"}


def test_another_spelling_of_the_pinned_version_is_still_checked(shop):
    (shop[0] / "pins.txt").write_text("ledger-kit==2.1\nroute.map==0.9,<2\n", encoding="utf-8")
    code, _, problems = run(shop)
    assert code == 1 and problems.count("PROBLEM") == 1 and "PROBLEM ledger-kit 2.1.0: the advisory file" in problems


def test_a_range_is_a_pin_too(shop):
    (shop[0] / "requirements-dev.txt").write_text("checker>=8,<10\n", encoding="utf-8")
    install(shop[1], "checker", "10.0", "License: MIT")
    assert "PROBLEM checker 10.0: differs from the pin >=8,<10" in run(shop)[2]


def test_a_pinned_package_that_is_missing_or_came_from_elsewhere_fails(shop):
    (shop[0] / "pins.txt").write_text("ledger-kit==2.1.0\nroute.map==0.9\nabsent==1.0\n", encoding="utf-8")
    link = shop[1] / "ledger_kit-2.1.0.dist-info/direct_url.json"
    write(link, {"url": "file:///C:/Users/somebody/ledger", "dir_info": {}})
    code, bom, problems = run(shop)
    assert code == 1 and "PROBLEM absent 1.0: differs from the pin ==1.0: not installed" in problems
    assert "PROBLEM ledger-kit 2.1.0: differs from the pin ==2.1.0: not installed from the package index" in problems
    assert "absent" in {c["name"] for c in bom["components"]} and "somebody" not in json.dumps(bom) + problems


def advisory(**more):
    return {"id": "GHSA-test", "aliases": ["CVE-2026-1"], "package": "route-map", "severity": "high", "fixed": ["1.0"],
            "summary": "s", "versions": [], "ranges": []} | more


@pytest.mark.parametrize("entry, hit", [
    (advisory(versions=["0.9"]), True), (advisory(ranges=[["0", "1.0"]]), True), (advisory(ranges=[["0.10", None]]), False),
    (advisory(ranges=[["0", "0.9"]]), False), (advisory(ranges=[["0.9rc1", None]]), True),
    (advisory(package="other", versions=["0.9"]), False)])
def test_an_advisory_that_names_the_version_fails_with_severity_and_fix(shop, entry, hit):
    change(shop[0] / "scripts/sbom_advisories.json", advisories=[entry])
    code, bom, problems = run(shop)
    assert code == int(hit), problems
    if hit:
        assert "PROBLEM route.map 0.9: advisory GHSA-test (CVE-2026-1), high, fixed in 1.0" in problems
        found = bom["vulnerabilities"][0]
        assert found["id"] == "GHSA-test" and found["ratings"] == [{"severity": "high"}]
        assert found["affects"] == [{"ref": "pkg:pypi/route.map@0.9".replace(".map", "-map")}]


def test_a_pinned_package_that_is_not_installed_is_still_checked(shop):
    (shop[0] / "pins.txt").write_text("ledger-kit==2.1.0\nroute.map==0.9\nabsent==1.0\nranged>=1,<2\n", encoding="utf-8")
    change(shop[0] / "scripts/sbom_advisories.json", checked={"ledger-kit": "2.1.0", "route-map": "0.9", "absent": "1.0"},
           advisories=[advisory(package="absent", versions=["1.0"], fixed=[]), advisory(package="ranged", versions=["1.5"])])
    code, bom, problems = run(shop)
    assert code == 1 and "PROBLEM absent 1.0: advisory GHSA-test (CVE-2026-1), high, no fixed version known" in problems
    assert [found["affects"] for found in bom["vulnerabilities"]] == [[{"ref": "pkg:pypi/absent@1.0"}]]
    assert "PROBLEM ranged >=1,<2: differs from the pin >=1,<2: not installed" in problems


def test_a_package_found_in_two_folders_is_listed_once(shop, tmp_path):
    install(tmp_path / "second", "route.map", "0.9", "License: BSD-3-Clause")
    change(shop[0] / "scripts/sbom_advisories.json", advisories=[advisory(versions=["0.9"])])
    _, bom, problems = run(shop, "--site", tmp_path / "second")
    assert [c["name"] for c in bom["components"]].count("route.map") == 1 and problems.count("PROBLEM") == 1
    assert bom["vulnerabilities"][0]["affects"] == [{"ref": "pkg:pypi/route-map@0.9"}]


def test_a_new_pin_needs_a_new_look_at_the_advisories(shop):
    change(shop[0] / "scripts/sbom_advisories.json", checked={"ledger-kit": "2.1.0", "route-map": "0.8"})
    code, _, problems = run(shop)
    assert code == 1 and "PROBLEM route.map 0.9: the advisory file of 2026-12-25 does not cover this pinned version" in problems


@pytest.mark.parametrize("path, content, reason", [
    ("app/static/vendor/grid/grid.css", b"b{}\n", "differs from the pin"),
    ("app/static/vendor/other/x.js", b"1", "no record"), ("app/static/chart.min.js", b"1", "no record"),
    ("app/static/chart.min.mjs", b"1", "no record"), ("app/media/Brand.woff2", b"1", "no record")])
def test_a_changed_or_unrecorded_vendored_file_fails(shop, path, content, reason):
    (shop[0] / path).parent.mkdir(parents=True, exist_ok=True)
    (shop[0] / path).write_bytes(content)
    code, _, problems = run(shop)
    assert code == 1 and any(path in line and reason in line for line in problems.splitlines()), problems


def test_a_removed_vendored_file_fails(shop):
    (shop[0] / "app/static/vendor/grid/grid.css").unlink()
    assert run(shop)[0] == 1


@pytest.mark.parametrize("file, content", [
    ("pins.txt", "ledger-kit==2.1.0 ; sys_platform == 'win32'\n"), ("pins.txt", "git+https://example.org/x\n"),
    ("pins.txt", "ledger-kit~=2.1\n"), ("requirements.txt", "-c gone.txt\n"),
    ("scripts/sbom_advisories.json", "{}"), ("scripts/sbom_policy.json", "not json")])
def test_input_it_cannot_read_is_an_error_not_a_pass(shop, file, content):
    (shop[0] / file).write_text(content, encoding="utf-8")
    code, bom, problems = run(shop)
    assert (code, bom) == (2, None) and "Traceback" not in problems and "ERROR" in problems


def test_an_installed_package_without_metadata_is_an_error(shop):
    (shop[1] / "broken-1.0.dist-info").mkdir()
    code, bom, problems = run(shop)
    assert (code, bom) == (2, None) and "ERROR ValueError: an installed package has no name" in problems


def test_a_list_that_cannot_be_written_is_an_error(shop, tmp_path):
    code, _, problems = run(shop, "--out", tmp_path / "gone/sbom.json")
    assert code == 2 and "ERROR" in problems and "Traceback" not in problems


def test_the_documented_command_prints_in_any_terminal(shop):
    install(shop[1], "photo-tool", "5.0", "License: Giấy phép nội bộ")
    done = subprocess.run([sys.executable, "-m", "scripts.sbom", "--root", str(shop[0]), "--site", str(shop[1])], capture_output=True,
                          cwd=ROOT, timeout=120, env=os.environ | {"PYTHONIOENCODING": "ascii", "PYTHONUTF8": "0"})
    named = {c["name"]: c["licenses"] for c in json.loads(done.stdout)["components"]}
    assert done.returncode == 1 and named["photo-tool"] == [{"license": {"name": "Giấy phép nội bộ"}}]


def test_refresh_sends_only_names_and_versions(shop, monkeypatch):
    from scripts import sbom
    sent = []
    record = {"id": "PYSEC-1", "aliases": ["CVE-2026-1"], "affected": [{
        "package": {"name": "Route.Map", "ecosystem": "PyPI"}, "versions": ["0.8", "0.9"],
        "ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "0"}, {"fixed": "1.0"}]}]}]}
    twin = record | {"id": "GHSA-1", "summary": "Path escape", "database_specific": {"severity": "MODERATE"}}

    def answer(request, timeout):
        sent.append((request.full_url, json.loads(request.data)))
        return io.BytesIO(json.dumps({"vulns": [record, twin]} if b"route-map" in request.data else {}).encode())

    monkeypatch.setattr(sbom, "urlopen", answer)
    assert sbom.main(["--root", str(shop[0]), "--refresh-advisories"]) == 0
    assert sent == [("https://api.osv.dev/v1/query", {"version": v, "package": {"name": n, "ecosystem": "PyPI"}})
                    for n, v in (("ledger-kit", "2.1.0"), ("route-map", "0.9"))]
    kept = json.loads((shop[0] / "scripts/sbom_advisories.json").read_text(encoding="utf-8"))
    assert [(a["id"], a["severity"], a["fixed"]) for a in kept["advisories"]] == [("GHSA-1", "medium", ["1.0"])]
    assert "PROBLEM route.map 0.9: advisory GHSA-1 (CVE-2026-1, PYSEC-1), medium, fixed in 1.0" in run(shop)[2]
