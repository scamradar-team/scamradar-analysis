from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.cases.snapshot import build_snapshot


@pytest.mark.parametrize("offer,score,band", [
    ("Descripción de una oferta.", 0, "LOW"),
    ("Actúa ahora.", 20, "LOW"),
    ("Paga un anticipo.", 40, "MEDIUM"),
    ("Envíame tu contraseña.", 50, "MEDIUM"),
    ("Envíame tu contraseña. Paga un anticipo.", 90, "HIGH"),
    ("Envíame tu contraseña. Paga un anticipo. Actúa ahora.", 100, "HIGH"),
])
def test_snapshot_retains_existing_engine_weights_and_declares_thresholds(offer, score, band):
    case_id = str(uuid4())
    now = datetime.now(timezone.utc)
    result = build_snapshot(case_id, offer, now)
    assert result["case_id"] == case_id
    assert result["score"] == score
    assert result["band"] == band
    assert result["thresholds"] == {"medium_from": 40, "high_from": 70}
    assert result["completed_at"].endswith("Z")
    assert result["rules_version"] == "v1.0"
    ids = {item["id"] for item in result["evidence"]}
    assert len(ids) == len(result["evidence"])
    assert all(set(rule["evidence_ids"]) <= ids for rule in result["activated_rules"])
