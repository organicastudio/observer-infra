from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.db import get_session
from app.main import app
from app.models import Artifact


@pytest.mark.parametrize("path", ["/artifacts", "/artifacts/TEST-001"])
def test_artifact_response_uses_orm_metadata_field(path):
    artifact = Artifact(
        artifact_id="TEST-001",
        glyph="T",
        title="Test",
        class_="SYSTEM",
        provenance="TEST",
        lifecycle_state="PROPOSED",
        evidence_state="NOT_ESTABLISHED",
        acceptance_state="NOT_RECORDED",
        artifact_date=date(2026, 12, 6),
        time_precision="DATE_ONLY",
        source_wing={},
        synthesis_wing={},
        hud={},
        canonical=True,
        metadata_={"source": "test"},
    )
    session = AsyncMock()
    session.scalars.return_value = MagicMock()
    session.scalars.return_value.all.return_value = [artifact]
    session.get.return_value = artifact
    app.dependency_overrides[get_session] = lambda: session
    try:
        with TestClient(app) as client:
            response = client.get(path)
    finally:
        del app.dependency_overrides[get_session]

    assert response.status_code == 200
    body = response.json()
    if isinstance(body, list):
        assert len(body) == 1
        body = body[0]
    assert body["metadata"] == {"source": "test"}
    assert "metadata_" not in body
