"""Private Asterisk AudioSocket gateway for one Sinhala research call at a time."""
import asyncio
import logging
import os
import re
import sqlite3
import struct
import wave
from collections import deque
from io import BytesIO
from pathlib import Path
from uuid import UUID

import av
import httpx
import numpy as np
from fastapi import HTTPException

from profit_engine.call_dialogue import CallDialogue, NO, Reply, prompt
from profit_engine.call_followup import FollowupSettings, FollowupStore, deliver_followups, merge_answers
from profit_engine.speech_api import get_model, transcribe_audio

RATE = 8000
FRAME_BYTES = 320  # 20 ms signed 16-bit mono at 8 kHz.
SPEECH_LEVEL = 140
TURN_PAUSE = 1.2
PCM = 0x10
MAX_WAV_BYTES = 3_000_000
LOG = logging.getLogger(__name__)
CONSENT_OFFER = Reply('ඔබ කතා කරන අංකයට මේ පිළිතුර අස්වැන්නෙන් වට්සැප් පණිවිඩයක් ලෙස එවන්නද? කැමති නම් පණිවිඩය එවන්න කියන්න. නැත්නම් එපා කියන්න.', 'whatsapp-offer')
CONSENT_PREVIEW = Reply('හරි. මේ අත්හදා බැලීමේදී පණිවිඩය මෙහි සටහන් කරනවා. තව දෙයක් දැනගන්න ඕනෙද?', 'whatsapp-preview')
CONSENT_DECLINED = Reply('හරි. පණිවිඩයක් එවන්නේ නැහැ. තව දෙයක් දැනගන්න ඕනෙද?', 'whatsapp-declined')


def wav_bytes(pcm):
    target = BytesIO()
    with wave.open(target, 'wb') as stream:
        stream.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        stream.writeframes(pcm)
    return target.getvalue()


def phone_pcm(wav):
    resampler = av.AudioResampler(format='s16', layout='mono', rate=RATE)
    chunks = []
    with av.open(BytesIO(wav), format='wav') as container:
        for frame in container.decode(audio=0):
            frame.pts = None
            chunks.extend(out.to_ndarray().astype('<i2', copy=False).tobytes() for out in resampler.resample(frame))
        chunks.extend(out.to_ndarray().astype('<i2', copy=False).tobytes() for out in resampler.resample(None))
    pcm = b''.join(chunks)
    if not pcm or len(pcm) > 30 * RATE * 2:
        raise ValueError('Expected a voice clip between zero and 30 seconds')
    return pcm


async def read_packet(reader):
    kind, size = struct.unpack('!BH', await reader.readexactly(3))
    return kind, await reader.readexactly(size)


def packet(kind, payload=b''):
    return struct.pack('!BH', kind, len(payload)) + payload


