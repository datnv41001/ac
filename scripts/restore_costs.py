"""WF-22. Compare synthetic evidence with a closed pool ledger, without posting or restoring.

Amounts are integer micro-USD. Scope, ordered invoice requests and token observations
must be supplied separately from the ledger. Matching samples do not authenticate a source.
"""
import argparse
import json
from collections import defaultdict
from copy import deepcopy
from typing import Annotated, Literal

from pydantic import Field, NonNegativeInt, PositiveInt, ValidationError

from scripts.restore_authority import Digest, Identifier, Record, Scope, checksum, example
from scripts.restore_rehearsal import Blocked, expected_point

Reference = Annotated[str, Field(min_length=1, max_length=160, pattern=r"\S")]
Month = Annotated[str, Field(pattern=r"^[1-9][0-9]{3}-(0[1-9]|1[0-2])-01$")]
Amount = Annotated[int, Field(ge=0, le=100_000_000_000_000)]


class Usage(Record):
    inputs: PositiveInt
    outputs: PositiveInt
    input_rate: NonNegativeInt
    output_rate: NonNegativeInt

    def price(self):
        # Same units and one rounding operation as Gateway.price at reservation time.
        return (self.inputs * self.input_rate + self.outputs * self.output_rate + 999_999) // 1_000_000


class Invoice(Record):
    ref: Reference
    amount: Amount


class AttemptKey(Record):
    tenant: Identifier
    run: Identifier
    attempt: Identifier
    month: Month


class Attempt(AttemptKey):
    reserved: NonNegativeInt
    sent: bool
    closed: bool
    usage: Usage | None
    receipts: list[Invoice]


class Posting(AttemptKey):
    event: Literal["hold", "unsent", "usage", "receipt"]
    held: int
    spent: int
    ref: Reference | None = None
    absolute: Amount | None = None


class Run(Record):
    scope: Scope
    run: Identifier
    exposure: NonNegativeInt


class Batch(Record):
    binding: Digest
    inventory: Digest
    runs: list[Run] = Field(min_length=1)
    attempts: list[Attempt] = Field(min_length=1)
    ledger: list[Posting]


def inventory_digest(binding, runs, attempts):
    """Pin before comparing. Only exact retries may disappear without changing the pin."""
    run_map = [(run["run"], run["scope"]) for run in runs]
    pinned = []
    for attempt in attempts:
        invoices = [(item["ref"], item["amount"]) for item in attempt["receipts"]]
        pinned.append(attempt | {"receipts": list(dict.fromkeys(invoices))})
    return checksum([binding, sorted(run_map, key=lambda r: r[0]), sorted(pinned, key=lambda a: a["attempt"])])


def _entries(attempt, seen):
    if not attempt.closed:
        raise Blocked("OPEN_ATTEMPT")
    key = {field: getattr(attempt, field) for field in AttemptKey.model_fields}
    held, spent = attempt.reserved, 0
    rows = [Posting(**key, event="hold", held=held, spent=0)]
    if not attempt.sent:
        if attempt.usage or attempt.receipts:
            raise Blocked("UNSENT")
        rows.append(Posting(**key, event="unsent", held=-held, spent=0))
        return rows, 0, 0
    if attempt.usage:
        spent = attempt.usage.price()
        if spent > held:
            raise Blocked("USAGE_OVER_HOLD")
        rows.append(Posting(**key, event="usage", held=-held, spent=spent))
        held = 0
    for invoice in attempt.receipts:
        identity = (attempt.tenant, invoice.ref)
        original = (attempt.attempt, invoice.amount)
        if identity in seen:
            if seen[identity] != original:
                raise Blocked("RECEIPT_CONFLICT")
            # Replaying an earlier bill after a refund must not undo the correction.
            continue
        seen[identity] = original
        rows.append(Posting(**key, event="receipt", held=-held, spent=invoice.amount - spent,
                            ref=invoice.ref, absolute=invoice.amount))
        held, spent = 0, invoice.amount
    return rows, held, spent


