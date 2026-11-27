"""SQLAlchemy 2 models. Portable types only (String/Integer/JSON/DateTime) so the same schema runs on Postgres."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    event,
    select,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from .crypto import FieldCipher
from .db import Base, UTCDateTime
from .domain import (
    AlertClass,
    DeliveryStatus,
    Hazard,
    Role,
    SourceClass,
    TermsStatus,
    Voice,
    voice_for,
)

_cipher: FieldCipher | None = None


def set_cipher(c: FieldCipher) -> None:
    global _cipher
    _cipher = c


class EncryptedString(TypeDecorator):
    """Application-level encryption at rest for sensitive columns (phone numbers, TOTP secrets)."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect):  # type: ignore[no-untyped-def]
        if value is None:
            return None
        if _cipher is None:
            raise RuntimeError("field cipher not configured")
        return _cipher.encrypt(value)

    def process_result_value(self, value: str | None, dialect):  # type: ignore[no-untyped-def]
        if value is None:
            return None
        if _cipher is None:
            raise RuntimeError("field cipher not configured")
        return _cipher.decrypt(value)


def _enum(e: type, name: str) -> SAEnum:
    return SAEnum(e, name=name, native_enum=False, create_constraint=True, values_callable=lambda x: [i.value for i in x], length=32)


class Place(Base):
    __tablename__ = "places"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(12))  # county | subcounty
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("places.id"), nullable=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    region: Mapped[str] = mapped_column(String(60), default="")
    station_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gap_note: Mapped[str] = mapped_column(String(240), default="")
    __table_args__ = (CheckConstraint("kind in ('county','subcounty')", name="ck_place_kind"),)


class Source(Base):
    """A data provider with licence/terms status, attribution, cadence, stale threshold and on/off switch."""

    __tablename__ = "sources"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    short: Mapped[str] = mapped_column(String(40))
    source_class: Mapped[SourceClass] = mapped_column(_enum(SourceClass, "source_class"))
    adapter: Mapped[str] = mapped_column(String(30))  # cap | forecast | rainfall | community
    url: Mapped[str] = mapped_column(String(300), default="")
    cadence: Mapped[str] = mapped_column(String(120), default="")
    max_age_minutes: Mapped[int] = mapped_column(Integer, default=60)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    live_fetch_enabled: Mapped[bool] = mapped_column(Boolean, default=False)  # CLI live fetch: off by default
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    terms_status: Mapped[TermsStatus] = mapped_column(_enum(TermsStatus, "terms_status"))
    terms_note: Mapped[str] = mapped_column(Text, default="")
    attribution: Mapped[str] = mapped_column(String(300), default="")
    data_class: Mapped[str] = mapped_column(String(40), default="synthetic test data")
    allowed_senders: Mapped[list[str]] = mapped_column(JSON, default=list)
    min_fetch_interval_s: Mapped[int] = mapped_column(Integer, default=600)
    last_attempt_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_error: Mapped[str] = mapped_column(String(300), default="")
    etag: Mapped[str] = mapped_column(String(200), default="")


class IngestedMessage(Base):
    __tablename__ = "ingested_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))
    cap_identifier: Mapped[str] = mapped_column(String(200), default="")
    sender: Mapped[str] = mapped_column(String(200), default="")
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    msg_type: Mapped[str] = mapped_column(String(12), default="")
    retrieved_at: Mapped[datetime] = mapped_column(UTCDateTime)
    raw_xml: Mapped[str] = mapped_column(Text)
    checksum: Mapped[str] = mapped_column(String(64), index=True)
    result: Mapped[str] = mapped_column(String(10))  # accepted | rejected
    reasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    checks: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    source: Mapped[Source] = relationship()
    __table_args__ = (
        CheckConstraint("result in ('accepted','rejected')", name="ck_msg_result"),
        Index("ix_msg_ident", "source_id", "sender", "cap_identifier", "sent_at"),
    )


