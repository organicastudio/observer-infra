from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .db import get_session
from .enums import AcceptanceState, EvidenceState, LifecycleState
from .models import Artifact, ArtifactEvent, ArtifactProjection, ArtifactReference, ArtifactRelation, ArtifactRevision
from .repository import add_projection, add_reference, add_relation, change_evidence, change_lifecycle, create_artifact, graph, record_acceptance\nfrom .projection_schemas import SemanticVectorWrite\nfrom .projection_service import rebuild_neo4j, write_qdrant_vector
from .schemas import ArtifactCreate, ArtifactRead, GraphEdge, GraphNode, GraphResponse, ProjectionCreate, ReferenceCreate, RelationCreate, StateChange

settings=get_settings()
app=FastAPI(title=settings.api_title,version=settings.api_version)

def actor_header(x_actor:str|None=Header(default=None)) -> str:
    if not x_actor:
        raise HTTPException(status_code=400,detail="X-Actor header is required for attributable mutations")
    return x_actor

async def require_artifact(session:AsyncSession,artifact_id:str)->Artifact:
    artifact=await session.get(Artifact,artifact_id)
    if not artifact:
        raise HTTPException(status_code=404,detail="artifact not found")
    return artifact

@app.get("/health")
async def health():
    return {"status":"ok","authority":"postgresql","version":settings.api_version}

