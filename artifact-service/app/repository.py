from collections import deque

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .enums import AcceptanceState, EvidenceState, EventType, LifecycleState
from .events import emit_event, event_for_evidence_state
from .models import Artifact, ArtifactProjection, ArtifactReference, ArtifactRelation
from .revisions import append_revision
from .schemas import ArtifactCreate, ProjectionCreate, ReferenceCreate, RelationCreate
from .transaction import attributable_mutation


async def create_artifact(session: AsyncSession, data: ArtifactCreate, actor: str) -> Artifact:
    payload = data.model_dump(by_alias=True, mode="json")
    artifact = Artifact(
        artifact_id=data.artifact_id,
        glyph=data.glyph,
        artifact_index=data.artifact_index,
        title=data.title,
        class_=data.class_,
        provenance=data.provenance,
        lifecycle_state=data.lifecycle_state,
        evidence_state=data.evidence_state,
        acceptance_state=data.acceptance_state,
        occurred_at=data.occurred_at,
        artifact_date=data.artifact_date,
        sequence_no=data.sequence_no,
        time_precision=data.time_precision,
        source_wing=data.source_wing,
        synthesis_wing=data.synthesis_wing,
        hud=data.hud,
        accent_hex=data.accent_hex,
        semantic_token=data.semantic_token,
        canonical=data.canonical,
        metadata_=data.metadata,
    )

    async with attributable_mutation(session):
        session.add(artifact)
        await session.flush()
        await append_revision(
            session,
            artifact.artifact_id,
            actor,
            {"op": "create", "artifact": payload},
        )
        await emit_event(
            session,
            artifact_id=artifact.artifact_id,
            event_type=EventType.ARTIFACT_CREATED,
            actor=actor,
            payload=payload,
        )

    await session.refresh(artifact)
    return artifact


async def add_relation(
    session: AsyncSession,
    source_id: str,
    data: RelationCreate,
    actor: str,
) -> ArtifactRelation:
    if source_id == data.target_artifact_id:
        raise ValueError("self-relations are not allowed")

    relation = ArtifactRelation(
        source_artifact_id=source_id,
        relation_type=data.relation_type,
        target_artifact_id=data.target_artifact_id,
        provenance=data.provenance,
        confidence=data.confidence,
        evidence=data.evidence,
        governance=data.governance,
    )
    change = {"op": "relation_add", **data.model_dump(mode="json")}

    async with attributable_mutation(session):
        session.add(relation)
        await session.flush()
        await append_revision(session, source_id, actor, change)
        await emit_event(
            session,
            artifact_id=source_id,
            event_type=EventType.RELATION_ADDED,
            actor=actor,
            payload=change,
        )

    await session.refresh(relation)
    return relation


async def add_reference(
    session: AsyncSession,
    artifact_id: str,
    data: ReferenceCreate,
    actor: str,
) -> ArtifactReference:
    reference = ArtifactReference(
        artifact_id=artifact_id,
        reference_type=data.reference_type,
        reference_value=data.reference_value,
        immutable=data.immutable,
        metadata_=data.metadata,
    )
    change = {"op": "reference_add", **data.model_dump(mode="json")}

    async with attributable_mutation(session):
        session.add(reference)
        await session.flush()
        await append_revision(session, artifact_id, actor, change)
        await emit_event(
            session,
            artifact_id=artifact_id,
            event_type=EventType.REFERENCE_ADDED,
            actor=actor,
            payload=change,
        )

    await session.refresh(reference)
    return reference


async def add_projection(
    session: AsyncSession,
    artifact_id: str,
    data: ProjectionCreate,
    actor: str,
) -> ArtifactProjection:
    projection = ArtifactProjection(
        artifact_id=artifact_id,
        projection_type=data.projection_type,
        reference_value=data.reference_value,
        state=data.state,
    )
    change = {"op": "projection_add", **data.model_dump(mode="json")}

    async with attributable_mutation(session):
        session.add(projection)
        await session.flush()
        await append_revision(session, artifact_id, actor, change)
        await emit_event(
            session,
            artifact_id=artifact_id,
            event_type=EventType.PROJECTION_ADDED,
            actor=actor,
            payload=change,
        )

    await session.refresh(projection)
    return projection