class Risk(Base):
    """One displayed hazard item. ``source_class`` decides the provenance voice; official needs an accepted CAP message."""

    __tablename__ = "risks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ref: Mapped[str] = mapped_column(String(60), unique=True)
    source_class: Mapped[SourceClass] = mapped_column(_enum(SourceClass, "risk_source_class"))
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))
    message_id: Mapped[int | None] = mapped_column(ForeignKey("ingested_messages.id"), nullable=True)
    hazard: Mapped[Hazard] = mapped_column(_enum(Hazard, "hazard"))
    level: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(300))
    published_at: Mapped[datetime] = mapped_column(UTCDateTime)
    valid_from: Mapped[datetime] = mapped_column(UTCDateTime)
    valid_to: Mapped[datetime] = mapped_column(UTCDateTime)
    certainty: Mapped[str] = mapped_column(String(80), default="")
    urgency: Mapped[str] = mapped_column(String(40), default="")
    severity: Mapped[str] = mapped_column(String(40), default="")
    uncertainty: Mapped[str] = mapped_column(Text, default="")
    why: Mapped[str] = mapped_column(Text, default="")
    issuer: Mapped[str] = mapped_column(String(200), default="")
    coverage_text: Mapped[str] = mapped_column(Text, default="")
    geometry: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    place_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    actions: Mapped[dict[str, list[str]]] = mapped_column(JSON, default=dict)
    web_url: Mapped[str] = mapped_column(String(400), default="")
    data_class: Mapped[str] = mapped_column(String(40), default="synthetic test data")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    cancelled: Mapped[bool] = mapped_column(Boolean, default=False)
    superseded_by_id: Mapped[int | None] = mapped_column(ForeignKey("risks.id"), nullable=True)
    alert_state: Mapped[str] = mapped_column(String(24), default="pending")
    alerts_generated_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    source: Mapped[Source] = relationship()
    message: Mapped[IngestedMessage | None] = relationship()
    __table_args__ = (
        CheckConstraint("level between 1 and 4", name="ck_risk_level"),
        CheckConstraint("source_class != 'official_warning' OR message_id IS NOT NULL", name="ck_official_needs_cap"),
        CheckConstraint("source_class = 'official_warning' OR level <= 3", name="ck_guidance_level_cap"),
        CheckConstraint(
            "alert_state in ('pending','generated','skipped_expired','superseded','not_applicable')", name="ck_risk_alert_state"
        ),
        Index("ix_risk_class_valid", "source_class", "valid_to"),
    )

    @property
    def voice(self) -> Voice:
        return voice_for(
            self.source_class,
            has_accepted_cap=bool(self.message_id and self.message and self.message.result == "accepted"),
            source_is_official=bool(self.source and self.source.source_class is SourceClass.OFFICIAL_WARNING),
        )

    @property
    def is_official(self) -> bool:
        return self.voice is Voice.OFFICIAL


@event.listens_for(Risk, "before_insert")
def _risk_guard(mapper, connection, target: Risk) -> None:  # type: ignore[no-untyped-def]
    """Data-model enforcement: only an accepted CAP message from an official-class source may create an official risk."""
    if target.source_class is SourceClass.OFFICIAL_WARNING:
        row = connection.execute(
            select(Source.source_class, IngestedMessage.result)
            .select_from(IngestedMessage)
            .join(Source, Source.id == IngestedMessage.source_id)
            .where(IngestedMessage.id == target.message_id)
        ).first()
        if row is None or row[0] != SourceClass.OFFICIAL_WARNING or row[1] != "accepted":
            raise ValueError("official_warning risk requires an accepted CAP message from an official source")
        src = connection.execute(select(Source.source_class).where(Source.id == target.source_id)).scalar_one()
        if src != SourceClass.OFFICIAL_WARNING:
            raise ValueError("official_warning risk requires an official-class source")
    else:
        src = connection.execute(select(Source.source_class).where(Source.id == target.source_id)).scalar_one_or_none()
        if src == SourceClass.OFFICIAL_WARNING:
            raise ValueError("non-official risk may not use an official-class source")


class ForecastSnapshot(Base):
    __tablename__ = "forecast_snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))
    place_id: Mapped[str] = mapped_column(ForeignKey("places.id"), index=True)
    retrieved_at: Mapped[datetime] = mapped_column(UTCDateTime)
    model_run_at: Mapped[datetime] = mapped_column(UTCDateTime)
    current: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    daily: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    source: Mapped[Source] = relationship()


