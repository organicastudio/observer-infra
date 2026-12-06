BEGIN;

CREATE SCHEMA IF NOT EXISTS ks;

CREATE TYPE ks.artifact_class AS ENUM (
  'SOURCE','DERIVED','DESIGN','PROTOTYPE','SYSTEM','RUNTIME','EVIDENCE','RELEASE','REGISTRY','GOVERNANCE'
);
CREATE TYPE ks.artifact_state AS ENUM (
  'PROPOSED','OPERATE','LOCK','CANONICALIZED','ARCHIVED','BLOCKED'
);
CREATE TYPE ks.evidence_state AS ENUM (
  'NOT_ESTABLISHED','OBSERVED','VERIFIED','ACCEPTANCE_ELIGIBLE'
);
CREATE TYPE ks.acceptance_state AS ENUM (
  'NOT_RECORDED','ACCEPTED','REJECTED'
);
CREATE TYPE ks.timestamp_precision AS ENUM (
  'EXACT','DATE_ONLY','INFERRED_ORDER'
);
CREATE TYPE ks.relation_type AS ENUM (
  'CREATED_FROM','DERIVED_FROM','EXTRACTED_FROM','REFERENCES',
  'VISUALIZES','PROJECTS','MAPS_TO','INSTANCES',
  'IMPLEMENTS','BINDS_TO','EXECUTES','DEPLOYS',
  'PRECEDES','SUPERSEDES','REVISES','EXTENDS',
  'SUPPORTS','VERIFIES','CONTRADICTS','QUALIFIES',
  'BLOCKS','AUTHORIZES','ACCEPTS','REJECTS','HOLDS',
  'PACKAGES','RELEASES','PUBLISHES','ROLLS_BACK_TO',
  'CONTAINS','CONTAINS_GEOGRAPHICALLY','GOVERNED_BY'
);
CREATE TYPE ks.event_type AS ENUM (
  'ARTIFACT_CREATED','ARTIFACT_UPDATED','RELATION_ADDED','REFERENCE_ADDED','PROJECTION_ADDED',
  'LIFECYCLE_CHANGED','EVIDENCE_OBSERVED','EVIDENCE_VERIFIED','ACCEPTANCE_ELIGIBLE_RECORDED',
  'ACCEPTANCE_RECORDED','ACCEPTANCE_REJECTED'
);

CREATE TABLE ks.artifact (
  artifact_id text PRIMARY KEY,
  glyph text NOT NULL,
  artifact_index text,
  title text NOT NULL,
  class ks.artifact_class NOT NULL,
  provenance text NOT NULL,
  lifecycle_state ks.artifact_state NOT NULL DEFAULT 'PROPOSED',
  evidence_state ks.evidence_state NOT NULL DEFAULT 'NOT_ESTABLISHED',
  acceptance_state ks.acceptance_state NOT NULL DEFAULT 'NOT_RECORDED',
  occurred_at timestamptz,
  artifact_date date,
  sequence_no integer,
  time_precision ks.timestamp_precision NOT NULL,
  source_wing jsonb NOT NULL DEFAULT '{}'::jsonb,
  synthesis_wing jsonb NOT NULL DEFAULT '{}'::jsonb,
  hud jsonb NOT NULL DEFAULT '{}'::jsonb,
  accent_hex varchar(7),
  semantic_token text,
  canonical boolean NOT NULL DEFAULT true,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT artifact_timestamp_precision_ck CHECK (
    (time_precision='EXACT' AND occurred_at IS NOT NULL)
    OR (time_precision='DATE_ONLY' AND artifact_date IS NOT NULL)
    OR (time_precision='INFERRED_ORDER' AND sequence_no IS NOT NULL)
  ),
  CONSTRAINT artifact_hex_ck CHECK (accent_hex IS NULL OR accent_hex ~ '^#[0-9A-Fa-f]{6}$'),
  CONSTRAINT artifact_acceptance_ck CHECK (
    acceptance_state <> 'ACCEPTED' OR evidence_state='ACCEPTANCE_ELIGIBLE'
  )
);

