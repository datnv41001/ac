"""Closed command vocabulary for the local campaign sandbox. Times carry explicit offsets."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator

from .input_rules import Day, Moment, Stored
from .intake_places import Carried, Contact
from .knowledge_contracts import Amount, Input, Ref, Unit
from .redaction import mask
from .text_hygiene import comparable

Id = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")]
Money = Annotated[int, Field(strict=True, ge=0, le=9_000_000_000_000)]
Positive = Annotated[int, Field(strict=True, ge=1, le=2_147_483_647)]
Note = Annotated[str, Field(min_length=1, max_length=480), Stored]
AdviceDigest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Seconds = Annotated[int, Field(strict=True, ge=0, le=604800)]


class Command(Input):
    request_id: Id
    plan_id: Id


class ActionTarget(Input):
    contract: Literal["sandbox-capability/1"]
    action_type: Literal["render_preview", "rehearse_placement"]
    channel: Literal["website", "organic_search", "organic_social", "paid_media", "internal"]
    destination: Literal["sandbox_page", "sandbox_search", "sandbox_social", "sandbox_ad_slot", "sandbox_review"]
    group: Literal["copy", "seo", "client_strategy", "client_measurement", "social", "ad", "creative_brief", "calendar"]
    group_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    mode: Literal["manual", "scheduled"]


class AccountRef(Input):
    """One entry of the list of ad accounts, as it was read."""

    account_id: Id
    digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Schedule(Command):
    kind: Literal["schedule"]
    action_id: Id
    deliverable_id: Id
    expected_revision: Positive
    expected_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    cost_vnd: Money
    due_at: Moment
    target: ActionTarget | None = None
    ad_account: AccountRef | None = None


class DecideAction(Command):
    kind: Literal["authorize", "cancel"]
    action_id: Id
    target_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")] | None = None  # the capability digest of the target that was read
    expected_revision: Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)] | None = None  # the revision of the action that was read
    account_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")] | None = None  # the same for its ad account


class PreviewAction(DecideAction):
    kind: Literal["preview_action"]


class RetargetAction(DecideAction):
    kind: Literal["retarget_action"]
    target: ActionTarget


class NameAccount(DecideAction):
    kind: Literal["name_account"]
    ad_account: AccountRef


class Execute(Command):
    kind: Literal["execute"]
    action_id: Id
    outcome: Literal["success", "temporary_failure"] = "success"
    preview_id: Id | None = None


class Observation(Command):
    occurred_at: Moment

    @field_validator("occurred_at", mode="before")
    @classmethod
    def explicit_time(cls, value):
        if not isinstance(value, (str, datetime)):
            raise ValueError("Send an explicit ISO timestamp with timezone")
        return value


class SessionEvent(Observation):
    kind: Literal["session"]
    session_id: Id
    actor_key: Id  # Synthetic anonymous visitor key; no email or tracking cookie.
    action_id: Id | None = None
    source_code: Carried | None = None


class Appointment(Observation):
    kind: Literal["appointment"]
    contract: Literal["service-appointment/1"]
    appointment_id: Id
    product_id: Id
    unit: Unit
    quantity: Amount
    requested_for: Moment
    service_scope: Note
    location: Note
    contact_purpose: Literal["appointment_request"]
    session_id: Id | None = None


class IntakeAppointment(Appointment):
    """Internal request whose approved brief can ask for a shift before booking a time."""

    contract: Literal["service-intake/2"]
    quantity: Amount | None
    requested_for: Moment | None
    location: Note | None


class AppointmentDecision(Observation):
    kind: Literal["appointment_decision"]
    appointment_id: Id
    expected_revision: Positive
    step: Literal["confirm","assign","reassign","reschedule","complete","cancel","no_show"]
    assignee_id: Id | None = None
    confirmed_for: Moment | None = None
    feedback: Note | None = None


class MaterialsRequest(Input):
    schema_id: Literal["materials_v1"]
    application: Note
    delivery_access: Note | None = None


class ServiceRequest(Input):
    schema_id: Literal["service_v1"]
    service_scope: Note
    equipment_type: Note | None = None


class SeatsRequest(Input):
    schema_id: Literal["seats_v1"]
    program: Note
    delivery_mode: Literal["onsite", "online", "hybrid"]


CommercialDetails = Annotated[MaterialsRequest | ServiceRequest | SeatsRequest, Field(discriminator="schema_id")]


class ManualConsent(Input):
    channel: Literal["phone", "message", "showroom"]
    given_at: Moment
    evidence: Note
    version: Literal["v1"]

    @field_validator("evidence")
    @classmethod
    def safe_summary(cls, text):
        if not comparable(text).strip() or mask(text) != text:
            raise ValueError("Tóm tắt lời đồng ý, bỏ thông tin liên hệ và dữ liệu nhạy cảm.")
        return text


class RFQ(Observation):
    kind: Literal["rfq"]
    rfq_id: Id
    product_id: Id
    unit: Unit
    quantity: Amount | None = None
    location: Note | None = None
    required_date: Day | None = None
    contact_purpose: Literal["quote_request", "none"]
    session_id: Id | None = None
    details: CommercialDetails | None = None
    place_id: Ref | None = None
    source_code: Carried | None = None
    channel: Contact | None = None
    manual_consent: ManualConsent | None = None


class CompleteRFQ(Command):
    kind: Literal["complete_rfq"]
    rfq_id: Id
    expected_revision: Positive
    quantity: Amount
    location: Note
    required_date: Day
    contact_purpose: Literal["quote_request"]
    details: CommercialDetails | None = None


OutcomeFactor = Literal["price", "timing", "fit", "supply", "other"]


class Sales(Observation):
    kind: Literal["sales"]
    rfq_id: Id
    advice_digest: AdviceDigest | None = None
    expected_revision: Positive
    step: Literal["refer", "assign", "reassign", "accept", "reject", "quote", "order", "confirm", "refund", "cancel", "correct"]
    assignee_id: Id | None = None
    amount_vnd: Money | None = None
    reason: Note | None = None
    response_due_at: Moment | None = None
    outcome_factor: OutcomeFactor | None = None


class Consultation(Observation):
    """Only the named, currently granted Sales recipient can record this follow-up."""

    kind: Literal["consultation"]
    rfq_id: Id
    advice_digest: AdviceDigest | None = None
    expected_revision: Positive
    note: Note
    quantity: Amount | None = None
    location: Note | None = None
    required_date: Day | None = None


class Labor(Command):
    kind: Literal["labor"]
    package_id: Id
    phase: Literal["clarification", "editing", "qa", "production", "rework"]
    seconds: Seconds
    allocated_cost_vnd: Money | None = None
    observation: Note


class DelayWorkOrder(Command):
    """A late input of the active plan: the days its package slips and why."""

    kind: Literal["delay_work_order"]
    package_id: Id
    slip_days: Annotated[int, Field(strict=True, ge=1, le=365)]
    reason: Note


class UnitReceipt(Command):
    kind: Literal["unit_receipt"]
    package_id: Id
    review_id: Id


class CostClose(Command):
    kind: Literal["close_unit_cost"]
    package_id: Id
    nonlabor_vnd: Money
    manual_baseline_seconds: Seconds | None = None
    basis: Note


class MeterLine(Input):
    category: Literal["model","compute","tools","human"]
    allocation_id: Id
    amount_vnd: Money


class ReconcileCost(Command):
    kind: Literal["verify_unit_cost"]
    package_id: Id
    inventory_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    lines: Annotated[list[MeterLine], Field(min_length=4,max_length=4)]
    signature: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Optimization(Command):
    kind: Literal["propose_optimization", "approve_optimization"]
    proposal_id: Id


class SpendForecast(Input):
    """What the spend is expected to cost and to bring: an estimate as two ranges, with its assumptions and its source."""

    spend_low_vnd: Money
    spend_high_vnd: Money
    result_name: Note
    result_low: Money
    result_high: Money
    assumptions: Annotated[list[Note], Field(min_length=1, max_length=8)]
    source: Note

    @model_validator(mode="after")
    def ordered(self):
        if self.spend_low_vnd > self.spend_high_vnd or self.result_low > self.result_high:
            raise ValueError("A forecast range runs from low to high")
        return self


class ProposeSpendLock(Command):
    kind: Literal["propose_spend_lock"]
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    forecast: SpendForecast
    cap_vnd: Money
    owner_id: Id


class ApproveSpendLock(Command):
    kind: Literal["approve_spend_lock"]
    expected_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


SandboxCommand = Annotated[
    Schedule | DecideAction | PreviewAction | RetargetAction | NameAccount | Execute | SessionEvent | RFQ | CompleteRFQ | Sales | Labor | DelayWorkOrder | UnitReceipt | CostClose | ReconcileCost | Optimization | ProposeSpendLock | ApproveSpendLock | Appointment | AppointmentDecision,
    Field(discriminator="kind"),
]
