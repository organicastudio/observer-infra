import hashlib
import json
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import ArtifactRevision

def canonical_digest(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()

async def append_revision(session: AsyncSession, artifact_id: str, actor: str, change_set: dict[str, Any]) -> ArtifactRevision:
    latest = await session.scalar(
        select(ArtifactRevision).where(ArtifactRevision.artifact_id == artifact_id).order_by(ArtifactRevision.revision_no.desc()).limit(1)
    )
    revision_no = 1 if latest is None else latest.revision_no + 1
    receipt_payload = {
        "artifact_id": artifact_id,
        "revision_no": revision_no,
        "parent_digest": latest.digest if latest else None,
        "actor": actor,
        "change_set": change_set,
    }
    revision = ArtifactRevision(
        artifact_id=artifact_id,
        revision_no=revision_no,
        parent_revision_id=latest.revision_id if latest else None,
        actor=actor,
        digest=canonical_digest(receipt_payload),
        change_set=change_set,
    )
    session.add(revision)
    await session.flush()
    return revision
