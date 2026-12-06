BEGIN;

INSERT INTO ks.artifact (
  artifact_id,glyph,artifact_index,title,class,provenance,lifecycle_state,evidence_state,acceptance_state,
  artifact_date,time_precision,source_wing,synthesis_wing,accent_hex,semantic_token
) VALUES
('SRC-DVIS-001','◉','SRC-001','Data Visualization in Society','SOURCE','SRC','LOCK','OBSERVED','NOT_RECORDED',
 DATE '2026-12-06','DATE_ONLY','{"status":"EXPLICIT","role":"source reference"}','{}','#5AD7D0','graph.class.source'),
('MEDUSA-001','⌬','SYS-001','Medusa Primitive Intelligence System','SYSTEM','DRV','OPERATE','NOT_ESTABLISHED','NOT_RECORDED',
 DATE '2026-12-06','DATE_ONLY','{"basis":["SRC-DVIS-001"]}','{"status":"DERIVED","role":"primitive intelligence system"}','#F4B86A','medusa.provenance.synthesis'),
('AG-001','⌬','SYS-002','Area Guide — Continuous Geographic Object','SYSTEM','DRV','OPERATE','NOT_ESTABLISHED','NOT_RECORDED',
 DATE '2026-12-06','DATE_ONLY','{}','{"role":"continuous geographic object","selected_identity_persists":true}','#6EA7B7','ag.domain.coast'),
('AG-RUN-001','⧯','RUN-001','Area Guide Runtime Payload Acceptance','RUNTIME','EVR','LOCK','ACCEPTANCE_ELIGIBLE','NOT_RECORDED',
 DATE '2026-12-06','DATE_ONLY','{"runtime_interactivity":"NOT_ESTABLISHED"}','{"payload":"ACCEPTED","runtime":"NOT_ACCEPTED"}','#B6A2D8','ag.runtime.payload')
ON CONFLICT (artifact_id) DO NOTHING;

INSERT INTO ks.artifact_relation(source_artifact_id,relation_type,target_artifact_id,provenance)
VALUES
('MEDUSA-001','DERIVED_FROM','SRC-DVIS-001','conversation synthesis'),
('AG-RUN-001','IMPLEMENTS','AG-001','runtime payload contract')
ON CONFLICT DO NOTHING;

INSERT INTO ks.artifact_reference(artifact_id,reference_type,reference_value,immutable)
VALUES
('AG-001','FIGMA_FILE','xJRIul87EiEp45taV3yLzy',true),
('AG-RUN-001','FIGMA_NODE','15:463',true),
('MEDUSA-001','FIGMA_NODE','16:507',true)
ON CONFLICT DO NOTHING;

INSERT INTO ks.artifact_projection(artifact_id,projection_type,reference_value,state)
VALUES
('AG-001','FIGMA_FRAME','11:291','{"name":"Operational Master v2"}'),
('AG-001','HUD_CARD',NULL,'{"mode":"summary"}'),
('MEDUSA-001','FIGMA_DASHBOARD','16:507','{"name":"Dashboard Master"}'),
('MEDUSA-001','BUTTERFLY',NULL,'{"source_wing":true,"synthesis_wing":true}')
ON CONFLICT DO NOTHING;

COMMIT;
