"""WF-22 offline exercise. Only synthetic withdrawals. No DB, dispatch or restore adapter.

The fixture checksum detects mismatches, never authenticates the writer. A complete
comparison still requires isolation and independent external recovery decisions.
"""
import argparse
import hashlib
import json
from copy import deepcopy
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt, ValidationError

Identifier = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_.:-]{1,128}$")]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Scope(Record):
    tenant: Identifier
    client: Identifier
    brand: Identifier
    campaign: Identifier


class Stream(Record):
    scope: Scope
    stream: Identifier
    epoch: PositiveInt


class Decision(Record):
    kind: Literal["source", "mandate"]
    object_id: Identifier
    sequence: PositiveInt


class Point(Stream):
    start: NonNegativeInt
    decisions: list[Decision] = Field(min_length=1)


class Snapshot(Record):
    format: Literal["wf22-fixture-v1"]
    backup_id: Identifier
    backup_digest: Digest
    points: list[Point] = Field(min_length=1)


class Withdrawal(Stream):
    issuer: Literal["fixture-writer"]
    event_id: Identifier
    position: PositiveInt
    kind: Literal["source", "mandate"]
    object_id: Identifier
    before: PositiveInt
    after: PositiveInt
    operation: Literal["withdrawn"]
    receipt: Digest


class Coverage(Stream):
    start: NonNegativeInt
    high: NonNegativeInt
    count: NonNegativeInt
    chain: Digest
    quiet: bool


class Proof(Record):
    issuer: Literal["fixture-writer"]
    anchor: Digest
    fence: Identifier
    coverage: list[Coverage]


class Exercise(Record):
    snapshot: Snapshot
    target: list[Scope]
    events: list[Withdrawal]
    proof: Proof
    reread: Proof


def checksum(data):
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class Gap(Exception):
    """Fixed reason codes only. Do not put input data into the report."""


def verify(data):
    snapshot, proof = data.snapshot, data.proof
    anchor = checksum(snapshot.model_dump())
    if proof.anchor != anchor:
        raise Gap("ANCHOR")
    inventory = {point.scope for point in snapshot.points}
    coverage = {row.scope: row for row in proof.coverage}
    if (len(inventory) != len(snapshot.points) or len(set(data.target)) != len(data.target)
            or len(coverage) != len(proof.coverage) or inventory != set(data.target) or inventory != set(coverage)):
        raise Gap("INVENTORY")

    # Deduplicate exact retries before counting. Never sort a broken delivery back into order.
    seen = {}
    grouped = {scope: [] for scope in inventory}
    for event in data.events:
        if event.scope not in inventory:
            raise Gap("EVENT_SCOPE")
        if event.event_id in seen:
            if seen[event.event_id] != event:
                raise Gap("CONFLICT")
            continue
        seen[event.event_id] = event
        grouped[event.scope].append(event)

    if len({p.stream for p in snapshot.points}) != len(snapshot.points):
        raise Gap("STREAM")
    shared = {}
    affected, receipts = [], []
    for index, point in enumerate(snapshot.points):
        row, events = coverage[point.scope], grouped[point.scope]
        if (row.stream, row.epoch, row.start) != (point.stream, point.epoch, point.start):
            raise Gap("STREAM")
        if row.high != point.start + len(events) or row.count != len(events):
            raise Gap("GAP")
        if row.quiet != (not events):
            raise Gap("UNCONFIRMED_SILENCE")
        remaining = {(d.kind, d.object_id): d.sequence for d in point.decisions}
        if len(remaining) != len(point.decisions):
            raise Gap("REVISION")
        chain = checksum([anchor, point.model_dump()])
        for pos, event in enumerate(events, point.start + 1):
            if (event.stream, event.epoch) != (point.stream, point.epoch):
                raise Gap("STREAM")
            if event.position != pos:
                raise Gap("GAP")
            # In this narrow contract withdrawal is terminal. Re-grants need separate review.
            if remaining.pop((event.kind, event.object_id), None) != event.before or event.after != event.before + 1:
                raise Gap("REVISION")
            if checksum(event.model_dump(exclude={"receipt"})) != event.receipt:
                raise Gap("RECEIPT")
            chain = checksum([chain, event.receipt])
            receipts.append(event.receipt)
        if chain != row.chain:
            raise Gap("CHAIN")
        # In Knowledge a revision belongs to the brand. Campaigns using that revision
        # must agree about its decision sequence and any subsequent withdrawal.
        scope = point.scope
        for decision in point.decisions:
            key = (scope.tenant, scope.client, scope.brand, decision.kind, decision.object_id)
            status = (decision.sequence, (decision.kind, decision.object_id) in remaining)
            if shared.setdefault(key, status) != status:
                raise Gap("SHARED_DECISION")
        if events:
            affected.append({"index": index, "kinds": sorted({event.kind for event in events})})

    if data.reread != proof:
        raise Gap("CUTOVER_CHANGED")
    return affected, receipts


