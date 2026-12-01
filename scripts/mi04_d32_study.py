"""Local custodian tool. No gateway, DB, engine or workflow adapter is called."""

import argparse
from hashlib import sha256
from collections import Counter
import io
import json
from pathlib import Path
import re
import secrets
import subprocess
import zipfile

from typing import Literal
from scripts import mi04_d32 as d

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evaluation/mi04-d32"
FINAL = "505a07250eaeeb8a6bcdd813504680a543ae1c8c5469145d73e139b21292df46"


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def hash_bytes(data):
    return sha256(data).hexdigest()


def checked_zip(data, expected):
    if hash_bytes(data) != expected:
        raise ValueError("archive commitment mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        if len(set(names)) != len(names) or len(names) > 200 or sum(i.file_size for i in z.infolist()) > 32_000_000:
            raise ValueError("invalid archive")
        manifest = json.loads(z.read("MANIFEST.json"))
        if set(names) != set(manifest) | {"MANIFEST.json"} or "MANIFEST.json" in manifest:
            raise ValueError("manifest coverage")
        files = {n: z.read(n) for n in manifest}
        if any(hash_bytes(v) != manifest[k] for k, v in files.items()):
            raise ValueError("member digest")
        return files


def pack(path, files):
    manifest = {k: hash_bytes(v) for k, v in files.items()}
    with zipfile.ZipFile(path, "x") as z:
        for n, v in sorted((files | {"MANIFEST.json": encode(manifest)}).items()):
            z.writestr(zipfile.ZipInfo(n), v, compress_type=zipfile.ZIP_DEFLATED)
    return hash_bytes(path.read_bytes())


class BlindCase(d.Strict):
    snapshot: d.Snapshot
    proposal: dict | None = None  # Omit for source-only interpretation. Keep malformed proposals as supplied.
    allow_receipt: bool = True


class BlindReturn(d.Strict):
    status: Literal["ACCEPTED_STRATEGY", "ACCEPTED_HOLD", "REVIEW_REQUIRED", "REJECTED", "DENIED", "NOT_RUN"]
    output: dict | None
    case_receipt: str


def contract():
    return {
        "version": d.VERSION,
        "snapshot": d.Snapshot.model_json_schema(),
        "proposal": d.Proposal.model_json_schema(),
        "blind_case": BlindCase.model_json_schema(),
        "blind_return": BlindReturn.model_json_schema(),
        "response": d.Workpaper.model_json_schema(),
        "span_offsets": "Unicode code points [start,end) within the original field; exact text, no normalization",
        "semantics": "A suggestion never grants authority. Decisions use eligible independent episodes only.",
    }


def archive_cases():
    data = (EVIDENCE / "MI04-D31-FINAL-EVIDENCE.zip").read_bytes()
    final = checked_zip(data, FINAL)
    blind = checked_zip(final["review/RAW-SCORING.zip"], "0b512d32a17bc802c0464450574ceb7c33cb049853302a0fd70a3ae685dbba51")
    prior = checked_zip(final["review/ASSEMBLED-SCORING.zip"], "02bcbacc4c59c4d5a5b5235820f1ecf47b022ddeb863d453d723cc55511a5283")
    details = json.loads(final["H-A-B.json"])
    pins = json.loads((EVIDENCE / "comparator.json").read_bytes())
    for arm in ("A", "B"):
        run = details["runs"][arm]
        sealed = checked_zip(final[f"runs/{arm}/MI04-MATCHED-{arm}.zip"], run["archive_sha256"])
        slots = json.loads(sealed["matrix.json"])
        for case, slot in sorted(slots.items()):
            base = slot["deterministic_baseline"]
            assert base == json.loads(prior[case + "/deterministic-baseline.json"])
            assert hash_bytes(prior[case + "/deterministic-baseline.json"]) == pins[case]["baseline_member_sha256"]
            ctx = json.loads(blind[case + "/brief.json"])
            refs = json.loads(blind[case + "/sources.json"])
            records = {x["handle"]: x for k in ("facts", "observations", "unclassified_sources") for x in base[k]}
            sources = []
            for src in ctx["sources"]:
                row = records[src["id"]]
                assert src["text"] == row["wording"] and src["qualified_lines"] == row["complete_lines"]
                assert row["source"] == refs["sources"][src["id"]]
                sources.append(
                    dict(
                        handle=src["id"],
                        text=src["text"],
                        lines=src["qualified_lines"],
                        qualifier=row["qualifiers"],
                        episode=None,
                        **{k: row["source"][k] for k in ("claim_revision", "source_revision", "source_digest")},
                    )
                )
            raw = sealed[case + ".raw"]
            assert hash_bytes(raw) == slot["raw_sha256"] and slot["strategy"] is None and slot["validator"]["status"] == "REJECTED"
            # Archive has no durable episode IDs or live workspace grant. Scope is local to this evidence.
            scope = dict(actor="archive-reviewer", tenant="synthetic-archive", client=case, brand=slot["manifest"]["id"])
            snapshot = dict(
                version=d.VERSION,
                scope=scope,
                manifest=slot["manifest"]["id"],
                manifest_digest=slot["manifest"]["digest"],
                brief_digest=pins[case]["brief_digest"],
                buyer=ctx["buyer"],
                objective=ctx["objective"],
                sources=sources,
                terms=base["strategy"]["terms"],
                cta=[base["strategy"]["cta"]],
                measurement=base["measurement"],
                handoff=base["handoff"],
            )
            raw_proposal = json.loads(json.loads(raw)["choices"][0]["message"]["content"])
            yield arm, case, snapshot, raw_proposal, slot, base


def regression():
    records = []
    for arm, case, snapshot, proposal, slot, base in archive_cases():
        read = d.pinned_reader(lambda: snapshot, snapshot["scope"], d.fingerprint(snapshot))
        ticket, _ = d.issue(read)
        result = d.receive(read, ticket, proposal)
        assert result["status"] == "REJECTED" and result["strategy"] is None
        work = result["recovery"]
        assert all(work["binding"][k] == snapshot[k] for k in ("terms", "cta", "measurement", "handoff", "brief_digest", "manifest_digest"))
        assert work["binding"]["source_records"] == snapshot["sources"]
        records.append(
            dict(
                arm=arm,
                case=case,
                raw_sha256=slot["raw_sha256"],
                original_validator=slot["validator"],
                baseline_decision=base["decision"],
                baseline_digest=d.fingerprint(base),
                d32_verdict=result["structural_verdict"],
                strategy=result["strategy"],
                recovery=work,
            )
        )
    assert len(records) == 16
    return records


def evaluate(case):
    snap = case.snapshot.model_dump()
    pin = d.fingerprint(snap)
    read = d.pinned_reader(lambda: snap, dict(snap["scope"]), pin)
    ticket, spans = d.issue(read)
    receipt = d.pinned_reader(lambda: snap if case.allow_receipt else None, dict(snap["scope"]), pin)
    proposal = d.source_proposal(spans) if case.proposal is None else case.proposal
    return d.Workpaper.model_validate(d.receive(receipt, ticket, proposal)).model_dump()


def run_blind(path, digest, gold_commitment, candidate, folder):
    if not re.fullmatch("[0-9a-f]{64}", gold_commitment) or not re.fullmatch("[0-9a-f]{40}", candidate):
        raise ValueError("reviewer commitments required")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

    if git("rev-parse", "HEAD") != candidate or git("status", "--porcelain"):
        raise ValueError("candidate drift")
    files = checked_zip(path.read_bytes(), digest)
    if not 16 <= len(files) <= 64 or any(not re.fullmatch(r"cases/[a-zA-Z0-9_-]{1,60}\.json", k) for k in files):
        raise ValueError("expected 16–64 case files only")
    folder.mkdir(exist_ok=False)
    # Preserve every slot, including invalid inputs. No resampling. Key stays with custodian.
    plan = {secrets.token_hex(12): n for n in sorted(files)}
    (folder / "PRIVATE-ALLOCATION.json").write_bytes(encode(plan))
    packets = {}

    def signature(texts):
        return d.fingerprint(sorted(" ".join(t.casefold().split()) for t in texts))

    known = {signature([s["text"] for s in snapshot["sources"]]) for _, _, snapshot, *_ in archive_cases()}
    parsed = {}
    signatures = {}
    for n, data in files.items():
        try:
            parsed[n] = BlindCase.model_validate_json(data)
        except ValueError:
            continue
        signatures[n] = signature([x.text for x in parsed[n].snapshot.sources])
    counts = Counter(signatures.values())
    for alias, n in sorted(plan.items()):
        receipt = hash_bytes(files[n])
        try:
            if n not in parsed or signatures[n] in known or counts[signatures[n]] != 1:
                raise ValueError("invalid, regression or duplicate brief")
            output = evaluate(parsed[n])
            record = BlindReturn(status=output["status"], output=output, case_receipt=receipt)
        except d.AccessDenied:
            record = BlindReturn(status="DENIED", output=None, case_receipt=receipt)
        except ValueError:
            record = BlindReturn(status="NOT_RUN", output=None, case_receipt=receipt)
        packets[alias + ".json"] = encode(record.model_dump())
    (folder / "RUN-LOCK.json").write_bytes(
        encode(
            dict(
                candidate=candidate,
                contract_sha256=hash_bytes(encode(contract())),
                input_sha256=digest,
                gold_sha256=gold_commitment,
                allocation_sha256=hash_bytes((folder / "PRIVATE-ALLOCATION.json").read_bytes()),
                scoring_sha256=pack(folder / "SCORING.zip", packets),
            )
        )
    )


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    for command in ["schema", "replay"]:
        sub.add_parser(command).add_argument("output", type=Path)
    p = sub.add_parser("registry")
    p.add_argument("snapshot", type=Path)
    p.add_argument("output", type=Path)
    p = sub.add_parser("verify")
    p.add_argument("zip", type=Path)
    p.add_argument("sha256")
    p = sub.add_parser("blind")
    p.add_argument("zip", type=Path)
    for arg in ("sha256", "gold_sha256", "candidate"):
        p.add_argument(arg)
    p.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.action == "verify":
        print(len(checked_zip(args.zip.read_bytes(), args.sha256)), "verified members")
    elif args.action == "blind":
        run_blind(args.zip, args.sha256, args.gold_sha256, args.candidate, args.folder)
    else:
        if args.action == "registry":
            _, value = d.issue(lambda: json.loads(args.snapshot.read_bytes()))
        else:
            value = contract() if args.action == "schema" else regression()
        with args.output.open("xb") as f:
            f.write(encode(value))


if __name__ == "__main__":
    main()
