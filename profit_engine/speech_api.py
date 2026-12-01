"""Local Sinhala/English ASR. No hosted inference or audio persistence."""
from io import BytesIO
import logging
import os
import re
import sys
import time
from pathlib import Path
from threading import Lock
from typing import Literal

import numpy as np
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix='/api/speech', tags=['Speech'])
logger = logging.getLogger(__name__)
MODEL_PATH = Path(os.getenv('ASR_MODEL_PATH', str(Path(__file__).resolve().parents[1] / '.runtime' / 'whisper-large-v3-turbo')))
SINHALA_MODEL_PATH = Path(os.getenv('ASR_SINHALA_MODEL_PATH', str(Path(__file__).resolve().parents[1] / '.runtime' / 'whisper-small-sinhala')))
MAX_BYTES = 10 * 1024 * 1024
MAX_SECONDS = 60
_models = {}
_model_lock = Lock()
_transcription_lock = Lock()
_dll_handles = []
_gpu_disabled = False


def runtime_options():
    """Use optional local GPU libraries without changing system configuration."""
    requested = os.getenv('ASR_DEVICE', 'auto')
    if os.name == 'nt' and not _dll_handles:
        root = Path(sys.prefix) / 'Lib/site-packages/nvidia'
        folders = [p for p in root.glob('*/bin') if p.is_dir()]
        for folder in folders: _dll_handles.append(os.add_dll_directory(str(folder)))
        if folders: os.environ['PATH'] = os.pathsep.join(str(p) for p in folders) + os.pathsep + os.environ.get('PATH', '')
    device = 'cpu'
    if requested != 'cpu' and not _gpu_disabled:
        import ctranslate2
        libraries = os.name != 'nt' or any((Path(sys.prefix) / 'Lib/site-packages/nvidia').glob('*/bin/cublas64_12.dll'))
        if libraries and ctranslate2.get_cuda_device_count() > 0: device = 'cuda'
    return device, os.getenv('ASR_COMPUTE_TYPE', 'int8_float16' if device == 'cuda' else 'int8')
SUPPORTED_TYPES = {'audio/webm', 'audio/ogg', 'audio/wav', 'audio/x-wav', 'audio/mp4', 'audio/mpeg', 'audio/flac', 'audio/x-flac', 'application/octet-stream'}


def model_path(language):
    return SINHALA_MODEL_PATH if language == 'si' else MODEL_PATH


def get_model_for_device(language, device, compute_type):
    path = model_path(language)
    key = (str(path), device, compute_type)
    with _model_lock:
        if key not in _models:
            if not (path / 'model.bin').is_file():
                raise HTTPException(status_code=503, detail='Local speech model is not installed. Run the voice setup described in VOICE_INPUT.md.')
            try:
                from faster_whisper import WhisperModel
                # Keep one language model resident on small GPUs.
                if device == 'cuda': _models.clear()
                _models[key] = WhisperModel(str(path), device=device,
                                      compute_type=compute_type,
                                      cpu_threads=int(os.getenv('ASR_CPU_THREADS', '4')),
                                      local_files_only=True)
            except ImportError as exc:
                raise HTTPException(status_code=503, detail='Speech dependencies are not installed. Use the voice Python environment.') from exc
        return _models[key]


def get_model(language='en'):
    global _gpu_disabled
    device, compute = runtime_options()
    try:
        return get_model_for_device(language, device, compute)
    except RuntimeError:
        if device != 'cuda': raise
        _gpu_disabled = True
        logger.warning('GPU model loading failed; using CPU speech runtime.')
        return get_model_for_device(language, 'cpu', 'int8')


def decode_recording(payload):
    """Stop decoding once the duration limit is exceeded, even for compressed audio."""
    import av
    resampler = av.AudioResampler(format='fltp', layout='mono', rate=16000)
    chunks = []
    sample_count = 0
    try:
        with av.open(BytesIO(payload), mode='r') as container:
            for frame in container.decode(audio=0):
                frame.pts = None
                for output in resampler.resample(frame):
                    sample_count += output.samples
                    if sample_count > MAX_SECONDS * 16000:
                        raise HTTPException(status_code=422, detail=f'Audio exceeds {MAX_SECONDS} seconds.')
                    chunks.append(output.to_ndarray().reshape(-1))
            for output in resampler.resample(None):
                sample_count += output.samples
                if sample_count > MAX_SECONDS * 16000:
                    raise HTTPException(status_code=422, detail=f'Audio exceeds {MAX_SECONDS} seconds.')
                chunks.append(output.to_ndarray().reshape(-1))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail='Audio could not be decoded. Record again or upload a supported audio file.') from exc
    return np.concatenate(chunks).astype(np.float32) if chunks else np.array([], dtype=np.float32)


