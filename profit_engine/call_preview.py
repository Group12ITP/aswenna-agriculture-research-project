"""Loopback-only browser entry point for testing the existing Sinhala call agent."""
import asyncio
import base64
import json
import os
import secrets
import socket
import subprocess
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path

import av
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

from profit_engine.call_dialogue import CallDialogue, prompt
from profit_engine.call_gateway import Voice, wav_bytes
from profit_engine.speech_api import MAX_BYTES, SUPPORTED_TYPES, transcribe_audio

ROOT = Path(__file__).resolve().parents[1]
MAX_SESSIONS = 8
TTS_PORT = 8717


@dataclass
class TestCall:
    dialogue: CallDialogue = field(default_factory=CallDialogue)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    turns: int = 0
    ended: bool = False


@asynccontextmanager
async def lifespan(app):
    async with httpx.AsyncClient(timeout=35, trust_env=False) as client:
        app.state.voice = Voice(client, f'http://127.0.0.1:{TTS_PORT}/tts', ROOT / '.runtime/call-prompts')
        app.state.calls = {}
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get('/')
def preview():
    return FileResponse(Path(__file__).with_name('call_preview.html'), headers={'Cache-Control': 'no-store'})


@app.get('/api/ready')
async def ready(request: Request):
    try:
        response = await request.app.state.voice.client.get(f'http://127.0.0.1:{TTS_PORT}/ready', timeout=1.0)
        return {'ready': response.is_success}
    except httpx.RequestError:
        return {'ready': False}


async def reply_payload(voice, reply):
    try:
        audio = await voice.audio(reply)
        encoded = base64.b64encode(wav_bytes(audio)).decode('ascii')
    except (httpx.HTTPError, av.FFmpegError, OSError, ValueError):
        encoded = None
    return {'reply': reply.text, 'audio': encoded, 'ended': reply.end}


@app.post('/api/calls')
async def start_call(request: Request):
    if request.headers.get('content-type', '').split(';')[0] != 'application/json':
        raise HTTPException(415, 'Use the local browser test page to start a call.')
    calls = request.app.state.calls
    if len(calls) >= MAX_SESSIONS:
        oldest_idle = next((key for key, call in calls.items() if not call.lock.locked()), None)
        if oldest_idle is None:
            raise HTTPException(429, 'All test calls are busy. Try again shortly.')
        del calls[oldest_idle]
    call_id = secrets.token_urlsafe(18)
    call = TestCall()
    calls[call_id] = call
    async with call.lock:
        return {'call_id': call_id, **await reply_payload(request.app.state.voice, prompt('welcome'))}


@app.post('/api/calls/{call_id}/turn')
async def call_turn(call_id: str, request: Request):
    call = request.app.state.calls.get(call_id)
    if call is None:
        raise HTTPException(404, 'This test call has expired. Start a new call.')
    if call.lock.locked():
        raise HTTPException(409, 'Wait for the current reply before sending another question.')

    async with call.lock:
        if call.ended or call.turns >= 16:
            raise HTTPException(409, 'This test call has ended. Start a new call.')
        content_type = request.headers.get('content-type', '').split(';')[0].lower()
        if content_type == 'application/json':
            payload = await read_turn_body(request, 4096)
            try:
                fields = json.loads(payload)
            except ValueError as error:
                raise HTTPException(422, 'Enter a Sinhala question.') from error
            message = fields.get('text') if isinstance(fields, dict) else None
            if not isinstance(message, str) or not message.strip() or len(message) > 500:
                raise HTTPException(422, 'Enter a question of up to 500 characters.')
            transcript = message.strip()
        elif content_type in SUPPORTED_TYPES:
            audio = await read_turn_body(request, MAX_BYTES)
            try:
                result = await asyncio.to_thread(transcribe_audio, audio, 'si')
            except HTTPException as error:
                if error.status_code == 422:
                    raise HTTPException(422, 'I could not understand the recording. Speak for at least one second, or type the question.') from error
                raise
            transcript = result['text']
        else:
            raise HTTPException(415, 'Use the microphone or choose a WAV, M4A, MP3, Ogg, or WebM recording.')

        reply = await asyncio.to_thread(call.dialogue.handle, transcript)
        call.turns += 1
        call.ended = reply.end or call.turns == 16
        response = await reply_payload(request.app.state.voice, reply)
        if call.ended:
            request.app.state.calls.pop(call_id, None)
        return {**response, 'transcript': transcript, 'ended': call.ended}


async def read_turn_body(request, limit):
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > limit:
            raise HTTPException(413, 'The question or recording is too large.')
        payload.extend(chunk)
    return bytes(payload)


def run_preview():
    import uvicorn

    runtime = ROOT / '.runtime'
    voice_python = runtime / 'call-voice-env' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    model = runtime / 'call-sinhalavits'
    if not voice_python.is_file() or not (model / 'Nipunika_210000.pth').is_file():
        raise SystemExit('Set up SinhalaVITS using telephony/README.md before starting the preview.')
    for port in (8716, TTS_PORT):
        try:
            with socket.socket() as listener:
                listener.bind(('127.0.0.1', port))
        except OSError as error:
            raise SystemExit(f'Port {port} is already in use or unavailable. Stop the previous local voice test first.') from error
    env = {**os.environ, 'CALL_SINHALAVITS_DIR': str(model), 'OMP_NUM_THREADS': os.environ.get('OMP_NUM_THREADS', '4')}
    with subprocess.Popen([str(voice_python), '-m', 'uvicorn', 'profit_engine.call_neural_voice:app',
                           '--host', '127.0.0.1', '--port', str(TTS_PORT)], cwd=ROOT, env=env,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as voice:
        try:
            uvicorn.run(app, host='127.0.0.1', port=8716)
        finally:
            voice.terminate()
            try:
                voice.wait(timeout=5)
            except subprocess.TimeoutExpired:
                voice.kill()


if __name__ == '__main__':
    run_preview()
