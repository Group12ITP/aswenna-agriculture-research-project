import json
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent import doa_reference
from agent.sinhala_responses import bilingual_result
from profit_engine import doa_api


def test_public_varieties_paginate_filter_and_reuse_snapshot(monkeypatch, tmp_path):
    calls = []
    real_client = httpx.Client

    def upstream(request):
        calls.append(request)
        if request.url.path.endswith(doa_api.CROPS):
            rows = [{"id": 45, "cropId": "03/02/013", "description": "Potato",
                     "presignedUrl": "signed-image-url"}]
            return httpx.Response(200, json=dict(resultStatus="SUCCESSFUL", payloadDto=rows, totalPages=1))
        assert request.url.path.endswith(doa_api.VARIETIES)
        assert request.url.params["cropId"] == "03/02/013"
        page = int(request.url.params["page"])
        row = {"varietyId": f"code-{page}", "varietyName": ["Hilstar", "Granola"][page],
               "seedRequirement": None, "maturityTime": "90",
               "cropDTO": {"cropId": "03/02/013", "presignedUrl": "signed-image-url"}}
        return httpx.Response(200, json=dict(resultStatus="SUCCESSFUL", payloadDto=[row], totalPages=2, number=page))

    monkeypatch.setattr(doa_api, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(doa_api, "_cache", {})
    monkeypatch.setattr(doa_api.httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(upstream), **kw))
    app = FastAPI()
    app.include_router(doa_api.router)
    client = TestClient(app)
    response = client.get("/api/doa/varieties", params={"crop": "Potato"})
    assert response.status_code == 200
    assert "signed-image-url" not in response.text
    assert [row["name"] for row in response.json()["varieties"]] == ["Hilstar", "Granola"]
    client.get("/api/doa/varieties", params={"crop": "potato"})
    assert len(calls) == 3


def test_gateway_failure_keeps_old_snapshot_and_backs_off(monkeypatch, tmp_path):
    old_timestamp = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    (tmp_path / "crops.json").write_text(json.dumps({
        "retrieved_at": old_timestamp, "records": [{"id": 45, "code": "03/02/013", "name": "Potato"}]
    }), encoding="utf8")
    attempts = []

    def fail(*args):
        attempts.append(args)
        raise httpx.ReadTimeout("DOA offline")

    monkeypatch.setattr(doa_api, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(doa_api, "_cache", {})
    monkeypatch.setattr(doa_api, "_retry_after", {})
    monkeypatch.setattr(doa_api, "_fetch", fail)
    for _ in range(2):
        source, crop = doa_api._crop("Potato")
        assert source["stale"] is True
        assert source["retrieved_at"] == old_timestamp
        assert crop["id"] == 45
    assert len(attempts) == 1


def test_named_public_seed_reference_and_existing_price_routing(monkeypatch):
    payload = {
        "varieties": [{"name": "Bg 360", "maturity": "105", "bearing_days": 105,
                       "seed_requirement": "80 kg/ha"}],
        "source": {"documentation": doa_api.DOCS + "/crop-details",
                   "retrieved_at": "2026-11-14T00:00:00+00:00", "stale": False},
    }
    monkeypatch.setattr(doa_reference, "variety_reference", lambda crop: payload)
    answer = doa_reference.answer_doa_reference("What is the official seed requirement for Paddy Bg360?", [])
    assert "80 kg/ha" in answer["answer"]
    assert answer["sources"][0]["url"].endswith("/docs/crop-details")
    assert bilingual_result(answer, "si")["translation_validation"]["is_valid"]
    assert doa_reference.answer_doa_reference("What is the seed price for the official Paddy variety Bg360?", []) is None
