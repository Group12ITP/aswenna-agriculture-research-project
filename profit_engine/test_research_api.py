"""Contracts for the new bridge; no expensive model loading in these unit tests."""
import asyncio
import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
import profit_engine.research_api as bridge


def client_for(monkeypatch, handler):
    async def ready():
        return 'http://research-worker'
    original_client = httpx.AsyncClient
    monkeypatch.setattr(bridge.worker, 'ensure', ready)
    monkeypatch.setattr(bridge.httpx, 'AsyncClient',
                        lambda **kwargs: original_client(transport=httpx.MockTransport(handler), **kwargs))
    app = FastAPI()
    app.include_router(bridge.router)
    return TestClient(app)


def test_preserves_quantities_response_and_source_status(monkeypatch):
    def upstream(request):
        assert request.url.path == '/simulate'
        assert request.read() == b'{"seed_kg_total":17,"area_acres":0.5}'
        return httpx.Response(422, json={'detail': 'unsupported crop combination'})
    client = client_for(monkeypatch, upstream)
    response = client.post('/api/research/simulate',
                           content=b'{"seed_kg_total":17,"area_acres":0.5}',
                           headers={'content-type': 'application/json'})
    assert response.status_code == 422
    assert response.json() == {'detail': 'unsupported crop combination'}
    assert response.headers['cache-control'] == 'no-store'


def test_forwards_multipart_boundary_and_binary_image(monkeypatch):
    def upstream(request):
        assert request.url.path == '/disease/predict'
        assert 'multipart/form-data; boundary=' in request.headers['content-type']
        assert b'\x00\xffJPEG' in request.read()
        assert b'Paddy' in request.read()
        return httpx.Response(200, json={'supported': True, 'accepted': False})
    client = client_for(monkeypatch, upstream)
    response = client.post('/api/research/disease/predict', data={'crop': 'Paddy'},
                           files={'file': ('leaf.jpg', b'\x00\xffJPEG', 'image/jpeg')})
    assert response.status_code == 200
    assert response.json()['accepted'] is False


def test_unknown_routes_and_wrong_methods_never_start_worker(monkeypatch):
    async def forbidden():
        raise AssertionError('worker should not start')
    monkeypatch.setattr(bridge.worker, 'ensure', forbidden)
    app = FastAPI()
    app.include_router(bridge.router)
    with TestClient(app) as client:
        assert client.get('/api/research/docs').status_code == 404
        assert client.get('/api/research/simulate').status_code == 405
        assert client.post('/api/research/disease/predict', content=b'x' * (bridge.MAX_BODY + 1)).status_code == 413


def test_missing_import_folder_has_clear_error_without_starting_process(monkeypatch, tmp_path):
    monkeypatch.setattr(bridge, 'ROOT', tmp_path)
    worker = bridge.ResearchWorker()
    from fastapi import HTTPException
    try:
        asyncio.run(worker.ensure())
        assert False, 'expected unavailable service'
    except HTTPException as error:
        assert error.status_code == 503
        assert 'folder is missing' in error.detail
    assert worker.process is None
