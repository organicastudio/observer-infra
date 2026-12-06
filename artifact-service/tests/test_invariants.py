from datetime import date

import pytest
from pydantic import ValidationError

from app.enums import AcceptanceState, EvidenceState, EventType, TimestampPrecision
from app.events import event_for_evidence_state
from app.revisions import canonical_digest
from app.schemas import ArtifactCreate


def base_artifact(**overrides):
    data = {
        "artifact_id": "TEST-001",
        "glyph": "⌬",
        "title": "Test",
        "class": "SYSTEM",
        "provenance": "TEST",
        "artifact_date": date(2026, 12, 6),
        "time_precision": TimestampPrecision.DATE_ONLY,
    }
    data.update(overrides)
    return ArtifactCreate(**data)


def test_timestamp_precision_requires_matching_value():
    with pytest.raises(ValidationError):
        base_artifact(artifact_date=None, time_precision=TimestampPrecision.DATE_ONLY)


def test_acceptance_is_separate_from_evidence():
    artifact = base_artifact()
    assert artifact.evidence_state == EvidenceState.NOT_ESTABLISHED
    assert artifact.acceptance_state == AcceptanceState.NOT_RECORDED
    assert "ACCEPTED" not in {state.value for state in EvidenceState}


def test_verified_does_not_emit_acceptance():
    assert event_for_evidence_state("VERIFIED") == EventType.EVIDENCE_VERIFIED
    assert event_for_evidence_state("ACCEPTANCE_ELIGIBLE") == EventType.ACCEPTANCE_ELIGIBLE_RECORDED
    assert event_for_evidence_state("OBSERVED") == EventType.EVIDENCE_OBSERVED


def test_revision_digest_is_deterministic():
    a = canonical_digest({"b": 2, "a": 1})
    b = canonical_digest({"a": 1, "b": 2})
    assert a == b
    assert len(a) == 64


def test_hex_token_validation():
    base_artifact(accent_hex="#5AD7D0")
    with pytest.raises(ValidationError):
        base_artifact(accent_hex="5AD7D0")
