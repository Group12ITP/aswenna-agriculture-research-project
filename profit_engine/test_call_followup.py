import asyncio
import hashlib
import hmac
import json
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import httpx
import pytest

from profit_engine.call_followup import FollowupSettings, FollowupStore, caller_number, submit_one
from profit_engine.call_followup_api import router
from profit_engine.call_gateway import FRAME_BYTES, PCM, handle_call, packet, read_packet

PRIVATE = 'a' * 64
NUMBER = '+12025550173'


@pytest.fixture
def followup_api(tmp_path, monkeypatch):
    env = dict(CALL_WHATSAPP_MODE='live', CALL_WHATSAPP_DB=str(tmp_path / 'outbox.sqlite3'),
               CALL_FOLLOWUP_TOKEN=PRIVATE, WHATSAPP_GRAPH_VERSION='v27.0', WHATSAPP_PHONE_NUMBER_ID='123456',
               WHATSAPP_ACCESS_TOKEN='test-access', WHATSAPP_TEMPLATE_NAME='requested_call_summary',
               WHATSAPP_TEMPLATE_LANGUAGE='si', WHATSAPP_APP_SECRET='test-app-secret',
               WHATSAPP_WEBHOOK_VERIFY_TOKEN='test-verify')
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    app = FastAPI()
    app.include_router(router)
    settings = FollowupSettings.load()
    return TestClient(app), settings, FollowupStore(settings.database)


def test_metadata_requires_credentials_and_canonical_numbers(followup_api):
    client, _, store = followup_api
    endpoint = '/api/call-followup/caller'
    call_id = str(uuid4())
    headers = {'Authorization': f'Bearer {PRIVATE}'}
    data = {'call_id': call_id, 'caller': NUMBER}
    assert client.post(endpoint, data=data).status_code == 401
    assert client.post(endpoint, data=data, headers=headers).status_code == 400
    data['keypad'] = '1'
    assert client.post(endpoint, data={**data, 'caller': '7000'}, headers=headers).status_code == 400
    assert client.post(endpoint, data={**data, 'call_id': 'bad'}, headers=headers).status_code == 400
    assert client.post(endpoint, data=data, headers=headers).status_code == 204
    assert store.permission(call_id) == 'keypad'
    assert caller_number('0770000000') == '+94770000000'
    store.close_call(call_id, 'preview', True, 'පරීක්ෂණ පිළිතුර')
    assert client.post(endpoint, data=data, headers=headers).status_code == 204
    assert store.counts() == {'preview': 1}
    assert store.claim() is None


def test_template_submission_and_signed_delivery_are_distinct(followup_api):
    client, settings, store = followup_api
    call_id = str(uuid4())
    store.register(call_id, NUMBER, keypad=True)
    summary = 'බඩ ඉරිඟු බීජ කිලෝ දහය ඉඳලා දහහතර දක්වා.'
    store.close_call(call_id, 'live', True, summary)
    seen = []

    def graph(request):
        seen.append(request)
        assert str(request.url) == 'https://graph.facebook.com/v27.0/123456/messages'
        payload = json.loads(request.content)
        assert payload['to'] == NUMBER[1:] and payload['biz_opaque_callback_data'] == call_id
        assert payload['template']['components'][0]['parameters'] == [{'type': 'text', 'text': summary}]
        return httpx.Response(200, json={'messages': [{'id': 'wamid.synthetic'}]})

    async def submit():
        async with httpx.AsyncClient(transport=httpx.MockTransport(graph)) as transport:
            assert await submit_one(settings, store, transport)
            assert not await submit_one(settings, store, transport)

    asyncio.run(submit())
    assert len(seen) == 1 and store.counts() == {'accepted': 1}
    with store.connect() as db:
        assert tuple(db.execute('SELECT recipient, summary FROM call_followups').fetchone()) == (None, None)

    endpoint = '/api/call-followup/whatsapp-webhook'
    challenge = {'hub.mode': 'subscribe', 'hub.challenge': '1234567', 'hub.verify_token': settings.verify_token}
    assert client.get(endpoint, params=challenge).text == '1234567'
    assert client.get(endpoint, params={**challenge, 'hub.verify_token': 'wrong'}).status_code == 403

    def event(state, phone_id=settings.phone_id):
        body = json.dumps({'object': 'whatsapp_business_account', 'entry': [{'changes': [{
            'field': 'messages', 'value': {'metadata': {'phone_number_id': phone_id}, 'statuses': [
                {'id': 'wamid.synthetic', 'biz_opaque_callback_data': call_id, 'status': state},
            ]},
        }]}]}).encode()
        signature = 'sha256=' + hmac.new(settings.app_secret.encode(), body, hashlib.sha256).hexdigest()
        return body, {'X-Hub-Signature-256': signature}

    body, headers = event('delivered')
    assert client.post(endpoint, content=body).status_code == 401
    wrong, other_headers = event('delivered', phone_id='111111')
    assert client.post(endpoint, content=wrong, headers=other_headers).status_code == 200
    assert store.counts() == {'accepted': 1}
    assert client.post(endpoint, content=body, headers=headers).status_code == 200
    failed, failed_headers = event('failed')
    assert client.post(endpoint, content=failed, headers=failed_headers).status_code == 200
    assert store.counts() == {'delivered': 1}