def check(*, snapshot=None, target=None, events=None, proof=None, reread=None):
    """Compare two supplied fixture observations. Never claim to have acquired a live fence."""
    result = dict(restore="BLOCKED", preflight="BLOCKED", synthetic=True, isolation_required=True, isolation_verified=False)
    if any(value is None for value in (snapshot, target, events, proof, reread)):
        return result | {"reason": "MISSING_EVIDENCE"}
    try:
        data = Exercise(snapshot=snapshot, target=target, events=events, proof=proof, reread=reread)
        affected, receipts = verify(data)
    except ValidationError:
        return result | {"reason": "INVALID_EVIDENCE"}
    except Gap as error:
        return result | {"reason": str(error)}
    return result | dict(preflight="BLOCKED" if affected else "REVIEW_ONLY",
                         reason="WITHDRAWN" if affected else "PROVEN_SILENCE",
                         affected=affected, receipts=receipts, anchor=data.proof.anchor, manifest=checksum(data.proof.model_dump()))


def example(*, quiet=False, scope=None, backup_digest=None, source_id="source-a", shared=False):
    """Generate fixture evidence independently of verification. Optional single-scope API control."""
    decisions = [dict(kind="source", object_id=source_id, sequence=1)]
    multi = scope is None
    if multi:
        scope = dict(tenant="tenant", client="client", brand="brand", campaign="campaign-a")
        decisions.extend([dict(kind="mandate", object_id="mandate", sequence=4), dict(kind="source", object_id="source-b", sequence=2)])
    points = [dict(scope=scope, stream="journal-a", epoch=1, start=40, decisions=decisions)]
    if multi:
        points.append(dict(scope=scope | {"campaign": "campaign-b"}, stream="journal-b", epoch=1, start=11, decisions=[dict(kind="source", object_id=source_id if shared else "separate", sequence=1)]))
    snapshot = dict(format="wf22-fixture-v1", backup_id="exercise", backup_digest=checksum("fixture") if backup_digest is None else backup_digest, points=points)
    anchor = checksum(snapshot)
    events, coverage = [], []
    for i, point in enumerate(points):
        stream = {key: point[key] for key in ("scope", "stream", "epoch")}
        chain = checksum([anchor, point])
        changes = [] if quiet or i else point["decisions"]
        for n, decision in enumerate(changes, 1):
            event = dict(**stream, issuer="fixture-writer", event_id=f"w-{n}", position=point["start"] + n,
                         kind=decision["kind"], object_id=decision["object_id"], before=decision["sequence"],
                         after=decision["sequence"] + 1, operation="withdrawn")
            event["receipt"] = checksum(event)
            chain = checksum([chain, event["receipt"]])
            events.append(event)
        coverage.append(dict(**stream, start=point["start"], high=point["start"] + len(changes),
                             count=len(changes), chain=chain, quiet=not changes))
    proof = dict(issuer="fixture-writer", anchor=anchor, fence="fixture-fence", coverage=coverage)
    return dict(snapshot=snapshot, target=deepcopy([p["scope"] for p in points]), events=deepcopy(events),
                proof=deepcopy(proof), reread=deepcopy(proof))


def drill(*, evidence=False):
    active, silent = example(), example(quiet=True)
    unconfirmed = deepcopy(silent["proof"])
    unconfirmed["coverage"][1]["quiet"] = False
    cases = {
        "missing_writer": active | {"proof": None},
        "missing_scope": active | {"target": active["target"][:1]},
        "unconfirmed": silent | {"proof": unconfirmed, "reread": deepcopy(unconfirmed)},
        "gap": active | {"events": active["events"][::2]},
        "late": silent | {"reread": active["proof"]},
        "shared": example(shared=True),
        "withdrawals": active,
        "control": silent,
    }
    reports = {name: check(**case) for name, case in cases.items()}
    if evidence:
        return {"fixtures": cases, "fixture_digest": checksum(cases), "reports": reports}
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", action="store_true", help="Include the built-in synthetic inputs for reproducibility.")
    print(json.dumps(drill(evidence=parser.parse_args().evidence), indent=2, sort_keys=True))