def transcribe_audio(payload, language, *, phone=False, hotwords=None):
    global _gpu_disabled
    started = time.perf_counter()
    waveform = decode_recording(payload)
    decoded = time.perf_counter()
    duration = len(waveform) / 16000
    if duration < 1 or duration > MAX_SECONDS:
        raise HTTPException(status_code=422, detail=f'Record between 1 and {MAX_SECONDS} seconds of speech.')
    if not np.isfinite(waveform).all():
        raise HTTPException(status_code=422, detail='The recording contains invalid audio samples.')
    if not _transcription_lock.acquire(blocking=False):
        raise HTTPException(status_code=429, detail='Speech recognition is busy. Please retry shortly.')
    try:
        model = get_model(language)
        loaded = time.perf_counter()
        device = getattr(getattr(model, 'model', None), 'device', 'cpu')
        options = dict(language=language, task='transcribe', beam_size=5, vad_filter=True, condition_on_previous_text=False)
        if phone:
            # The phone gateway already captures a voiced turn. A second voice filter
            # can drop short replies such as a crop name, a number, or yes/no.
            options.update(vad_filter=False, hotwords=hotwords, temperature=0, no_repeat_ngram_size=3)
        try:
            segments, info = model.transcribe(waveform, **options)
            text = ' '.join(segment.text.strip() for segment in segments).strip()
        except RuntimeError:
            if device != 'cuda': raise
            logger.warning('GPU speech runtime failed; retrying this recording on CPU.')
            _gpu_disabled = True
            model = get_model_for_device(language, 'cpu', 'int8')
            device = 'cpu'
            segments, info = model.transcribe(waveform, **options)
            text = ' '.join(segment.text.strip() for segment in segments).strip()
        if not text:
            raise HTTPException(status_code=422, detail='No speech was detected. Record again in a quieter place.')
        numeric_reply = phone and re.fullmatch(r'(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)[.!?]?', text)
        if language == 'si' and not numeric_reply and not any('\u0d80' <= character <= '\u0dff' for character in text):
            raise HTTPException(status_code=422, detail='The recording could not be transcribed reliably in Sinhala. Please retry or type your question.')
        return {'text': text, 'language': language, 'duration_seconds': round(duration, 2),
                'model': model_path(language).name, 'engine': 'faster-whisper', 'review_required': True,
                'device': device, 'timings_seconds': {'decode': round(decoded-started, 3),
                'model_load': round(loaded-decoded, 3), 'recognition': round(time.perf_counter()-loaded, 3),
                'total': round(time.perf_counter()-started, 3)}}
    finally:
        _transcription_lock.release()


@router.get('/info')
def speech_info():
    import importlib.util
    return {'engine': 'faster-whisper', 'languages': ['si', 'en'], 'model': MODEL_PATH.name,
            'model_installed': (MODEL_PATH / 'model.bin').is_file(),
            'models': {language: {'name': model_path(language).name, 'installed': (model_path(language) / 'model.bin').is_file()} for language in ['si', 'en']},
            'dependencies_installed': importlib.util.find_spec('faster_whisper') is not None,
            'max_seconds': MAX_SECONDS, 'max_bytes': MAX_BYTES,
            'audio_storage': 'not_saved', 'processing': 'application_server'}


@router.post('/warmup')
async def warmup(language: Literal['si', 'en'] = 'si'):
    from starlette.concurrency import run_in_threadpool
    try:
        def prepare():
            if not _transcription_lock.acquire(blocking=False): return 'busy'
            try:
                get_model(language)
                return 'ready'
            finally: _transcription_lock.release()
        status = await run_in_threadpool(prepare)
        return {'status': status, 'language': language}
    except HTTPException: raise
    except Exception as error:
        raise HTTPException(status_code=503, detail='Voice preparation is unavailable. You can still type.') from error


@router.post('/transcribe')
async def transcribe(request: Request, language: Literal['si', 'en'] = 'si'):
    content_type = request.headers.get('content-type', '').split(';')[0].lower()
    if content_type not in SUPPORTED_TYPES:
        raise HTTPException(status_code=415, detail='Use a WebM, Ogg, WAV, MP4, MP3, or FLAC audio recording.')
    payload = bytearray()
    async for chunk in request.stream():
        payload.extend(chunk)
        if len(payload) > MAX_BYTES:
            raise HTTPException(status_code=413, detail='Audio exceeds the 10 MB limit.')
    if not payload:
        raise HTTPException(status_code=422, detail='The recording is empty.')
    # Run decoding and transcription off the async request loop.
    from starlette.concurrency import run_in_threadpool
    try:
        return await run_in_threadpool(transcribe_audio, bytes(payload), language)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception('Local transcription failed')
        raise HTTPException(status_code=503, detail='Local transcription is unavailable. You can still type your question.') from exc
