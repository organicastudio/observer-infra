from datetime import date, datetime
from decimal import Decimal
from typing import Any
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator
from .enums import AcceptanceState, ArtifactClass, EvidenceState, LifecycleState, RelationType, TimestampPrecision

class ArtifactCreate(BaseModel):
    artifact_id: str
    glyph: str
    artifact_index: str | None = None
    title: str
    class_: ArtifactClass = Field(validation_alias=AliasChoices("class","class_"), serialization_alias="class")
    provenance: str
    lifecycle_state: LifecycleState = LifecycleState.PROPOSED
    evidence_state: EvidenceState = EvidenceState.NOT_ESTABLISHED
    acceptance_state: AcceptanceState = AcceptanceState.NOT_RECORDED
    occurred_at: datetime | None = None
    artifact_date: date | None = None
    sequence_no: int | None = None
    time_precision: TimestampPrecision
    source_wing: dict[str, Any] = Field(default_factory=dict)
    synthesis_wing: dict[str, Any] = Field(default_factory=dict)
    hud: dict[str, Any] = Field(default_factory=dict)
    accent_hex: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    semantic_token: str | None = None
    canonical: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias=AliasChoices("metadata","metadata_"), serialization_alias="metadata")
    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="after")
    def validate_timestamp(self):
        if self.time_precision == TimestampPrecision.EXACT and not self.occurred_at:
            raise ValueError("EXACT requires occurred_at")
        if self.time_precision == TimestampPrecision.DATE_ONLY and not self.artifact_date:
            raise ValueError("DATE_ONLY requires artifact_date")
        if self.time_precision == TimestampPrecision.INFERRED_ORDER and self.sequence_no is None:
            raise ValueError("INFERRED_ORDER requires sequence_no")
        return self

class ArtifactRead(ArtifactCreate):
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias="metadata_",
        serialization_alias="metadata",
    )
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class RelationCreate(BaseModel):
    relation_type: RelationType
    target_artifact_id: str
    provenance: str
    confidence: Decimal | None = Field(default=None, ge=0, le=1)
    evidence: dict[str, Any] = Field(default_factory=dict)
    governance: dict[str, Any] = Field(default_factory=dict)

class ReferenceCreate(BaseModel):
    reference_type: str
    reference_value: str
    immutable: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

class ProjectionCreate(BaseModel):
    projection_type: str
    reference_value: str | None = None
    state: dict[str, Any] = Field(default_factory=dict)

class StateChange(BaseModel):
    state: str
    evidence: dict[str, Any] = Field(default_factory=dict)

class GraphNode(BaseModel):
    artifact_id: str
    title: str
    class_: ArtifactClass = Field(alias="class")
    model_config = ConfigDict(populate_by_name=True)

class GraphEdge(BaseModel):
    source: str
    relation_type: RelationType
    target: str

class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
