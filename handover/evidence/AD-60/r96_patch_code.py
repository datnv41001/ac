"""Run 96: add the model, the SQLite guards and the routes of AD-60 part four, move the apply chain and the startup contract
to version 5. Every replacement is asserted to match exactly once. Usage: r96_patch_code.py <repo> <W>"""
from pathlib import Path
import sys

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
W = W / "tmp"


def patch(path, swaps, append=None):
    s = path.read_text(encoding="utf-8")
    for old, new in swaps:
        assert s.count(old) == 1, (path.name, old[:70], s.count(old))
        s = s.replace(old, new)
    if append:
        anchor, text = append
        assert s.count(anchor) == 1 and s.endswith(anchor), (path.name, "append anchor")
        s = s + text
    path.write_text(s, encoding="utf-8", newline="")
    print("patched", path.name, len(s.split("\n")), "lines")


MODEL = '''class InfluenceEventTask(Base):
    """One event task of a brief that was handed over (part four); whether it is overdue is computed when it is read."""

    __tablename__ = "influence_event_tasks"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "brief_id"], ["influence_briefs.tenant_id", "influence_briefs.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("length(trim(title)) > 0", name="influence_event_tasks_title"),
        CheckConstraint("status IN ('todo','done')", name="influence_event_tasks_status"),
        CheckConstraint("(status = 'done' AND done_at IS NOT NULL AND done_by IS NOT NULL)"
                        " OR (status = 'todo' AND done_at IS NULL AND done_by IS NULL)", name="influence_event_tasks_finished"),
        CheckConstraint("version > 0", name="influence_event_tasks_version"),
        CheckConstraint("length(request_digest) = 64", name="influence_event_tasks_digest"),
        Index("ix_influence_event_tasks_brief", "tenant_id", "brief_id", "deadline"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    brief_id: Mapped[str] = mapped_column(String(36))
    title: Mapped[str] = mapped_column(String(160))
    assignee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(8))
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    done_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    version: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


CONTENT = ("name", "outlet", "topic",'''

GUARDS = '''
# Event tasks (part four). Mirrored: the rules that need no actor; who changes a task (staff) is kept by the application on
# this branch. A finish is read with `IS NOT NULL` and the born state with `<>` or `IS NOT NULL` on purpose.
TASK_GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_first BEFORE INSERT ON influence_event_tasks
       WHEN NEW.version <> 1 OR NEW.status <> 'todo' OR NEW.done_at IS NOT NULL OR NEW.done_by IS NOT NULL
         OR NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='handed_over')
         OR NOT EXISTS (SELECT 1 FROM memberships m WHERE m.tenant_id=NEW.tenant_id AND m.user_id=NEW.assignee_id
                        AND m.role IN ('editor','admin','owner'))
       BEGIN SELECT RAISE(ABORT,'An event task starts at its first version, still to do, on a brief that was handed over, with a staff member in charge'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_fixed BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.brief_id IS NOT OLD.brief_id OR NEW.title IS NOT OLD.title
         OR NEW.deadline IS NOT OLD.deadline OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key
         OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'An event task keeps its brief, its title, its deadline, its author and its request'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_changed BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.assignee_id IS OLD.assignee_id AND NEW.status IS OLD.status AND NEW.done_at IS OLD.done_at AND NEW.done_by IS OLD.done_by
       BEGIN SELECT RAISE(ABORT,'A change of an event task changes something'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_version BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.version IS NOT OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'Every change of an event task moves its version by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_open BEFORE UPDATE ON influence_event_tasks
       WHEN (NEW.assignee_id IS NOT OLD.assignee_id OR NEW.status IS NOT OLD.status OR NEW.done_at IS NOT OLD.done_at OR NEW.done_by IS NOT OLD.done_by)
         AND OLD.status = 'done'
       BEGIN SELECT RAISE(ABORT,'A finished event task takes no change'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_assignee BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.assignee_id IS NOT OLD.assignee_id
         AND (OLD.status = 'done'
              OR NOT EXISTS (SELECT 1 FROM memberships m WHERE m.tenant_id=NEW.tenant_id AND m.user_id=NEW.assignee_id
                             AND m.role IN ('editor','admin','owner')))
       BEGIN SELECT RAISE(ABORT,'The staff member in charge of an event task is a staff member of the tenant, and changes before the task is finished'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_done BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.status IS NOT OLD.status
         AND NOT (OLD.status = 'todo' AND NEW.status = 'done' AND NEW.done_at IS NOT NULL AND NEW.done_by IS NOT NULL)
       BEGIN SELECT RAISE(ABORT,'An event task is finished once, with the time and the author of the finish; it never goes back'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_done_together BEFORE UPDATE ON influence_event_tasks
       WHEN NEW.status IS OLD.status AND (NEW.done_at IS NOT OLD.done_at OR NEW.done_by IS NOT OLD.done_by)
       BEGIN SELECT RAISE(ABORT,'The time and the author of the finish are written with the finish'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_event_task_kept BEFORE DELETE ON influence_event_tasks
       BEGIN SELECT RAISE(ABORT,'An event task is never removed'); END""",
)
'''