@app.post("/artifacts",response_model=ArtifactRead,status_code=status.HTTP_201_CREATED)
async def post_artifact(body:ArtifactCreate,session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    if await session.get(Artifact,body.artifact_id):
        raise HTTPException(status_code=409,detail="artifact_id already exists")
    return await create_artifact(session,body,actor)

@app.get("/artifacts",response_model=list[ArtifactRead])
async def list_artifacts(session:AsyncSession=Depends(get_session),limit:int=Query(default=100,ge=1,le=500)):
    return list((await session.scalars(select(Artifact).limit(limit))).all())

@app.get("/artifacts/{artifact_id}",response_model=ArtifactRead)
async def get_artifact(artifact_id:str,session:AsyncSession=Depends(get_session)):
    return await require_artifact(session,artifact_id)

@app.post("/artifacts/{artifact_id}/relations",status_code=201)
async def post_relation(artifact_id:str,body:RelationCreate,session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    await require_artifact(session,artifact_id)
    await require_artifact(session,body.target_artifact_id)
    try:
        relation=await add_relation(session,artifact_id,body,actor)
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc
    return {"relation_id":relation.relation_id}

@app.get("/artifacts/{artifact_id}/relations")
async def get_relations(artifact_id:str,session:AsyncSession=Depends(get_session)):
    await require_artifact(session,artifact_id)
    rows=(await session.scalars(select(ArtifactRelation).where(ArtifactRelation.source_artifact_id==artifact_id))).all()
    return [{"relation_id":r.relation_id,"source":r.source_artifact_id,"relation_type":r.relation_type,"target":r.target_artifact_id,"provenance":r.provenance,"confidence":r.confidence,"evidence":r.evidence,"governance":r.governance} for r in rows]

@app.post("/artifacts/{artifact_id}/references",status_code=201)
async def post_reference(artifact_id:str,body:ReferenceCreate,session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    await require_artifact(session,artifact_id)
    ref=await add_reference(session,artifact_id,body,actor)
    return {"reference_id":ref.reference_id}

@app.get("/artifacts/{artifact_id}/references")
async def get_references(artifact_id:str,session:AsyncSession=Depends(get_session)):
    await require_artifact(session,artifact_id)
    rows=(await session.scalars(select(ArtifactReference).where(ArtifactReference.artifact_id==artifact_id))).all()
    return [{"reference_id":r.reference_id,"reference_type":r.reference_type,"reference_value":r.reference_value,"immutable":r.immutable,"metadata":r.metadata_} for r in rows]

@app.post("/artifacts/{artifact_id}/projections",status_code=201)
async def post_projection(artifact_id:str,body:ProjectionCreate,session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    await require_artifact(session,artifact_id)
    projection=await add_projection(session,artifact_id,body,actor)
    return {"projection_id":projection.projection_id}

@app.get("/artifacts/{artifact_id}/projections")
async def get_projections(artifact_id:str,session:AsyncSession=Depends(get_session)):
    await require_artifact(session,artifact_id)
    rows=(await session.scalars(select(ArtifactProjection).where(ArtifactProjection.artifact_id==artifact_id))).all()
    return [{"projection_id":p.projection_id,"projection_type":p.projection_type,"reference_value":p.reference_value,"state":p.state} for p in rows]

@app.patch("/artifacts/{artifact_id}/lifecycle",response_model=ArtifactRead)
async def patch_lifecycle(artifact_id:str,body:StateChange,session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    artifact=await require_artifact(session,artifact_id)
    try:
        state=LifecycleState(body.state)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail="invalid lifecycle state") from exc
    return await change_lifecycle(session,artifact,state,actor)

@app.patch("/artifacts/{artifact_id}/evidence",response_model=ArtifactRead)
async def patch_evidence(artifact_id:str,body:StateChange,session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    artifact=await require_artifact(session,artifact_id)
    try:
        state=EvidenceState(body.state)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail="invalid evidence state") from exc
    return await change_evidence(session,artifact,state,actor,body.evidence)

@app.patch("/artifacts/{artifact_id}/acceptance",response_model=ArtifactRead)
async def patch_acceptance(artifact_id:str,body:StateChange,session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    artifact=await require_artifact(session,artifact_id)
    try:
        state=AcceptanceState(body.state)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail="invalid acceptance state") from exc
    if state==AcceptanceState.NOT_RECORDED:
        raise HTTPException(status_code=422,detail="acceptance mutation must be ACCEPTED or REJECTED")
    try:
        return await record_acceptance(session,artifact,state,actor,body.evidence)
    except ValueError as exc:
        raise HTTPException(status_code=409,detail=str(exc)) from exc

@app.get("/artifacts/{artifact_id}/revisions")
async def get_revisions(artifact_id:str,session:AsyncSession=Depends(get_session)):
    await require_artifact(session,artifact_id)
    rows=(await session.scalars(select(ArtifactRevision).where(ArtifactRevision.artifact_id==artifact_id).order_by(ArtifactRevision.revision_no))).all()
    return [{"revision_id":r.revision_id,"revision_no":r.revision_no,"parent_revision_id":r.parent_revision_id,"actor":r.actor,"digest":r.digest,"change_set":r.change_set,"recorded_at":r.recorded_at} for r in rows]

@app.get("/artifacts/{artifact_id}/events")
async def get_events(artifact_id:str,session:AsyncSession=Depends(get_session)):
    await require_artifact(session,artifact_id)
    rows=(await session.scalars(select(ArtifactEvent).where(ArtifactEvent.artifact_id==artifact_id).order_by(ArtifactEvent.event_seq))).all()
    return [{"event_seq":e.event_seq,"event_id":e.event_id,"event_type":e.event_type,"actor":e.actor,"payload":e.payload,"recorded_at":e.recorded_at} for e in rows]

@app.post("/projections/neo4j/rebuild")
async def post_neo4j_rebuild(session:AsyncSession=Depends(get_session),actor:str=Depends(actor_header)):
    result=await rebuild_neo4j(session)
    return {"actor":actor,"canonical_state_changed":False,**result}

@app.post("/artifacts/{artifact_id}/semantic-vector")
async def post_semantic_vector(
    artifact_id:str,
    body:SemanticVectorWrite,
    session:AsyncSession=Depends(get_session),
    actor:str=Depends(actor_header),
):
    artifact=await require_artifact(session,artifact_id)
    result=await write_qdrant_vector(artifact,body.point_id,body.vector)
    return {"actor":actor,"canonical_state_changed":False,**result}

@app.get("/graph",response_model=GraphResponse)
async def get_graph(root:str,depth:int=Query(default=2,ge=0,le=8),session:AsyncSession=Depends(get_session)):
    nodes,edges=await graph(session,root,depth)
    if not nodes:
        raise HTTPException(status_code=404,detail="root artifact not found")
    return GraphResponse(
        nodes=[GraphNode(artifact_id=n.artifact_id,title=n.title,**{"class":n.class_}) for n in nodes],
        edges=[GraphEdge(source=e.source_artifact_id,relation_type=e.relation_type,target=e.target_artifact_id) for e in edges],
    )
