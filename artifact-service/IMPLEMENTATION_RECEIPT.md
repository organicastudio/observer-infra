# OBS-ART-IMPL-001 — Implementation Receipt

Date: 2026-12-06
Repository: organicastudio/observer-infra
Branch: chore/portfolio-web-rollout-2026-12-06
Base commit: 9b092d35d2d0c573c958dccc7c026ed98210a664
Candidate parent head reviewed: 4ee6392de9b60060971967ceee16767fee19e2a1

## Scope materialized

1. PostgreSQL canonical authority
   - ks.artifact
   - ks.artifact_reference
   - ks.artifact_relation
   - ks.artifact_projection
2. FastAPI read/write boundary
3. Immutable artifact_revision receipts
4. Immutable artifact_event stream
5. Neo4j derived graph projector
6. Qdrant derived semantic-vector projector
7. Existing HUD / Medusa / Butterfly / Area Guide identities remain projections over artifact_id

## Authority invariants

- PostgreSQL is canonical authority.
- Neo4j is a derived relationship projection.
- Qdrant is a derived semantic projection.
- UI state is not canonical state.
- lifecycle_state, evidence_state and acceptance_state are separate.
- VERIFIED != ACCEPTED.
- ACCEPTANCE_ELIGIBLE != ACCEPTED.
- ACCEPTED requires an explicit acceptance mutation.
- revision and event records reject UPDATE and DELETE at database level.

## Verification performed in this record

- GitHub repository binding: VERIFIED.
- Branch write materialization: VERIFIED.
- Diff scope against main: VERIFIED.
- Static source review: PERFORMED.
- Serialized-newline defects discovered and repaired.
- ORM UUID/PostgreSQL UUID mismatch discovered and repaired.
- Pydantic ORM alias mismatch discovered and repaired.
- Evidence/acceptance state collapse discovered and repaired.

## Verification not performed

- Python compile execution: NOT_RUN.
- pytest execution: NOT_RUN.
- PostgreSQL migration execution: NOT_RUN.
- Docker build: NOT_RUN.
- FastAPI HTTP execution: NOT_RUN.
- Neo4j write/readback: NOT_RUN.
- Qdrant write/readback: NOT_RUN.
- rollback/reapply migration test: NOT_RUN.
- independent verification: NOT_ESTABLISHED.

The local container available to this session could not resolve github.com, so a repository clone could not be used for execution verification. No PASS is inferred from static review.

## Governance disposition

IMPLEMENTATION_IN_PROGRESS
CODE_MATERIALIZED
ATTRIBUTABLE_RECEIPT_RECORDED
EXECUTION_NOT_RUN
MIGRATION_NOT_RUN
INDEPENDENT_VERIFICATION_NOT_ESTABLISHED
NOT_DEPLOYED
NOT_ACCEPTED

This receipt does not authorize merge, deployment, production migration, publication, Neo4j/Qdrant activation, or formal acceptance.
