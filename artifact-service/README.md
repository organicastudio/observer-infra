# Observer Artifact Authority v0.1.0

Canonical artifact service implementing the Observer Master Artifact Graph authority boundary.

## Authority model

- PostgreSQL `ks.*` is canonical authority.
- FastAPI is the controlled mutation/read boundary.
- `artifact_revision` is an immutable attributable receipt chain.
- `artifact_event` is an immutable event stream.
- Neo4j and Qdrant are derived projections only.
- HUD / Medusa / Butterfly / Area Guide remain UI projections over the same `artifact_id`.

`VERIFIED != ACCEPTED` and `ACCEPTANCE_ELIGIBLE != ACCEPTED`.

## Local execution

```bash
cd artifact-service
docker compose -f docker-compose.dev.yml up --build
```

OpenAPI: `http://localhost:8000/docs`  
Health: `http://localhost:8000/health`

The PostgreSQL container executes:

1. `migrations/001_artifact_authority.sql`
2. `migrations/002_seed_canonical.sql`

on a new volume.

## API

Read:
- `GET /artifacts`
- `GET /artifacts/{artifact_id}`
- `GET /artifacts/{artifact_id}/relations`
- `GET /artifacts/{artifact_id}/references`
- `GET /artifacts/{artifact_id}/projections`
- `GET /artifacts/{artifact_id}/revisions`
- `GET /artifacts/{artifact_id}/events`
- `GET /graph?root=MEDUSA-001&depth=2`

Mutation:
- `POST /artifacts` (requires `X-Actor`)
- `POST /artifacts/{id}/relations` (requires `X-Actor`)
- `POST /artifacts/{id}/references` (requires `X-Actor`)
- `POST /artifacts/{id}/projections` (requires `X-Actor`)
- `PATCH /artifacts/{id}/lifecycle`
- `PATCH /artifacts/{id}/evidence`
- `PATCH /artifacts/{id}/acceptance`

Acceptance is an explicit endpoint. An artifact cannot be accepted unless its evidence state is `ACCEPTANCE_ELIGIBLE`.

## Example

```bash
curl -X POST http://localhost:8000/artifacts \
  -H 'Content-Type: application/json' \
  -H 'X-Actor: miguel' \
  -d '{
    "artifact_id":"OBS-EXAMPLE-001",
    "glyph":"⌬",
    "title":"Example artifact",
    "class":"SYSTEM",
    "provenance":"DRV",
    "artifact_date":"2026-12-06",
    "time_precision":"DATE_ONLY"
  }'
```

## Projection configuration

Neo4j is disabled unless all three are present:

```
OBS_NEO4J_URI
OBS_NEO4J_USER
OBS_NEO4J_PASSWORD
```

Qdrant is disabled unless `OBS_QDRANT_URL` is present.

Projection outages do not change PostgreSQL authority state.

## Tests

```bash
pip install -e '.[dev]'
pytest
```

## Current governance

`IMPLEMENTATION_IN_PROGRESS · LOCAL_VERIFICATION_PENDING · MIGRATION_NOT_RUN_ON_BOUND_NONPRODUCTION · NOT_ACCEPTED`

No deployment, DNS, production migration, Neo4j rebuild, Qdrant embedding write, publication or acceptance is authorized by this package.