async def change_lifecycle(
    session: AsyncSession,
    artifact: Artifact,
    state: LifecycleState,
    actor: str,
) -> Artifact:
    previous = artifact.lifecycle_state
    change = {"op": "lifecycle_change", "from": previous.value, "to": state.value}

    async with attributable_mutation(session):
        artifact.lifecycle_state = state
        await append_revision(session, artifact.artifact_id, actor, change)
        await emit_event(
            session,
            artifact_id=artifact.artifact_id,
            event_type=EventType.LIFECYCLE_CHANGED,
            actor=actor,
            payload=change,
        )

    await session.refresh(artifact)
    return artifact


async def change_evidence(
    session: AsyncSession,
    artifact: Artifact,
    state: EvidenceState,
    actor: str,
    evidence: dict,
) -> Artifact:
    if artifact.acceptance_state == AcceptanceState.ACCEPTED and state != artifact.evidence_state:
        raise ValueError(
            "accepted artifacts require an explicit acceptance disposition before evidence can change"
        )

    previous = artifact.evidence_state
    change = {
        "op": "evidence_change",
        "from": previous.value,
        "to": state.value,
        "evidence": evidence,
    }

    async with attributable_mutation(session):
        artifact.evidence_state = state
        await append_revision(session, artifact.artifact_id, actor, change)
        await emit_event(
            session,
            artifact_id=artifact.artifact_id,
            event_type=event_for_evidence_state(state.value),
            actor=actor,
            payload=change,
        )

    await session.refresh(artifact)
    return artifact


async def record_acceptance(
    session: AsyncSession,
    artifact: Artifact,
    state: AcceptanceState,
    actor: str,
    evidence: dict,
) -> Artifact:
    if state == AcceptanceState.ACCEPTED and artifact.evidence_state != EvidenceState.ACCEPTANCE_ELIGIBLE:
        raise ValueError("ACCEPTED requires evidence_state=ACCEPTANCE_ELIGIBLE")

    previous = artifact.acceptance_state
    change = {
        "op": "acceptance_change",
        "from": previous.value,
        "to": state.value,
        "evidence": evidence,
    }
    event_type = (
        EventType.ACCEPTANCE_RECORDED
        if state == AcceptanceState.ACCEPTED
        else EventType.ACCEPTANCE_REJECTED
    )

    async with attributable_mutation(session):
        artifact.acceptance_state = state
        await append_revision(session, artifact.artifact_id, actor, change)
        await emit_event(
            session,
            artifact_id=artifact.artifact_id,
            event_type=event_type,
            actor=actor,
            payload=change,
        )

    await session.refresh(artifact)
    return artifact


async def graph(
    session: AsyncSession,
    root: str,
    depth: int,
) -> tuple[list[Artifact], list[ArtifactRelation]]:
    depth = max(0, min(depth, 8))
    nodes: dict[str, Artifact] = {}
    edges: list[ArtifactRelation] = []
    queue = deque([(root, 0)])
    seen = {root}

    while queue:
        node_id, level = queue.popleft()
        artifact = await session.get(Artifact, node_id)
        if artifact:
            nodes[node_id] = artifact
        if level >= depth:
            continue

        result = await session.scalars(
            select(ArtifactRelation).where(
                ArtifactRelation.source_artifact_id == node_id
            )
        )
        for edge in result:
            edges.append(edge)
            if edge.target_artifact_id not in seen:
                seen.add(edge.target_artifact_id)
                queue.append((edge.target_artifact_id, level + 1))

    return list(nodes.values()), edges
