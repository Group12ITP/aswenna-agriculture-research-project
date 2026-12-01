from io import BytesIO
import wave
import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from profit_engine import tts_api


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(tts_api.router)
    return TestClient(app)


@pytest.mark.parametrize('payload', [{'text': ''}, {'text': 'x' * 601}, {'text': 'hello', 'language': 'fr'}, {'text': 'hello', 'voice_path': '../file'}])
def test_tts_input_boundaries(client, payload):
    assert client.post('/api/speech/synthesize', json=payload).status_code == 422


def test_tts_never_returns_silent_success_on_failure(client, monkeypatch):
    def fail(*args):
        raise RuntimeError('private detail')
    monkeypatch.setattr(tts_api, 'synthesize', fail)
    response = client.post('/api/speech/synthesize', json={'text': 'ආයුබෝවන්', 'language': 'si'})
    assert response.status_code == 503
    assert 'private detail' not in response.text


@pytest.mark.parametrize('language,text', [('si', 'ආයුබෝවන්. ඔබට උදව් කරන්නේ කොහොමද?'), ('ta', 'வணக்கம். நான் உங்களுக்கு எப்படி உதவலாம்?')])
def test_real_offline_sinhala_synthesis_is_a_nonempty_wav(client, language, text):
    pytest.importorskip('espeakng_loader')
    response = client.post('/api/speech/synthesize', json={'text': text, 'language': language})
    assert response.status_code == 200, response.text[:300] if response.status_code != 200 else ''
    assert response.headers['cache-control'] == 'no-store'
    assert response.headers['content-type'] == 'audio/wav'
    with wave.open(BytesIO(response.content), 'rb') as audio:
        assert audio.getnchannels() == 1
        assert 0 < audio.getnframes() / audio.getframerate() <= tts_api.MAX_SECONDS
        pcm = np.frombuffer(audio.readframes(audio.getnframes()), dtype='<i2')
        assert np.max(np.abs(pcm.astype(np.int32))) > 100


def test_concurrent_synthesis_is_rejected_instead_of_mixing_voices(client):
    tts_api._lock.acquire()
    try:
        response = client.post('/api/speech/synthesize', json={'text': 'ආයුබෝවන්', 'language': 'si'})
        assert response.status_code == 429
    finally:
        tts_api._lock.release()
