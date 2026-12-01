"""Offline eSpeak NG speech. Audio stays in memory; no hosted voice service."""
import ctypes
import importlib.util
import logging
import wave
from io import BytesIO
from threading import Lock
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix='/api/speech', tags=['Speech'])
logger = logging.getLogger(__name__)
_lock = Lock()
_runtime = None
_callback_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
MAX_SECONDS = 90


class SynthesisRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str = Field(min_length=1, max_length=600)
    language: Literal['si', 'en', 'ta'] = 'si'


def get_runtime():
    global _runtime
    if _runtime is None:
        try:
            import espeakng_loader
        except ImportError as error:
            raise HTTPException(status_code=503, detail='Offline speech is not installed. Install requirements-tts.txt in the API environment.') from error
        lib = espeakng_loader.load_library()
        if lib is None:
            raise HTTPException(status_code=503, detail='Offline speech could not load on this host.')
        lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        lib.espeak_Initialize.restype = ctypes.c_int
        lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
        lib.espeak_SetVoiceByName.restype = ctypes.c_int
        lib.espeak_SetParameter.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        lib.espeak_SetParameter.restype = ctypes.c_int
        lib.espeak_SetSynthCallback.argtypes = [_callback_type]
        lib.espeak_SetSynthCallback.restype = None
        lib.espeak_Synth.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_int,
                                   ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_uint), ctypes.c_void_p]
        lib.espeak_Synth.restype = ctypes.c_int
        # Synchronous retrieval mode produces PCM via callback, never host playback.
        rate = lib.espeak_Initialize(2, 0, espeakng_loader.get_data_path().encode('utf-8'), 0x8000)
        if rate <= 0:
            raise HTTPException(status_code=503, detail='Offline speech data could not be initialized.')
        _runtime = (lib, rate)
    return _runtime


def synthesize(text, language):
    if not text.strip() or '\x00' in text:
        raise HTTPException(status_code=422, detail='Enter text to read aloud, without null characters.')
    if not _lock.acquire(blocking=False):
        raise HTTPException(status_code=429, detail='Speech is busy. Please try again shortly.')
    try:
        lib, rate = get_runtime()
        if lib.espeak_SetVoiceByName(language.encode('ascii')) != 0:
            raise HTTPException(status_code=503, detail='The requested offline voice is unavailable.')
        lib.espeak_SetParameter(1, 145 if language == 'si' else 160, 0)
        chunks, samples = [], 0
        exceeded = False
        @_callback_type
        def callback(audio, count, events):
            nonlocal samples, exceeded
            if audio and count > 0:
                samples += count
                if samples > rate * MAX_SECONDS:
                    exceeded = True
                    return 1
                chunks.append(ctypes.string_at(audio, count * 2))
            return 0
        # Keep a strong callback reference for the entire synchronous native call.
        lib.espeak_SetSynthCallback(callback)
        payload = ctypes.create_string_buffer(text.encode('utf-8'))
        status = lib.espeak_Synth(payload, len(payload), 0, 1, 0, 1 | 0x1000, None, None)
        if exceeded:
            raise HTTPException(status_code=422, detail='Speech is too long. Read a shorter section.')
        if status != 0 or not chunks:
            raise HTTPException(status_code=503, detail='Offline speech could not generate audio.')
        output = BytesIO()
        with wave.open(output, 'wb') as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(rate)
            stream.writeframes(b''.join(chunks))
        return output.getvalue()
    finally:
        _lock.release()


@router.get('/tts-info')
def tts_info():
    return {'engine': 'espeak-ng', 'installed': importlib.util.find_spec('espeakng_loader') is not None,
            'languages': ['si', 'en', 'ta'], 'processing': 'application_server_offline',
            'voice_style': 'synthetic', 'audio_storage': 'not_saved', 'max_characters': 600}


@router.post('/synthesize')
async def synthesize_speech(request: SynthesisRequest):
    from starlette.concurrency import run_in_threadpool
    try:
        data = await run_in_threadpool(synthesize, request.text, request.language)
    except HTTPException:
        raise
    except Exception as error:
        logger.exception('Offline speech failed')
        raise HTTPException(status_code=503, detail='Offline voice is unavailable. Text answers remain available.') from error
    return Response(content=data, media_type='audio/wav', headers={
        'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'X-Speech-Engine': 'espeak-ng'})
