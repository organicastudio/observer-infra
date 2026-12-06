from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Artifact, ArtifactRelation
from .projections import Neo4jProjector, QdrantProjector


def artifact_projection_payload(a: Artifact) -> dict:
    return {
        "artifact_id": a.artifact_id,
        "title": a.title,
        "class": a.class_.value,
        "provenance": a.provenance,
        "lifecycle_state": a.lifecycle_state.value,
        "evidence_state": a.evidence_state.value,
        "acceptance_state": a.acceptance_state.value,
        "source_wing": a.source_wing,
        "synthesis_wing": a.synthesis_wing,
    }


async def rebuild_neo4j(session: AsyncSession) -> dict:
    projector=Neo4jProjector()
    if not projector.enabled:
        return {"enabled":False,"artifacts":0,"relations":0}

    artifacts=list((await session.scalars(select(Artifact))).all())
    relations=list((await session.scalars(select(ArtifactRelation))).all())

    for artifact in artifacts:
        await projector.upsert_artifact(artifact_projection_payload(artifact))
    for relation in relations:
        await projector.upsert_relation(
            relation.source_artifact_id,
            relation.relation_type.value,
            relation.target_artifact_id,
        )

    return {"enabled":True,"artifacts":len(artifacts),"relations":len(relations)}


async def write_qdrant_vector(artifact: Artifact, point_id: int, vector: list[float]) -> dict:
    projector=QdrantProjector()
    if not projector.enabled:
        return {"enabled":False,"written":False}
    await projector.upsert_embedding(
        point_id=point_id,
        vector=vector,
        artifact=artifact_projection_payload(artifact),
    )
    return {"enabled":True,"written":True,"dimensions":len(vector)}
