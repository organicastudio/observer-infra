from typing import Any
from neo4j import AsyncGraphDatabase
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from .config import get_settings

settings=get_settings()

class Neo4jProjector:
    def __init__(self) -> None:
        self.enabled=bool(settings.neo4j_uri and settings.neo4j_user and settings.neo4j_password)
        self.driver=AsyncGraphDatabase.driver(settings.neo4j_uri,auth=(settings.neo4j_user,settings.neo4j_password)) if self.enabled else None

    async def upsert_artifact(self, artifact: dict[str,Any]) -> None:
        if not self.driver:
            return
        async with self.driver.session() as session:
            await session.run(
                """
                MERGE (a:Artifact {artifact_id:$artifact_id})
                SET a.title=$title,
                    a.class=$class,
                    a.provenance=$provenance,
                    a.lifecycle_state=$lifecycle_state,
                    a.evidence_state=$evidence_state,\n                    a.acceptance_state=$acceptance_state
                """,
                **artifact,
            )

    async def upsert_relation(self, source:str, relation_type:str, target:str) -> None:
        if not self.driver:
            return
        async with self.driver.session() as session:
            await session.run(
                """
                MATCH (s:Artifact {artifact_id:$source})
                MATCH (t:Artifact {artifact_id:$target})
                MERGE (s)-[r:RELATES_TO {relation_type:$relation_type}]->(t)
                """,
                source=source,target=target,relation_type=relation_type,
            )

class QdrantProjector:
    def __init__(self) -> None:
        self.enabled=bool(settings.qdrant_url)
        self.client=AsyncQdrantClient(url=settings.qdrant_url,api_key=settings.qdrant_api_key) if self.enabled else None

    async def upsert_embedding(self, *, point_id:int, vector:list[float], artifact:dict[str,Any]) -> None:
        if not self.client:
            return
        if not await self.client.collection_exists(settings.qdrant_collection):
            await self.client.create_collection(
                collection_name=settings.qdrant_collection,
                vectors_config=VectorParams(size=len(vector), distance=Distance.COSINE),
            )
        await self.client.upsert(
            collection_name=settings.qdrant_collection,
            points=[PointStruct(
                id=point_id,
                vector=vector,
                payload={
                    "artifact_id":artifact["artifact_id"],
                    "title":artifact["title"],
                    "class":artifact["class"],
                    "provenance":artifact["provenance"],
                    "source_wing":artifact.get("source_wing",{}),
                    "synthesis_wing":artifact.get("synthesis_wing",{}),
                },
            )],
        )