class HistoricalRainfall(Base):
    __tablename__ = "historical_rainfall"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset: Mapped[str] = mapped_column(String(40))
    version: Mapped[str] = mapped_column(String(40))
    place_id: Mapped[str] = mapped_column(ForeignKey("places.id"))
    year: Mapped[int] = mapped_column(Integer)
    dekad: Mapped[int] = mapped_column(Integer)  # 1..36
    rain_mm: Mapped[float] = mapped_column(Float)
    __table_args__ = (UniqueConstraint("dataset", "version", "place_id", "year", "dekad", name="uq_rain"),)


class ReportedImpact(Base):
    __tablename__ = "reported_impacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    place_id: Mapped[str] = mapped_column(ForeignKey("places.id"))
    year: Mapped[int] = mapped_column(Integer)
    dekad: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(Text)
    source_credit: Mapped[str] = mapped_column(String(200))
    data_class: Mapped[str] = mapped_column(String(40), default="synthetic test data")


class HistoryComputation(Base):
    __tablename__ = "history_computations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    method_version: Mapped[str] = mapped_column(String(20))
    params: Mapped[dict[str, Any]] = mapped_column(JSON)
    inputs_hash: Mapped[str] = mapped_column(String(64))
    result_checksum: Mapped[str] = mapped_column(String(64), index=True)


