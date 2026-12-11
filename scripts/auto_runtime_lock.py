"""Qualify an installed runtime against the released adapter contracts before it is recorded.

Usage, from the repository root, with the pinned interpreter:
  python scripts/auto_runtime_lock.py check [--receipt <file outside the repository>]
  python scripts/auto_runtime_lock.py append --reason "<protected change since the last recorded fingerprint>"

A fingerprint covers app/, migrations/ and catalog/ except app/static and the lock file, plus both
requirements files. `check` approves a recorded fingerprint only when this code still implements
every released contract with the digest its manifest pins. `append` records a new fingerprint only
when, in addition, the adapter digests equal the recorded set and no file that defines a released
adapter, or the approval itself, differs from the commit that last recorded a fingerprint. Anything
else retires released manifests and stays a release decision.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import registry_adapters  # noqa: E402
from app.registry_compatibility import validate_manifest  # noqa: E402
from migrations import runtime_bundle  # noqa: E402

LOCK = "migrations/registry-runtime.lock.json"
# Direct inputs of the adapter digests, then the code that decides what is approved.
FROZEN = (
    "app/dynamic_plan.py", "app/workforce_gateway.py", "app/workforce_evidence.py", "app/registry_qa.py",
    "app/registry_seo_v2.py", "app/landing_qa.py", "app/research_strategy.py", "app/c3_marketing.py",
    "app/c3_skill_library.py", "app/c3_assets.py", "app/video_storyboard.py", "app/storyboard_brief.py",
    "app/storyboard_editions.py", "app/storyboard_runtime.py", "app/product_guide_runtime.py",
    "app/knowledge_store.py", "app/registry_adapters.py", "app/registry_compatibility.py",
    "migrations/registry_release.py", "migrations/runtime_bundle.py", "catalog/marketing-skills",
)


class EveryDigest:
    """Stand-in approval, so the whole adapter table can be read before the runtime is recorded."""

    def __contains__(self, digest):
        return True


def read_lock():
    return json.loads(runtime_bundle.APPROVAL.read_text(encoding="utf-8"))


def releases():
    manifests, contracts, conflict = [], {}, None
    for path in sorted((ROOT / "catalog").glob("*.json")):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(manifest, dict) and isinstance(manifest.get("contracts"), dict):
            manifests.append((path.name, manifest))
            for contract in manifest["contracts"].values():
                name, digest = contract["adapter"], contract["adapter_digest"]
                if name in contracts and contracts[name] != digest:
                    conflict = name
                contracts.setdefault(name, digest)
    return manifests, contracts, conflict


def valid(manifest):
    try:
        validate_manifest(manifest)
        return True
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def moved_since_last_record():
    """Frozen paths that differ from the commit which last recorded a fingerprint; None when unknown."""
    last = subprocess.run(["git", "log", "-1", "--format=%H", "--", LOCK], cwd=ROOT, capture_output=True, text=True)
    if last.returncode or not last.stdout.strip():
        return None
    differ = subprocess.run(["git", "diff", "--name-only", last.stdout.strip(), "--", *FROZEN], cwd=ROOT, capture_output=True, text=True)
    return differ.stdout.split() if differ.returncode == 0 else None


def inspect():
    """Collect the facts. Nothing here is written and no decision is made."""
    lock = read_lock()
    manifests, contracts, conflict = releases()
    saved, registry_adapters.approved_adapter_digests = registry_adapters.approved_adapter_digests, EveryDigest
    try:
        registry_adapters.runtimes.cache_clear()
        built = {name: adapter.digest for name, adapter in registry_adapters.runtimes().items()}
        rejected = [name for name, manifest in manifests if not valid(manifest)]
    finally:
        registry_adapters.approved_adapter_digests = saved
        registry_adapters.runtimes.cache_clear()
    identity = runtime_bundle.runtime_identity()
    pins = dict(
        line.strip().split("==")
        for line in runtime_bundle.CONSTRAINTS.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    )
    newest = {}
    for entry in lock["fingerprints"].values():
        newest[entry["python"]] = frozenset(entry["adapters"])
    fingerprint = runtime_bundle.runtime_fingerprint()
    facts = {
        "python": identity["python"],
        "packages_equal_pins": identity["packages"] == pins,
        "fingerprint": fingerprint,
        "recorded": fingerprint in lock["fingerprints"],
        "interpreter_recorded": identity["python"] in newest,
        "released_manifests": len(manifests),
        "released_contract_names": len(contracts),
        "adapters_in_build": len(built),
        "distinct_adapter_digests": len(set(built.values())),
        "contracts_without_adapter": sorted(set(contracts) - set(built)),
        "contracts_with_other_digest": sorted(name for name, digest in contracts.items() if built.get(name) not in (None, digest)),
        "manifests_failing_validation": rejected,
        "recorded_digests_per_interpreter": {name: len(digests) for name, digests in newest.items()},
        "frozen_paths_moved": moved_since_last_record(),
        "reviewed_runtime": runtime_bundle.reviewed_runtime(),
    }
    problems, release_problems = [], []
    if not facts["packages_equal_pins"]:
        problems.append("An installed package differs from requirements-registry.txt")
    if not built:
        problems.append("The base adapter sources changed: dynamic_plan, workforce_gateway, registry_qa or workforce_evidence")
    if conflict:
        problems.append(f"Two released manifests pin different digests for {conflict}")
    if facts["contracts_without_adapter"]:
        problems.append("Released contracts have no adapter in this build: " + ", ".join(facts["contracts_without_adapter"]))
    if facts["contracts_with_other_digest"]:
        problems.append("Released contracts pin another digest than this build computes: " + ", ".join(facts["contracts_with_other_digest"]))
    if rejected:
        problems.append("Released manifests no longer validate: " + ", ".join(rejected))
    if len(set(newest.values())) != 1:
        problems.append("The lock file records different adapter sets per interpreter; there is no single baseline")
    elif set(built.values()) != next(iter(newest.values()), frozenset()):
        problems.append("Adapter digests differ from the recorded set; released manifests pin the earlier behaviour")
    if facts["frozen_paths_moved"] is None:
        release_problems.append("No committed fingerprint to compare the frozen paths against")
    elif facts["frozen_paths_moved"]:
        release_problems.append("Released adapters or the approval changed since the last record: " + ", ".join(facts["frozen_paths_moved"]))
    facts["problems"], facts["release_problems"] = problems, release_problems
    facts["result"] = "REFUSED" if problems else "APPROVED" if facts["recorded"] else "APPROVABLE"
    return facts


def report(facts):
    print("python                     :", facts["python"])
    print("packages equal to pins     :", facts["packages_equal_pins"])
    print("fingerprint                :", facts["fingerprint"])
    print("already recorded           :", facts["recorded"])
    print("released manifests         :", facts["released_manifests"], "| contract names:", facts["released_contract_names"])
    print("adapters in this build     :", facts["adapters_in_build"], "| distinct digests:", facts["distinct_adapter_digests"])
    print("recorded digests           :", facts["recorded_digests_per_interpreter"])
    print("reviewed_runtime() now     :", facts["reviewed_runtime"])
    print("frozen paths moved         :", facts["frozen_paths_moved"])
    for problem in facts["problems"] + facts["release_problems"]:
        print("REFUSED:", problem)
    print("RESULT:", facts["result"])


def receipt(path, facts):
    target = Path(path).resolve()
    if target.is_relative_to(ROOT):
        raise ValueError("Write the receipt outside the repository")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8", newline="\n")


def append(reason):
    facts = inspect()
    report(facts)
    if facts["result"] != "APPROVABLE" or facts["release_problems"]:
        print("Nothing recorded: append needs RESULT: APPROVABLE and no frozen path changed.")
        return 1
    lock = read_lock()
    adapters = sorted({digest for digests in ({entry["python"]: entry["adapters"] for entry in lock["fingerprints"].values()}).values() for digest in digests})
    lock["fingerprints"][facts["fingerprint"]] = {"python": facts["python"], "adapters": adapters}
    staged = runtime_bundle.APPROVAL.with_name(runtime_bundle.APPROVAL.name + ".tmp")
    staged.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(staged, runtime_bundle.APPROVAL)
    print("recorded", facts["fingerprint"], "for", facts["python"], "with", len(adapters), "adapter digests")
    print("reason  :", reason)
    confirmed = subprocess.run([sys.executable, str(Path(__file__).resolve()), "check"], cwd=ROOT, capture_output=True, text=True)
    print(confirmed.stdout, end="")
    if confirmed.returncode:
        print("A fresh interpreter does not approve the recorded fingerprint. Revert the lock file.")
        return 1
    print("Record this fingerprint, the commit and the reason in the development ledger.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="report whether this runtime is approved or may be recorded")
    check.add_argument("--receipt", help="also write the facts to this file, outside the repository")
    record = commands.add_parser("append", help="record the fingerprint of an unchanged adapter set")
    record.add_argument("--reason", required=True, help="what changed under app/, migrations/, catalog/ or the requirements files")
    args = parser.parse_args()
    if args.command == "append":
        return append(args.reason)
    facts = inspect()
    report(facts)
    if args.receipt:
        receipt(args.receipt, facts)
    return 0 if facts["result"] in ("APPROVED", "APPROVABLE") else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