def _compare(case, batch):
    point = expected_point(case)
    if point.binding != batch.binding:
        raise Blocked("BINDING")
    scopes = {Scope.model_validate(p["scope"]) for p in case["snapshot"]["points"]}
    runs = {r.run: r for r in batch.runs}
    attempts = {a.attempt for a in batch.attempts}
    if (len(runs) != len(batch.runs) or len(attempts) != len(batch.attempts)
            or set(runs) != {a.run for a in batch.attempts} or any(r.scope not in scopes for r in batch.runs)):
        raise Blocked("INVENTORY")
    # Interleaved attempts are allowed. Preserve the original order within each one.
    posted = defaultdict(list)
    for row in batch.ledger:
        posted[row.attempt].append(row)
    if set(posted) != attempts:
        raise Blocked("LEDGER_MISMATCH")
    seen, exposure = {}, defaultdict(int)
    held = spent = pending = 0
    for attempt in batch.attempts:
        if runs[attempt.run].scope.tenant != attempt.tenant:
            raise Blocked("INVENTORY")
        rows, h, s = _entries(attempt, seen)
        if rows != posted[attempt.attempt]:
            raise Blocked("LEDGER_MISMATCH")
        exposure[attempt.run] += h + s
        held += h
        spent += s
        if attempt.sent and attempt.usage is None and not attempt.receipts:
            pending += 1
    if any(exposure[run.run] != run.exposure for run in batch.runs):
        raise Blocked("EXPOSURE")
    inventory = inventory_digest(batch.binding, [r.model_dump() for r in batch.runs], [a.model_dump() for a in batch.attempts])
    if inventory != batch.inventory:
        raise Blocked("INVENTORY")
    return dict(costs="PENDING" if pending else "MATCHED", binding=batch.binding, held=held, spent=spent,
                pending=pending, rows=len(batch.ledger), ledger_digest=checksum([r.model_dump() for r in batch.ledger]))


def audit(*, case, **evidence):
    result = dict(restore="BLOCKED", synthetic=True, isolation_verified=False)
    if not isinstance(case, dict) or set(case) != {"snapshot", "target", "events", "proof", "reread"}:
        return result | dict(costs="BLOCKED", reason="INVALID_HISTORY")
    try:
        return result | _compare(case, Batch.model_validate(evidence))
    except ValidationError:
        return result | dict(costs="BLOCKED", reason="INVALID_COST_EVIDENCE")
    except Blocked as error:
        return result | dict(costs="BLOCKED", reason=str(error))


def fixture(*, settled=False):
    case = example()
    run = dict(run="run-a", scope=deepcopy(case["target"][0]), exposure=31 if settled else 731)
    first = dict(tenant="tenant", run="run-a", attempt="first", month="2026-11-01")
    second = first | dict(attempt="second", month="2026-12-01")
    bill, refund = dict(ref="bill", amount=350), dict(ref="refund", amount=0)
    attempts = [
        dict(**first, reserved=700, closed=True, sent=True, usage=None, receipts=[bill, refund, bill.copy()] if settled else []),
        dict(**second, reserved=200, closed=True, sent=True, receipts=[],
             usage=dict(inputs=10, outputs=10, input_rate=1_000_001, output_rate=2_000_000)),
    ]
    ledger = [
        dict(**first, event="hold", held=700, spent=0),
        dict(**second, event="hold", held=200, spent=0),
        dict(**second, event="usage", held=-200, spent=31),
    ]
    if settled:
        ledger.extend([
            dict(**first, event="receipt", held=-700, spent=350, ref="bill", absolute=350),
            dict(**first, event="receipt", held=0, spent=-350, ref="refund", absolute=0),
        ])
    binding = expected_point(case).binding
    return dict(case=case, binding=binding, inventory=inventory_digest(binding, [run], attempts),
                runs=[run], attempts=attempts, ledger=ledger)


def drill():
    unknown, refunded = fixture(), fixture(settled=True)
    duplicate, conflict, lost, late = deepcopy(unknown), deepcopy(refunded), deepcopy(unknown), deepcopy(refunded)
    duplicate["ledger"].append(duplicate["ledger"][2])
    conflict["attempts"][0]["receipts"][-1]["amount"] += 1
    lost["ledger"].pop(0)
    late["case"]["reread"]["fence"] = "changed"
    omitted = deepcopy(refunded)
    omitted["attempts"].pop(0)
    omitted["ledger"] = omitted["ledger"][1:3]
    return {label: audit(**data) for label, data in dict(
        unknown=unknown, refunded=refunded, duplicate_usage=duplicate, conflict=conflict, lost_hold=lost, late=late, omitted=omitted,
    ).items()}


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(drill(), indent=2, sort_keys=True))
