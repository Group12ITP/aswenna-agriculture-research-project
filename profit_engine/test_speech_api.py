from types import SimpleNamespace
import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from profit_engine import speech_api


@pytest.fixture
def client(monkeypatch):
    app = FastAPI()
    app.include_router(speech_api.router)
    monkeypatch.setattr(speech_api, 'get_model', lambda language='en': object())
    return TestClient(app)


@pytest.mark.parametrize('language', ['si', 'en'])
def test_transcript_is_returned_for_review_only(client, monkeypatch, language):
    def transcribe(payload, lang):
        assert payload == b'audio'
        assert lang == language
        return dict(text='Reviewed question', language=lang, review_required=True)
    monkeypatch.setattr(speech_api, 'transcribe_audio', transcribe)
    response = client.post(f'/api/speech/transcribe?language={language}', content=b'audio', headers={'content-type': 'audio/webm;codecs=opus'})
    assert response.status_code == 200
    assert response.json()['review_required'] is True
    assert 'answer' not in response.json()


@pytest.mark.parametrize('payload,content_type,status', [
    (b'', 'audio/wav', 422), (b'audio', 'text/plain', 415),
])
def test_invalid_uploads_rejected(client, payload, content_type, status):
    assert client.post('/api/speech/transcribe', content=payload, headers={'content-type': content_type}).status_code == status


def test_upload_limit(client, monkeypatch):
    monkeypatch.setattr(speech_api, 'MAX_BYTES', 4)
    assert client.post('/api/speech/transcribe', content=b'12345', headers={'content-type': 'audio/wav'}).status_code == 413


def test_unsupported_language_rejected(client):
    assert client.post('/api/speech/transcribe?language=fr', content=b'audio', headers={'content-type': 'audio/wav'}).status_code == 422


def test_missing_local_model_does_not_download(monkeypatch, tmp_path):
    monkeypatch.setattr(speech_api, '_models', {})
    monkeypatch.setattr(speech_api, 'MODEL_PATH', tmp_path / 'missing')
    with pytest.raises(Exception) as error:
        speech_api.get_model()
    assert error.value.status_code == 503


def test_decoder_rejects_overlong_compressed_duration(monkeypatch):
    pytest.importorskip('av')
    import wave
    from io import BytesIO
    payload = BytesIO()
    with wave.open(payload, 'wb') as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b'\x00\x00' * 16000 * 3)
    monkeypatch.setattr(speech_api, 'MAX_SECONDS', 2)
    with pytest.raises(Exception) as error:
        speech_api.decode_recording(payload.getvalue())
    assert error.value.status_code == 422


def test_no_speech_is_not_turned_into_a_question(monkeypatch):
    monkeypatch.setattr(speech_api, 'decode_recording', lambda payload: np.zeros(32000, dtype=np.float32))
    monkeypatch.setattr(speech_api, 'get_model', lambda language='en': SimpleNamespace(transcribe=lambda *args, **kwargs: (iter([]), None)))
    with pytest.raises(Exception) as error:
        speech_api.transcribe_audio(b'audio', 'si')
    assert error.value.status_code == 422


def test_model_receives_explicit_language_and_transcription_task(monkeypatch):
    calls = {}
    def model_call(audio, **kwargs):
        calls.update(kwargs)
        return iter([SimpleNamespace(text=' සිංහල ප්‍රශ්නය ')]), None
    monkeypatch.setattr(speech_api, 'decode_recording', lambda payload: np.ones(32000, dtype=np.float32))
    monkeypatch.setattr(speech_api, 'get_model', lambda language='en': SimpleNamespace(transcribe=model_call))
    result = speech_api.transcribe_audio(b'audio', 'si')
    assert calls['language'] == 'si'
    assert calls['task'] == 'transcribe'
    assert result['text'] == 'සිංහල ප්‍රශ්නය'
    assert result['review_required'] is True


def test_wrong_script_for_sinhala_is_not_returned_as_a_success(monkeypatch):
    monkeypatch.setattr(speech_api, 'decode_recording', lambda payload: np.ones(32000, dtype=np.float32))
    monkeypatch.setattr(speech_api, 'get_model', lambda language='en': SimpleNamespace(
        transcribe=lambda *args, **kwargs: (iter([SimpleNamespace(text='Wrong writing system')]), None)))
    with pytest.raises(Exception) as error:
        speech_api.transcribe_audio(b'audio', 'si')
    assert error.value.status_code == 422


def test_warmup_does_not_receive_or_store_audio(client):
    response = client.post('/api/speech/warmup?language=si')
    assert response.status_code == 200
    assert response.json() == {'status': 'ready', 'language': 'si'}


def test_warmup_does_not_replace_model_during_transcription(client):
    speech_api._transcription_lock.acquire()
    try:
        assert client.post('/api/speech/warmup?language=en').json()['status'] == 'busy'
    finally: speech_api._transcription_lock.release()


def test_gpu_runtime_failure_retries_same_audio_on_cpu(monkeypatch):
    monkeypatch.setattr(speech_api, '_gpu_disabled', False)
    monkeypatch.setattr(speech_api, 'decode_recording', lambda payload: np.ones(32000, dtype=np.float32))
    def fail(*args, **kwargs): raise RuntimeError('GPU out of memory')
    gpu = SimpleNamespace(model=SimpleNamespace(device='cuda'), transcribe=fail)
    cpu = SimpleNamespace(transcribe=lambda *args, **kwargs: (iter([SimpleNamespace(text='සිංහල ප්‍රශ්නය')]), None))
    monkeypatch.setattr(speech_api, 'get_model', lambda language: gpu)
    monkeypatch.setattr(speech_api, 'get_model_for_device', lambda *args: cpu)
    out = speech_api.transcribe_audio(b'audio', 'si')
    assert out['device'] == 'cpu'
    assert out['review_required']
    assert out['timings_seconds']['total'] >= 0