async def play(writer, pcm):
    samples = np.frombuffer(pcm, dtype='<i2').astype(np.int32)
    audible = np.flatnonzero(np.abs(samples) >= 40)
    if audible.size:
        # The caller can reply as soon as the prompt goes quiet. Avoid keeping
        # the microphone closed through the synthesis model's trailing silence.
        pcm = pcm[:2 * (int(audible[-1]) + 1 + RATE // 8)]
    loop = asyncio.get_running_loop()
    deadline = loop.time()
    for offset in range(0, len(pcm), FRAME_BYTES):
        frame = pcm[offset:offset + FRAME_BYTES].ljust(FRAME_BYTES, b'\0')
        writer.write(packet(PCM, frame))
        await writer.drain()
        deadline = max(deadline + .02, loop.time())
        await asyncio.sleep(max(0, deadline - loop.time()))


class Voice:
    def __init__(self, client, endpoint, prompts):
        self.client = client
        self.endpoint = endpoint
        self.prompts = prompts
        self.prompt_audio = {}

    async def audio(self, reply):
        recording = self.prompts / f'{reply.prompt}.wav' if reply.prompt else None
        if recording and recording.is_file():
            if recording.stat().st_size > MAX_WAV_BYTES:
                raise ValueError('Recorded prompt is too large')
            return await asyncio.to_thread(phone_pcm, recording.read_bytes())
        if reply.prompt in self.prompt_audio:
            return self.prompt_audio[reply.prompt]

        chunks = bytearray()
        async with self.client.stream('POST', self.endpoint, json={'text': reply.text}) as response:
            response.raise_for_status()
            if response.headers.get('content-type', '').split(';')[0] != 'audio/wav':
                raise ValueError('The Sinhala voice service did not return WAV audio')
            async for chunk in response.aiter_bytes():
                if len(chunks) + len(chunk) > MAX_WAV_BYTES:
                    raise ValueError('The Sinhala voice clip is too large')
                chunks.extend(chunk)
        pcm = await asyncio.to_thread(phone_pcm, bytes(chunks))
        if reply.prompt:
            self.prompt_audio[reply.prompt] = pcm
        return pcm


async def listen(queue):
    """Bounded turn capture. RMS over 20 ms frames is the initial pilot baseline."""
    lead = deque(maxlen=15)
    audio = []
    voiced, quiet = 0, 0
    loop = asyncio.get_running_loop()
    deadline = loop.time() + 15
    while loop.time() < deadline:
        wait = deadline - loop.time()
        try:
            frame = await asyncio.wait_for(queue.get(), min(wait, TURN_PAUSE) if audio else wait)
        except asyncio.TimeoutError:
            break
        samples = np.frombuffer(frame, dtype='<i2').astype(np.float32)
        energy = float(np.sqrt(np.mean(samples * samples)))
        if not audio:
            lead.append(frame)
            voiced = voiced + 1 if energy >= SPEECH_LEVEL else 0
            if voiced >= 3:
                audio.extend(lead)
            continue
        audio.append(frame)
        quiet = quiet + 1 if energy < SPEECH_LEVEL else 0
        if quiet >= round(TURN_PAUSE / .02):
            break
    if not audio:
        return b''
    # Keep a short tail for the recognizer without decoding the whole end-of-turn pause.
    return b''.join(audio[:len(audio) - max(quiet - 10, 0)]).ljust(RATE * 2, b'\0')


async def recognize(pcm, hotwords=None):
    try:
        result = await asyncio.to_thread(transcribe_audio, wav_bytes(pcm), 'si', phone=True, hotwords=hotwords)
    except HTTPException as error:
        if error.status_code == 422:
            return ''
        raise
    return result['text']


async def handle_call(reader, writer, voice, recognition=recognize, *, followups=None, followup_mode='off'):
    capture = None
    pending = bytearray()
    playback = asyncio.Lock()
    followup_id = None
    awaiting_consent = False
    offered = False
    consented = False
    answers = []

    async def say(reply):
        pcm = await voice.audio(reply)
        async with playback:
            await play(writer, pcm)

    async def keepalive():
        # Asterisk times out an idle AudioSocket, including when a trunk suppresses silence.
        while True:
            await asyncio.sleep(.5)
            if not playback.locked():
                async with playback:
                    writer.write(packet(PCM, bytes(FRAME_BYTES)))
                    await writer.drain()

    async def read_media():
        while True:
            kind, payload = await read_packet(reader)
            if kind in (0x00, 0xFF):
                return
            if kind != PCM or not payload or len(payload) % 2:
                continue
            if capture is None:
                pending.clear()
                continue
            pending.extend(payload)
            while len(pending) >= FRAME_BYTES:
                if capture.full():
                    raise ValueError('AudioSocket input exceeded the capture buffer')
                capture.put_nowait(bytes(pending[:FRAME_BYTES]))
                del pending[:FRAME_BYTES]

    async def converse():
        nonlocal capture, awaiting_consent, offered, consented
        dialogue = CallDialogue()
        await say(prompt('welcome'))
        missed = 0
        for _ in range(16):
            pending.clear()
            capture = asyncio.Queue(maxsize=800)
            try:
                pcm = await listen(capture)
            finally:
                capture = None
            hints = None if awaiting_consent else dialogue.recognition_hint
            transcript = await recognition(pcm, hints) if pcm else ''
            if followup_id and transcript:
                spoken = ' '.join(re.sub(r'[^\w\s\u0d80-\u0dff]', ' ', transcript.lower()).split())
                if spoken in {'වට්සැප් එපා', 'පණිවිඩය එවන්න එපා'} or (awaiting_consent and spoken in NO | {'එපා'}):
                    consented, awaiting_consent, missed = False, False, 0
                    await say(CONSENT_DECLINED)
                    continue
                if awaiting_consent and spoken in {'පණිවිඩය එවන්න', 'ඔව් පණිවිඩය එවන්න', 'වට්සැප් එවන්න'}:
                    consented, awaiting_consent, missed = True, False, 0
                    await say(CONSENT_PREVIEW)
                    continue
            awaiting_consent = False
            if transcript:
                missed = 0
                reply = await asyncio.to_thread(dialogue.handle, transcript)
            else:
                missed += 1
                reply = dialogue.retry() if missed == 1 else prompt('goodbye', end=True)
            await say(reply)
            if reply.end:
                return
            if followup_id and reply.verified_answer:
                merge_answers(answers, reply.text)
                if answers and not offered:
                    offered = awaiting_consent = True
                    await say(CONSENT_OFFER)
        await say(prompt('goodbye'))

    tasks = []
    try:
        kind, call_id = await asyncio.wait_for(read_packet(reader), 5)
        if kind != 0x01 or len(call_id) != 16:
            return
        if followups is not None:
            candidate = str(UUID(bytes=call_id))
            try:
                permission = await asyncio.to_thread(followups.permission, candidate)
                if permission == 'keypad' or (permission == 'voice' and followup_mode == 'preview'):
                    followup_id = candidate
                    consented = offered = permission == 'keypad'
            except sqlite3.Error:
                LOG.warning('The follow-up lookup is unavailable')
        tasks = [asyncio.create_task(job()) for job in (read_media, converse, keepalive)]
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
        writer.write(packet(0x00))
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    except Exception as error:
        # Avoid logging transcripts, URLs from upstream exception text, or caller identifiers.
        LOG.warning('Call ended because a component failed (%s)', type(error).__name__)
        recording = voice.prompts / 'handoff.wav'
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if recording.is_file() and not writer.is_closing():
            try:
                await say(prompt('handoff'))
                writer.write(packet(0x00))
            except (ConnectionError, OSError, ValueError, av.FFmpegError):
                pass
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        writer.close()
        try:
            await writer.wait_closed()
        except ConnectionError:
            pass
        if followup_id:
            try:
                await asyncio.to_thread(followups.close_call, followup_id, followup_mode, consented, ' '.join(answers))
            except sqlite3.Error:
                LOG.warning('The follow-up could not be saved')


async def main():
    endpoint = os.getenv('CALL_SINHALA_TTS_URL', 'http://127.0.0.1:8716/tts')
    prompts = Path(os.getenv('CALL_PROMPTS_DIR', '.runtime/call-prompts'))
    current_call = asyncio.Lock()
    async with httpx.AsyncClient(timeout=35, trust_env=False) as client:
        followups = None
        mode = 'off'
        try:
            settings = FollowupSettings.load()
            if settings.mode != 'off':
                followups = await asyncio.to_thread(FollowupStore, settings.database)
                mode = settings.mode
        except (ValueError, OSError, sqlite3.Error):
            LOG.warning('The phone line is available with WhatsApp follow-ups disabled')
        voice = Voice(client, endpoint, prompts)
        # Fail at startup if there is no working voice for dynamic answers.
        await voice.audio(Reply('ආයුබෝවන්.'))
        LOG.info('Preparing the Sinhala greeting before accepting calls')
        await voice.audio(prompt('welcome'))
        LOG.info('Loading the local Sinhala recognition model')
        await asyncio.to_thread(get_model, 'si')

        async def incoming(reader, writer):
            if current_call.locked():
                writer.close()
                await writer.wait_closed()
                return
            async with current_call:
                await handle_call(reader, writer, voice, followups=followups, followup_mode=mode)

        server = await asyncio.start_server(incoming, '127.0.0.1', int(os.getenv('CALL_MEDIA_PORT', '9019')))
        LOG.info('Sinhala AudioSocket gateway ready')
        async with server:
            if followups is None:
                await server.serve_forever()
            else:
                async with asyncio.TaskGroup() as tasks:
                    tasks.create_task(deliver_followups(settings, followups, client))
                    tasks.create_task(server.serve_forever())


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    asyncio.run(main())