CREATE TABLE ks.artifact_reference (
  reference_id bigserial PRIMARY KEY,
  artifact_id text NOT NULL REFERENCES ks.artifact(artifact_id) ON DELETE CASCADE,
  reference_type text NOT NULL,
  reference_value text NOT NULL,
  immutable boolean NOT NULL DEFAULT false,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  UNIQUE (artifact_id, reference_type, reference_value)
);

CREATE TABLE ks.artifact_relation (
  relation_id bigserial PRIMARY KEY,
  source_artifact_id text NOT NULL REFERENCES ks.artifact(artifact_id) ON DELETE CASCADE,
  relation_type ks.relation_type NOT NULL,
  target_artifact_id text NOT NULL REFERENCES ks.artifact(artifact_id) ON DELETE CASCADE,
  provenance text NOT NULL,
  confidence numeric(4,3),
  evidence jsonb NOT NULL DEFAULT '{}'::jsonb,
  governance jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT artifact_relation_no_self_ck CHECK (source_artifact_id <> target_artifact_id),
  CONSTRAINT artifact_relation_confidence_ck CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
  UNIQUE (source_artifact_id, relation_type, target_artifact_id)
);

CREATE TABLE ks.artifact_projection (
  projection_id bigserial PRIMARY KEY,
  artifact_id text NOT NULL REFERENCES ks.artifact(artifact_id) ON DELETE CASCADE,
  projection_type text NOT NULL,
  reference_value text,
  state jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (artifact_id, projection_type, reference_value)
);

CREATE TABLE ks.artifact_revision (
  revision_id bigserial PRIMARY KEY,
  artifact_id text NOT NULL REFERENCES ks.artifact(artifact_id) ON DELETE CASCADE,
  revision_no integer NOT NULL,
  parent_revision_id bigint REFERENCES ks.artifact_revision(revision_id),
  actor text NOT NULL,
  digest char(64) NOT NULL UNIQUE,
  change_set jsonb NOT NULL,
  recorded_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (artifact_id, revision_no)
);

CREATE TABLE ks.artifact_event (
  event_seq bigserial PRIMARY KEY,
  event_id uuid NOT NULL UNIQUE,
  artifact_id text NOT NULL REFERENCES ks.artifact(artifact_id) ON DELETE CASCADE,
  event_type ks.event_type NOT NULL,
  actor text NOT NULL,
  payload jsonb NOT NULL,
  recorded_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX artifact_class_idx ON ks.artifact(class);
CREATE INDEX artifact_lifecycle_idx ON ks.artifact(lifecycle_state);
CREATE INDEX artifact_evidence_idx ON ks.artifact(evidence_state);
CREATE INDEX artifact_acceptance_idx ON ks.artifact(acceptance_state);
CREATE INDEX artifact_relation_source_idx ON ks.artifact_relation(source_artifact_id);
CREATE INDEX artifact_relation_target_idx ON ks.artifact_relation(target_artifact_id);
CREATE INDEX artifact_relation_type_idx ON ks.artifact_relation(relation_type);
CREATE INDEX artifact_event_artifact_seq_idx ON ks.artifact_event(artifact_id,event_seq);
CREATE INDEX artifact_metadata_gin_idx ON ks.artifact USING gin(metadata);
CREATE INDEX artifact_source_wing_gin_idx ON ks.artifact USING gin(source_wing);
CREATE INDEX artifact_synthesis_wing_gin_idx ON ks.artifact USING gin(synthesis_wing);

CREATE OR REPLACE FUNCTION ks.reject_immutable_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% is immutable: % is not permitted', TG_TABLE_NAME, TG_OP;
END;
$$;

CREATE TRIGGER artifact_revision_immutable
BEFORE UPDATE OR DELETE ON ks.artifact_revision
FOR EACH ROW EXECUTE FUNCTION ks.reject_immutable_mutation();

CREATE TRIGGER artifact_event_immutable
BEFORE UPDATE OR DELETE ON ks.artifact_event
FOR EACH ROW EXECUTE FUNCTION ks.reject_immutable_mutation();

COMMIT;
