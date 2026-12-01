import asyncio
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from profit_engine.call_dialogue import CallDialogue, Reply, number_words, prompt
from profit_engine.call_gateway import FRAME_BYTES, PCM, Voice, handle_call, listen, packet, phone_pcm, play, read_packet, wav_bytes
from profit_engine import call_neural_voice, call_preview


def test_colloquial_cost_call_confirms_area_and_reuses_engine(monkeypatch):
    import profit_engine.call_dialogue as module

    seen = []

    def calculate(message, history):
        context = module.context_from(history)
        seen.append(context)
        return {'answer_status': 'answered', 'validation': {'is_valid': True}, 'facts': [
            {'engine': 'cost_estimator', 'predicted_cost': {'cash_cost_lkr': 25150.50}}
        ]}

    monkeypatch.setattr(module, 'answer_cost_followup', calculate)
    call = CallDialogue()
    assert call.handle('හලෝ').prompt == 'greeting'
    assert 'දිස්ත්‍රික්කයේ' in call.handle('තක්කාලි වවන්න කීයක් විතර යයිද?').text
    assert 'කන්නයේ' in call.handle('බදුල්ල').text
    assert 'වාරි ජලය' in call.handle('මහ කන්නය').text
    assert 'අක්කර කීයක්ද' in call.handle('වාරි ජලය').text
    assert 'දෙක දශම පහ' in call.handle('අක්කර දෙකහමාරක්').text
    assert not seen
    assert 'අක්කර කීයක්ද' in call.handle('නෑ').text
    assert 'එක දශම පහ' in call.handle('අක්කර එකහමාරක්').text
    answer = call.handle('ඔව්, හරි')
    assert seen[0]['area_acres'] == 1.5
    assert f'රුපියල් {number_words(25150.50)}' in answer.text
    assert call.handle('ආයෙත් කියන්න') == answer
    assert call.handle('පළිබෝධනාශක මාත්‍රාව කොපමණද?').prompt == 'handoff'
    assert call.handle('බායි').end


def test_seed_call_uses_recorded_range():
    call = CallDialogue()
    assert 'හරිද' in call.handle('වියළි කලාපයේ දෙමුහුන් බඩඉරිඟු අක්කර 2 සඳහා බීජ කොපමණද?').text
    reply = call.handle('ඔව්')
    assert f'කිලෝ {number_words(10)} ඉඳලා {number_words(14)} දක්වා' in reply.text


def test_seed_call_recovers_a_misheard_crop_and_bare_area():
    call = CallDialogue()
    assert 'බෝගයද' in call.handle('බීජ කොපමණ ඕනේද?').text
    assert 'බඩ ඉරිඟු ද?' in call.handle('දෙමුහුන් බත ඉරෙඟු').text
    assert 'බෝගයේ නම' in call.handle('නෑ').text
    assert not call.history[-1].endswith('බඩ ඉරිඟු')
    assert 'බඩ ඉරිඟු ද?' in call.handle('දෙමුහුන් බත ඉරෙඟු').text
    assert 'කලාපවලින්' in call.handle('හරි ඔව්').text
    assert 'අක්කර කීයක්ද' in call.handle('වියලි කලාපය').text
    assert 'අක්කර ගණන' in call.retry().text
    assert 'අක්කර දෙක කියලා' in call.handle('දෙකක්').text
    assert 'කිලෝ දහය ඉඳලා දහහතර' in call.handle('ඔව්').text


def test_seed_call_accepts_spoken_area_endings_and_units():
    for amount in ('අක්කර දෙකකට', 'දෙකක් අක්කර', 'අකර දෙකක්'):
        call = CallDialogue()
        assert 'අක්කර දෙක කියලා' in call.handle(f'වියළි කලාපයේ දෙමුහුන් බඩඉරිඟු {amount} බීජ කීයක්ද?').text
        assert 'කිලෝ දහය ඉඳලා දහහතර' in call.handle('ඔව්').text

    call = CallDialogue()
    assert 'අක්කර කීයක්ද' in call.handle('වියළි කලාපයේ දෙමුහුන් බඩඉරිඟු බීජ කීයක්ද?').text
    assert 'අක්කර දෙක කියලා' in call.handle('2ක්').text
    assert 'කිලෝ දහය ඉඳලා දහහතර' in call.handle('ඔව්').text

    call = CallDialogue()
    assert 'අක්කර කීයක්ද' in call.handle('වියළි කලාපයේ දෙමුහුන් බඩඉරිඟු බීජ කීයක්ද?').text
    assert 'අක්කර බිංදුව දශම පහ' in call.handle('.5').text


def test_seed_call_asks_for_the_variety_when_rates_differ():
    call = CallDialogue()
    assert 'හරිද' in call.handle('වියළි කලාපයේ බඩ ඉරිඟු අක්කර දෙකකට බීජ කොපමණද?').text
    assert 'දෙමුහුන් වර්ගයක්ද' in call.handle('ඔව්').text
    assert 'කිලෝ දහය ඉඳලා දහහතර' in call.handle('දෙමුහුන් ප්‍රභේදයක්').text