class Organization(Base):
    __tablename__ = "organizations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    kind: Mapped[str] = mapped_column(String(20), default="county")  # county | ngo
    place_ids: Mapped[list[str]] = mapped_column(JSON, default=list)  # county scope for moderation


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[Role] = mapped_column(_enum(Role, "role"), default=Role.USER)
    org_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    totp_secret: Mapped[str | None] = mapped_column(EncryptedString, nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    org: Mapped[Organization | None] = relationship()

    @property
    def is_privileged(self) -> bool:
        return self.role in (Role.OPERATOR, Role.ADMIN)


class Subscription(Base):
    __tablename__ = "subscriptions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    place_id: Mapped[str] = mapped_column(ForeignKey("places.id"))
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    phone: Mapped[str | None] = mapped_column(EncryptedString, nullable=True)
    hazards: Mapped[list[str]] = mapped_column(JSON, default=list)
    min_level: Mapped[int] = mapped_column(Integer, default=1)
    channels: Mapped[list[str]] = mapped_column(JSON, default=list)  # email | sms
    language: Mapped[str] = mapped_column(String(4), default="en")
    digest_optin: Mapped[bool] = mapped_column(Boolean, default=False)
    quiet_start: Mapped[int | None] = mapped_column(Integer, nullable=True)  # hour 0-23 EAT
    quiet_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    consent_at: Mapped[datetime] = mapped_column(UTCDateTime)
    manage_token_hash: Mapped[str] = mapped_column(String(64), index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    place: Mapped[Place] = relationship()
    __table_args__ = (CheckConstraint("min_level between 1 and 4", name="ck_sub_level"),)


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_class: Mapped[AlertClass] = mapped_column(_enum(AlertClass, "alert_class"))
    risk_id: Mapped[int | None] = mapped_column(ForeignKey("risks.id"), nullable=True)
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    place_id: Mapped[str | None] = mapped_column(ForeignKey("places.id"), nullable=True)
    hazard: Mapped[str] = mapped_column(String(16), default="")
    level: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    risk: Mapped[Risk | None] = relationship()
    place: Mapped[Place | None] = relationship()
    deliveries: Mapped[list[Delivery]] = relationship(back_populates="alert", order_by="Delivery.id")
    __table_args__ = (
        CheckConstraint("alert_class != 'official' OR risk_id IS NOT NULL", name="ck_official_alert_needs_risk"),
    )


@event.listens_for(Alert, "before_insert")
def _alert_guard(mapper, connection, target: Alert) -> None:  # type: ignore[no-untyped-def]
    """A non-official risk can never produce an alert labelled official; official alerts need an official accepted risk."""
    if target.risk_id is None:
        if target.alert_class is AlertClass.OFFICIAL:
            raise ValueError("official alert requires a risk")
        return
    row = connection.execute(select(Risk.source_class, Risk.message_id).where(Risk.id == target.risk_id)).first()
    if row is None:
        raise ValueError("unknown risk")
    is_off = row[0] == SourceClass.OFFICIAL_WARNING and row[1] is not None
    if target.alert_class is AlertClass.OFFICIAL and not is_off:
        raise ValueError("a non-official risk cannot produce an alert labelled official")
    if target.alert_class is AlertClass.GUIDANCE_NOTICE and row[0] == SourceClass.OFFICIAL_WARNING:
        raise ValueError("guidance notices may only be built from non-official risks")


class Delivery(Base):
    __tablename__ = "deliveries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"), index=True)
    subscription_id: Mapped[int | None] = mapped_column(ForeignKey("subscriptions.id"), nullable=True)
    channel: Mapped[str] = mapped_column(String(8))
    status: Mapped[DeliveryStatus] = mapped_column(_enum(DeliveryStatus, "delivery_status"))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    reason: Mapped[str] = mapped_column(String(300), default="")
    next_attempt_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    provider_ref: Mapped[str] = mapped_column(String(80), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    alert: Mapped[Alert] = relationship(back_populates="deliveries")
    subscription: Mapped[Subscription | None] = relationship()
    attempts_log: Mapped[list[DeliveryAttempt]] = relationship(back_populates="delivery", order_by="DeliveryAttempt.id")
    __table_args__ = (CheckConstraint("channel in ('email','sms')", name="ck_delivery_channel"),)


class DeliveryAttempt(Base):
    __tablename__ = "delivery_attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    delivery_id: Mapped[int] = mapped_column(ForeignKey("deliveries.id"), index=True)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
    outcome: Mapped[str] = mapped_column(String(16))
    detail: Mapped[str] = mapped_column(String(300), default="")
    delivery: Mapped[Delivery] = relationship(back_populates="attempts_log")


class SandboxMessage(Base):
    """What the sandbox mailer/SMS adapter 'sent'. Nothing leaves the machine."""

    __tablename__ = "sandbox_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel: Mapped[str] = mapped_column(String(8))
    recipient_masked: Mapped[str] = mapped_column(String(120))
    subject: Mapped[str] = mapped_column(String(300), default="")
    body: Mapped[str] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
    provider_ref: Mapped[str] = mapped_column(String(80))


class Observation(Base):
    __tablename__ = "observations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    place_id: Mapped[str] = mapped_column(ForeignKey("places.id"))
    kind: Mapped[str] = mapped_column(String(24))
    text: Mapped[str] = mapped_column(String(300))
    photo_path: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="unverified")
    reporter_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    place: Mapped[Place] = relationship()
    __table_args__ = (CheckConstraint("status in ('unverified','reviewed','rejected')", name="ck_obs_status"),)

    # community observations are, by construction, never an official class
    source_class = SourceClass.COMMUNITY_OBSERVATION


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
    actor: Mapped[str] = mapped_column(String(120))
    action: Mapped[str] = mapped_column(String(60))
    target: Mapped[str] = mapped_column(String(160), default="")
    detail: Mapped[str] = mapped_column(String(400), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    prev_hash: Mapped[str] = mapped_column(String(64), default="")
    hash: Mapped[str] = mapped_column(String(64), default="")


class ApiKey(Base):
    __tablename__ = "api_keys"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120))
    prefix: Mapped[str] = mapped_column(String(12), unique=True)
    key_hash: Mapped[str] = mapped_column(String(64))
    scopes: Mapped[list[str]] = mapped_column(JSON, default=list)
    org_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class GuidanceItem(Base):
    """Reviewed precaution library entry. Unreviewed items are 'draft' and always displayed as such."""

    __tablename__ = "guidance_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hazard: Mapped[str] = mapped_column(String(16))
    sector: Mapped[str] = mapped_column(String(12), default="all")
    text: Mapped[str] = mapped_column(Text)
    citation: Mapped[str] = mapped_column(String(300), default="")
    citation_url: Mapped[str] = mapped_column(String(300), default="")
    reviewer: Mapped[str] = mapped_column(String(120), default="")
    reviewed_on: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(10), default="draft")  # draft | approved
    __table_args__ = (
        CheckConstraint("status in ('draft','approved')", name="ck_guidance_status"),
        CheckConstraint("status != 'approved' OR (reviewer != '' AND citation != '')", name="ck_approved_needs_review"),
    )


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160))
    number: Mapped[str] = mapped_column(String(40))
    scope: Mapped[str] = mapped_column(String(80), default="National")
    source_citation: Mapped[str] = mapped_column(String(300), default="")
    source_url: Mapped[str] = mapped_column(String(300), default="")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(10), default="draft")
    __table_args__ = (CheckConstraint("NOT verified OR source_citation != ''", name="ck_verified_needs_source"),)
