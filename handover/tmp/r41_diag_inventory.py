"""Bite check of the pinned-inventory test, by two changes made in memory only (no file is touched):
 1. a new route whose body model carries an identifier field with a name that does not end with `id`;
 2. a new identifier field on the body model of an existing route.
Usage: r41_diag_inventory.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests"))
from pydantic import BaseModel, Field  # noqa: E402
from pydantic.fields import FieldInfo  # noqa: E402
import test_body_identifier_inventory as t  # noqa: E402


def run(label):
    try:
        t.test_every_identifier_field_of_every_mutating_route_is_on_the_pinned_list()
    except AssertionError as failure:
        print(label, "RED:", str(failure).replace("\n", " ")[:420])
    else:
        print(label, "GREEN (the guard did not notice)")


print("pinned routes:", len(t.PINNED), "| pinned fields:", sum(len(fields) for fields in t.PINNED.values()), "| found now:", len(t.inventory()))


class Unit(BaseModel):
    offer: str = Field(min_length=36, max_length=36)


class Correction(BaseModel):
    correction: Unit


run("baseline:")

# 1. a new route; the identifier sits in a nested model under a name that does not end with `id`
from fastapi import APIRouter  # noqa: E402

router = APIRouter()


@router.post("/api/diagnostic-in-memory-route")
def diagnostic(body: Correction):
    return {"ok": True}


app = t.app
app.include_router(router)
run("new route:")
app.router.routes.pop()

# 2. a new identifier field on an existing body model
from app import c3_clarification  # noqa: E402

model = c3_clarification.Proposal
model.model_fields["diagnostic_offer"] = FieldInfo(annotation=str, pattern=t.ID_PATTERN)
run("new field:")
del model.model_fields["diagnostic_offer"]
run("restored:")
