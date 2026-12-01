"""Local in-memory inference for the Dialog/UoM SinhalaVITS F1 model."""
import os
import sys
from contextlib import asynccontextmanager
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

inference_lock = Lock()


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=350)


@lru_cache(maxsize=1)
def runtime():
    location = Path(os.environ['CALL_SINHALAVITS_DIR']).resolve()
    checkpoint = location / 'Nipunika_210000.pth'
    config = location / 'Nipunika_config.json'
    if not all((location / file).is_file() for file in ('romanizer.py', checkpoint.name, config.name)):
        raise RuntimeError('The SinhalaVITS F1 model files are missing')
    from TTS.utils.synthesizer import Synthesizer
    sys.path.insert(0, str(location))
    try:
        from romanizer import sinhala_to_roman
    finally:
        sys.path.pop(0)
    return Synthesizer(tts_checkpoint=str(checkpoint), tts_config_path=str(config),
                       use_cuda=os.getenv('CALL_TTS_CUDA') == '1'), sinhala_to_roman


@asynccontextmanager
async def lifespan(_app):
    await run_in_threadpool(runtime)
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get('/ready')
def ready():
    return {'ready': True}


@app.post('/tts')
def tts(request: SpeechRequest):
    text = request.text.strip()
    if '\x00' in text or not any('\u0d80' <= char <= '\u0dff' for char in text):
        raise HTTPException(422, 'A Sinhala phrase is required')
    with inference_lock:
        try:
            synthesizer, romanize = runtime()
            output = BytesIO()
            synthesizer.save_wav(synthesizer.tts(romanize(text)), output)
        except Exception as error:
            raise HTTPException(503, 'SinhalaVITS synthesis is unavailable') from error
    return Response(output.getvalue(), media_type='audio/wav', headers={'Cache-Control': 'no-store'})
