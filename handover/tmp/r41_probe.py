import sys
sys.path.insert(0, sys.argv[1])
from app import c3_clarification as c
from app.c3_projection import Selection
from app.campaign_role_desk import Feedback
def show(model, name):
    f = model.model_fields[name]
    meta = [(type(m).__name__, getattr(m, "min_length", None), getattr(m, "max_length", None), getattr(m, "pattern", None)) for m in f.metadata]
    print(model.__name__, name, "| annotation:", f.annotation, "| metadata:", meta)
show(c.Proposal, "claim"); show(c.Proposal, "claim_digest"); show(c.Proposal, "document")
show(Selection, "workspace_brief_id"); show(Selection, "target"); show(Selection, "claims"); show(Selection, "locale"); show(Selection, "currency")
show(Feedback, "entity_id"); show(Feedback, "note")
target = Selection.model_fields["target"].annotation
print("Target:", target, {k: (v.annotation, [(type(m).__name__, getattr(m, "min_length", None), getattr(m, "max_length", None), getattr(m, "pattern", None)) for m in v.metadata]) for k, v in target.model_fields.items()})
