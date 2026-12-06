from typing import Any
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from .enums import EventType
from .models import ArtifactEvent

async def emit_event(session: AsyncSession, *, artifact_id: str, event_type: EventType, actor: str, payload: dict[str, Any]) -> ArtifactEvent:
    event = ArtifactEvent(event_id=str(uuid4()), artifact_id=artifact_id, event_type=event_type, actor=actor, payload=payload)
    session.add(event)
    await session.flush()
    return event

def event_for_evidence_state(state: str) -> EventType:
    if state == "VERIFIED":
        return EventType.EVIDENCE_VERIFIED
    if state == "ACCEPTANCE_ELIGIBLE":
        return EventType.ACCEPTANCE_ELIGIBLE_RECORDED
    if state == "ACCEPTED":
        return EventType.ACCEPTANCE_RECORDED
    return EventType.EVIDENCE_OBSERVED
