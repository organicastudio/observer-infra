from __future__ import annotations

from datetime import date, datetime
from uuid import UUID
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .enums import AcceptanceState, ArtifactClass, EvidenceState, EventType, LifecycleState, RelationType, TimestampPrecision

class Base(DeclarativeBase):
    pass

class Artifact(Base):
    __tablename__ = "artifact"
    __table_args__ = {"schema": "ks"}
    artifact_id: Mapped[str] = mapped_column(Text, primary_key=True)
    glyph: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_index: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    class_: Mapped[ArtifactClass] = mapped_column("class", Enum(ArtifactClass, name="artifact_class", schema="ks"), nullable=False)
    provenance: Mapped[str] = mapped_column(Text, nullable=False)
    lifecycle_state: Mapped[LifecycleState] = mapped_column(Enum(LifecycleState, name="artifact_state", schema="ks"), nullable=False)
    evidence_state: Mapped[EvidenceState] = mapped_column(Enum(EvidenceState, name="evidence_state", schema="ks"), nullable=False)\n    acceptance_state: Mapped[AcceptanceState] = mapped_column(Enum(AcceptanceState, name="acceptance_state", schema="ks"), nullable=False)
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    artifact_date: Mapped[date | None] = mapped_column(Date)
    sequence_no: Mapped[int | None] = mapped_column(Integer)
    time_precision: Mapped[TimestampPrecision] = mapped_column(Enum(TimestampPrecision, name="timestamp_precision", schema="ks"), nullable=False)
    source_wing: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    synthesis_wing: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    hud: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    accent_hex: Mapped[str | None] = mapped_column(String(7))
    semantic_token: Mapped[str | None] = mapped_column(Text)
    canonical: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

class ArtifactReference(Base):
    __tablename__ = "artifact_reference"
    __table_args__ = (UniqueConstraint("artifact_id","reference_type","reference_value"), {"schema":"ks"})
    reference_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    artifact_id: Mapped[str] = mapped_column(ForeignKey("ks.artifact.artifact_id", ondelete="CASCADE"), nullable=False)
    reference_type: Mapped[str] = mapped_column(Text, nullable=False)
    reference_value: Mapped[str] = mapped_column(Text, nullable=False)
    immutable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    metadata_: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, nullable=False, default=dict)

class ArtifactRelation(Base):
    __tablename__ = "artifact_relation"
    __table_args__ = (UniqueConstraint("source_artifact_id","relation_type","target_artifact_id"), {"schema":"ks"})
    relation_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_artifact_id: Mapped[str] = mapped_column(ForeignKey("ks.artifact.artifact_id", ondelete="CASCADE"), nullable=False)
    relation_type: Mapped[RelationType] = mapped_column(Enum(RelationType, name="relation_type", schema="ks"), nullable=False)
    target_artifact_id: Mapped[str] = mapped_column(ForeignKey("ks.artifact.artifact_id", ondelete="CASCADE"), nullable=False)
    provenance: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4,3))
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    governance: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class ArtifactProjection(Base):
    __tablename__ = "artifact_projection"
    __table_args__ = (UniqueConstraint("artifact_id","projection_type","reference_value"), {"schema":"ks"})
    projection_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    artifact_id: Mapped[str] = mapped_column(ForeignKey("ks.artifact.artifact_id", ondelete="CASCADE"), nullable=False)
    projection_type: Mapped[str] = mapped_column(Text, nullable=False)
    reference_value: Mapped[str | None] = mapped_column(Text)
    state: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class ArtifactRevision(Base):
    __tablename__ = "artifact_revision"
    __table_args__ = (UniqueConstraint("artifact_id","revision_no"), UniqueConstraint("digest"), {"schema":"ks"})
    revision_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    artifact_id: Mapped[str] = mapped_column(ForeignKey("ks.artifact.artifact_id", ondelete="CASCADE"), nullable=False)
    revision_no: Mapped[int] = mapped_column(Integer, nullable=False)
    parent_revision_id: Mapped[int | None] = mapped_column(ForeignKey("ks.artifact_revision.revision_id"))
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    change_set: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class ArtifactEvent(Base):
    __tablename__ = "artifact_event"
    __table_args__ = (UniqueConstraint("event_id"), {"schema":"ks"})
    event_seq: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    artifact_id: Mapped[str] = mapped_column(ForeignKey("ks.artifact.artifact_id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[EventType] = mapped_column(Enum(EventType, name="event_type", schema="ks"), nullable=False)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