def test_ambiguous_send_is_not_retried(followup_api):
    _, settings, store = followup_api
    call_id = str(uuid4())
    store.register(call_id, NUMBER, keypad=True)
    store.close_call(call_id, 'live', True, 'පරීක්ෂණ පිළිතුර')

    def graph(request):
        raise httpx.ReadTimeout('test timeout', request=request)

    async def submit():
        async with httpx.AsyncClient(transport=httpx.MockTransport(graph)) as transport:
            assert await submit_one(settings, store, transport)
            assert not await submit_one(settings, store, transport)

    asyncio.run(submit())
    assert store.counts() == {'uncertain': 1}


@pytest.mark.parametrize(('permission', 'state'), [
    ('පණිවිඩය එවන්න', 'preview'), ('ඔව්', 'discarded'), ('එපා', 'discarded'), ('keypad', 'queued'),
])
def test_audio_call_requires_explicit_permission_and_hangup(tmp_path, permission, state):
    store = FollowupStore(tmp_path / 'outbox.sqlite3')
    call_id = uuid4()
    keypad = permission == 'keypad'
    store.register(str(call_id), NUMBER, keypad=keypad)
    voiced = b'\x00\x10' * (FRAME_BYTES // 2)
    transcripts = iter(('වියළි කලාපයේ දෙමුහුන් බඩඉරිඟු අක්කර දෙකකට බීජ කොපමණද?', 'ඔව්', permission))

    class Voice:
        prompts = Path('.')

        async def audio(self, reply):
            self.replies.append(reply)
            return voiced

    async def conversation():
        voice = Voice()
        voice.replies = []
        done = asyncio.Event()

        async def recognize(_pcm, _hints):
            return next(transcripts)

        async def receive(reader, writer):
            await handle_call(reader, writer, voice, recognize, followups=store, followup_mode='live' if keypad else 'preview')
            done.set()

        async def utterance(writer):
            await asyncio.sleep(.06)
            writer.write(packet(PCM, voiced) * 8 + packet(PCM, bytes(FRAME_BYTES)) * 61)
            await writer.drain()

        async def verify_voice(reader):
            received = await read_packet(reader)
            while received == (PCM, bytes(FRAME_BYTES)):
                received = await read_packet(reader)
            assert received == (PCM, voiced)

        async with await asyncio.start_server(receive, '127.0.0.1', 0) as server:
            reader, writer = await asyncio.open_connection('127.0.0.1', server.sockets[0].getsockname()[1])
            try:
                writer.write(packet(1, call_id.bytes))
                await verify_voice(reader)  # Greeting
                await utterance(writer)
                await verify_voice(reader)  # Acreage read-back
                await utterance(writer)
                await verify_voice(reader)  # Verified answer
                if keypad:
                    assert voice.replies[-1].verified_answer
                    await asyncio.sleep(.06)  # Let the gateway finish sending the answer before hang-up.
                else:
                    await verify_voice(reader)  # WhatsApp consent request
                    assert voice.replies[-1].prompt == 'whatsapp-offer'
                    await utterance(writer)
                    await verify_voice(reader)
                assert store.counts() == {'awaiting': 1}
                writer.write(packet(0))
                await writer.drain()
                await done.wait()
            finally:
                writer.close()
                await writer.wait_closed()

    asyncio.run(asyncio.wait_for(conversation(), 8))
    assert store.counts() == {state: 1}