patch(repo / "app" / "influence_execution_models.py", [
    ('CONTENT = ("name", "outlet", "topic",', MODEL),
    ('outcome, of the pointer and of the mark move one at a time."""',
     'outcome, of the pointer and of the mark move one at a time. Part four: the event tasks of a brief, finished once, overdue only as read."""'),
    ("       BEGIN SELECT RAISE(ABORT,'The approvals of the client on an agreement line are append-only'); END\"\"\",\n)\n",
     "       BEGIN SELECT RAISE(ABORT,'The approvals of the client on an agreement line are append-only'); END\"\"\",\n)" + GUARDS),
    ("        for guard in GUARDS + DRAFT_GUARDS + AGREEMENT_GUARDS:\n", "        for guard in GUARDS + DRAFT_GUARDS + AGREEMENT_GUARDS + TASK_GUARDS:\n"),
    ('           "InfluenceAgreement", "InfluenceAgreementRevision", "InfluenceAgreementApproval"]',
     '           "InfluenceAgreement", "InfluenceAgreementRevision", "InfluenceAgreementApproval", "InfluenceEventTask"]'),
])
ROUTES_END = ('    audit(db, membership, user, "influence.agreement_contract", brief, agreement_id=row.id, contract=row.contract)\n'
              "    result = agreement_views(db, [row])[0]\n    db.commit()\n    return result\n")
patch(repo / "app" / "influence_execution.py", [
    ("import re\nfrom typing import Literal\n", "import re\nfrom datetime import timezone\nfrom typing import Literal\n"),
    ("from pydantic import BaseModel, ConfigDict, Field\n", "from pydantic import AwareDatetime, BaseModel, ConfigDict, Field\n"),
    ("from .influence_execution_models import InfluenceDraft as Draft\n",
     "from .influence_execution_models import InfluenceDraft as Draft\nfrom .influence_execution_models import InfluenceEventTask as EventTask\n"),
    ("from .models import User, new_id\n", "from .models import Membership, User, new_id\n"),
    ("and takes its contract drafted, sent_outside, signed, the last step only after that approval. The product sends nothing,\n"
     "signs nothing and pays nothing.\"\"\"\n",
     "and takes its contract drafted, sent_outside, signed, the last step only after that approval. Part four: the event tasks of\n"
     "a brief (a title, a deadline with its UTC offset, a staff member in charge), finished once, overdue only as computed when\n"
     "they are read. The product sends nothing, signs nothing and pays nothing.\"\"\"\n"),
], append=(ROUTES_END, (W / "r96_routes_part4.txt").read_text(encoding="utf-8")))
patch(repo / "migrations" / "apply.py", [
    ('            conn.execute((HERE / "influence" / "004_agreements.sql").read_text(encoding="utf-8"))\n'
     '        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() != [(1,), (2,), (3,), (4,)]:\n',
     '            conn.execute((HERE / "influence" / "004_agreements.sql").read_text(encoding="utf-8"))\n'
     '        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,)]:\n'
     '            conn.execute((HERE / "influence" / "005_event_tasks.sql").read_text(encoding="utf-8"))\n'
     '        if conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() != [(1,), (2,), (3,), (4,), (5,)]:\n'),
])
patch(repo / "migrations" / "influence_contract.py", [
    ('"""The influence line is installed whole when its own version table exists and holds versions 1, 2, 3 and 4."""',
     '"""The influence line is installed whole when its own version table exists and holds versions 1, 2, 3, 4 and 5."""'),
    (") == [1, 2, 3, 4]", ") == [1, 2, 3, 4, 5]"),
])