def test_phone_keeps_a_quiet_reply_across_a_pause():
    quiet_voice = b'\xc8\x00' * (FRAME_BYTES // 2)
    second_word = b'\x01\x01' * (FRAME_BYTES // 2)
    silence = bytes(FRAME_BYTES)

    async def capture():
        queue = asyncio.Queue()
        for frame in [quiet_voice] * 8 + [silence] * 45 + [second_word] * 8 + [silence] * 60:
            queue.put_nowait(frame)
        return await listen(queue)

    audio = asyncio.run(capture())
    assert audio.startswith(quiet_voice)
    assert second_word in audio


def test_phone_prompt_does_not_keep_microphone_closed_through_silent_tail():
    class Writer:
        def __init__(self):
            self.frames = []

        def write(self, frame):
            self.frames.append(frame)

        async def drain(self):
            pass

    writer = Writer()
    speech = b'\x00\x01' * (FRAME_BYTES // 2)
    asyncio.run(play(writer, speech + bytes(FRAME_BYTES * 50)))
    assert writer.frames[0] == packet(PCM, speech)
    assert len(writer.frames) == 8


def test_tts_endpoint_uses_romanizer_and_returns_an_in_memory_wav(monkeypatch):
    class Model:
        def tts(self, text):
            assert text == 'romanized'
            return b'\0' * FRAME_BYTES

        def save_wav(self, pcm, target):
            target.write(wav_bytes(pcm))

    monkeypatch.setattr(call_neural_voice, 'runtime', lambda: (Model(), lambda _: 'romanized'))
    client = TestClient(call_neural_voice.app)
    response = client.post('/tts', json={'text': 'ආයුබෝවන්!'})
    assert response.headers['content-type'] == 'audio/wav'
    assert response.headers['cache-control'] == 'no-store'
    assert len(phone_pcm(response.content)) == FRAME_BYTES
    assert client.post('/tts', json={'text': 'Hello'}).status_code == 422


def test_browser_preview_supports_text_and_recorded_turns(monkeypatch):
    from base64 import b64decode

    async def speak(self, reply):
        return bytes(FRAME_BYTES)

    def transcribe(audio, language):
        assert audio == b'test recording' and language == 'si'
        return {'text': 'ඔව්'}

    monkeypatch.setattr(call_preview.Voice, 'audio', speak)
    monkeypatch.setattr(call_preview, 'transcribe_audio', transcribe)
    with TestClient(call_preview.app) as client:
        assert 'Start test call' in client.get('/').text
        call = client.post('/api/calls', json={}).json()
        assert b64decode(call['audio']).startswith(b'RIFF')
        turn_url = f'/api/calls/{call["call_id"]}/turn'
        first = client.post(turn_url, json={'text': 'How much hybrid maize seed for 2 acres in the dry zone?'}).json()
        assert 'හරිද' in first['reply']
        result = client.post(turn_url, content=b'test recording', headers={'Content-Type': 'audio/wav'}).json()
        assert result['transcript'] == 'ඔව්'
        assert 'දහය ඉඳලා දහහතර' in result['reply']
        assert client.post(turn_url, json={'text': 'බායි'}).json()['ended'] is True
        assert client.post(turn_url, json={'text': 'හලෝ'}).status_code == 404


def test_voice_reuses_the_prepared_greeting(tmp_path):
    async def verify():
        requests = []
        pcm = b'\x01\0' * (FRAME_BYTES // 2)

        def synthesize(request):
            requests.append(request)
            return httpx.Response(200, content=wav_bytes(pcm), headers={'content-type': 'audio/wav'})

        async with httpx.AsyncClient(transport=httpx.MockTransport(synthesize)) as client:
            voice = Voice(client, 'http://127.0.0.1/tts', tmp_path)
            assert await voice.audio(prompt('welcome')) == pcm
            assert await voice.audio(prompt('welcome')) == pcm
            assert len(requests) == 1

    asyncio.run(verify())


def test_audiosocket_turn_and_goodbye_over_tcp():
    sound = b'\x01\x00' * (FRAME_BYTES // 2)

    class Voice:
        prompts = Path('.')

        async def audio(self, reply: Reply):
            assert reply.prompt in {'welcome', 'goodbye'}
            return sound

    async def simulate():
        async def recognize(pcm, hotwords):
            assert len(pcm) >= 16000
            assert hotwords is None
            return 'බායි'

        async def accept(reader, writer):
            await handle_call(reader, writer, Voice(), recognize)

        async with await asyncio.start_server(accept, '127.0.0.1', 0) as server:
            port = server.sockets[0].getsockname()[1]
            reader, writer = await asyncio.open_connection('127.0.0.1', port)
            try:
                writer.write(packet(0x01, bytes(range(16))))
                assert await read_packet(reader) == (PCM, sound)
                await asyncio.sleep(.06)
                # A quiet reply still clears the phone's capture threshold.
                voice = packet(PCM, b'\xc8\x00' * (FRAME_BYTES // 2))
                # Emulate a carrier that sends no packets once the caller stops talking.
                writer.write(voice * 20)
                await writer.drain()
                received = await read_packet(reader)
                assert received == (PCM, bytes(FRAME_BYTES))
                while received == (PCM, bytes(FRAME_BYTES)):
                    received = await read_packet(reader)
                assert received == (PCM, sound)
                assert await read_packet(reader) == (0, b'')
            finally:
                writer.close()
                await writer.wait_closed()

    asyncio.run(asyncio.wait_for(simulate(), 5))
