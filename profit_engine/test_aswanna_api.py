import asyncio
from unittest.mock import AsyncMock
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from profit_engine import aswanna_api as bridge

@pytest.fixture
def harness(monkeypatch):
    app = FastAPI()
    app.include_router(bridge.router)
    monkeypatch.setattr(bridge.services, 'ensure', AsyncMock(return_value='http://127.0.0.1:4099'))
    original = httpx.AsyncClient
    captured = []
    def upstream(request):
        captured.append(request)
        return httpx.Response(401, json={'error': {'code': 'UNAUTHORIZED', 'message': 'Sign in required', 'fields': []}})
    def client(**kwargs):
        return original(transport=httpx.MockTransport(upstream), **kwargs)
    monkeypatch.setattr(bridge.httpx, 'AsyncClient', client)
    return TestClient(app), captured

def test_bridge_preserves_authentication_and_raw_receipt_bytes(harness):
    client, captured = harness
    response = client.post('/api/aswanna/bill-scan', content=b'\x89PNG\r\n\x1a\nTEST', headers={'Authorization': 'Bearer test-fixture', 'Content-Type': 'image/png'})
    assert response.status_code == 401
    assert response.json()['error']['code'] == 'UNAUTHORIZED'
    assert captured[0].headers['authorization'] == 'Bearer test-fixture'
    assert captured[0].content == b'\x89PNG\r\n\x1a\nTEST'
    assert captured[0].url.path == '/api/bill-scan'

def test_bridge_does_not_inject_an_account_token(harness):
    client, captured = harness
    response = client.get('/api/aswanna/expenses')
    assert response.status_code == 401
    assert 'authorization' not in captured[0].headers

def test_static_proxy_does_not_allow_writes(harness):
    client, captured = harness
    assert client.post('/aswanna/tracker').status_code == 405
    assert not captured

def test_bridge_rejects_oversized_requests_before_forwarding(harness):
    client, captured = harness
    assert client.post('/api/aswanna/bill-scan', content=b'x' * (16 * 1024 * 1024 + 1)).status_code == 413
    assert not captured
