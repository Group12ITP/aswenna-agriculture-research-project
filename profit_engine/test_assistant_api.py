from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from profit_engine import assistant_api


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(assistant_api.router)
    return TestClient(app)


def test_hybrid_route_keeps_guards_and_tools_enabled(client, monkeypatch):
    calls = {}
    def chat(**kwargs):
        calls.update(kwargs)
        return dict(answer='Grounded answer', tool_calls=[], facts=[], validation={'is_valid': True})
    monkeypatch.setattr(assistant_api, 'get_agent', lambda mode: SimpleNamespace(chat=chat))
    response = client.post('/api/agent/chat', json={'message': '  Explain limits  '})
    assert response.status_code == 200
    assert calls == dict(message='Explain limits', language='en', hybrid_slot_extraction=True, force_template=False)
    assert response.json()['mode'] == 'hybrid'


@pytest.mark.parametrize('payload', [
    {'message': 'Explain limits', 'bypass_number_guard': True},
    {'message': 'Explain limits', 'disable_tools': True},
    {'message': 'Explain limits', 'mode': 'mock'},
    {'message': ' '}, {'message': 'x' * 2001},
])
def test_public_route_rejects_invalid_or_ablation_controls(client, payload):
    assert client.post('/api/agent/chat', json=payload).status_code == 422


def test_template_mode_is_explicit(client, monkeypatch):
    def chat(**kwargs):
        assert kwargs['force_template'] is True
        assert kwargs['hybrid_slot_extraction'] is False
        return dict(answer='Template answer', tool_calls=[], facts=[], validation={'is_valid': True})
    monkeypatch.setattr(assistant_api, 'get_agent', lambda mode: SimpleNamespace(chat=chat))
    response = client.post('/api/agent/chat', json={'message': 'Explain limits', 'mode': 'templates'})
    assert response.status_code == 200
    assert response.json()['mode'] == 'templates'


def test_invalid_answer_is_not_returned(client, monkeypatch):
    monkeypatch.setattr(assistant_api, 'get_agent', lambda mode: SimpleNamespace(chat=lambda **kwargs:
        dict(answer='Unsafe answer', validation={'is_valid': False})))
    response = client.post('/api/agent/chat', json={'message': 'Explain limits'})
    assert response.status_code == 502
    assert 'Unsafe answer' not in response.text


def test_model_failure_does_not_fabricate_a_success(client, monkeypatch):
    def fail(mode):
        raise RuntimeError('private backend detail')
    monkeypatch.setattr(assistant_api, 'get_agent', fail)
    response = client.post('/api/agent/chat', json={'message': 'Explain limits'})
    assert response.status_code == 503
    assert 'private backend detail' not in response.text


def test_knowledge_path_has_citations_without_llm_dependency(client, monkeypatch):
    monkeypatch.setattr(assistant_api, 'get_agent', lambda mode: pytest.fail('Knowledge arithmetic must not depend on model generation'))
    response = client.post('/api/agent/chat', json={'message': '2 acres dry zone hybrid', 'history': ['How many seed kg for maize?']})
    assert response.status_code == 200
    data = response.json()
    assert data['validation']['method'] == 'source_bound_calculation'
    assert data['facts'][0]['options'][0]['total_high_kg'] == 14
    assert data['presentation']['headline'] == '10–14 kg of maize seed'
    assert 'Historical' in data['presentation']['note']
    assert client.get('/api/agent/sources/' + data['sources'][0]['id']).status_code == 200


def test_history_limits_and_source_ids(client):
    assert client.post('/api/agent/chat', json={'message': 'Seed?', 'history': ['x'] * 7}).status_code == 422
    assert client.post('/api/agent/chat', json={'message': 'Seed?', 'history': ['x' * 2001]}).status_code == 422
    assert client.get('/api/agent/sources/not-a-source').status_code == 404


def test_hybrid_cost_then_split_plot_followup_without_local_language_model(client, monkeypatch):
    monkeypatch.setattr(assistant_api, 'get_agent', lambda mode: pytest.fail('This thread uses the farm tools'))
    history = []
    for message in [
        'What is the estimated cost of growing potatoes on 1 irrigated acre in Badulla?',
        'Maha',
        'For that same land and budget, how can I earn more profit? Compare other crops and split the land between two crops.',
    ]:
        response = client.post('/api/agent/chat', json={'message': message, 'history': history})
        assert response.status_code == 200, response.text
        history.append(message)
        data = response.json()
        assert data['farm_context']['area_acres'] == 1
        assert data['farm_context']['crop'] == 'Potato'
        if message == 'Maha':
            assert data['tool_calls'][0]['name'] == 'estimate_cost'
            assert data['answer_status'] == 'answered'
    plan = data['facts'][0]
    assert plan['budget_source'] == 'original_crop_estimate'
    split = plan['plans']['2']
    assert split['cash_cost_lkr'] <= plan['budget_lkr']
    assert sum(plot['area_acres'] for plot in split['plots']) <= 1
    assert len({plot['crop'] for plot in split['plots']}) == 2
