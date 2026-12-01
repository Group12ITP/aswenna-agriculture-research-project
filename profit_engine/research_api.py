"""Same-origin bridge to the imported input/disease models in a private worker.

The worker has its own module namespace and working directory, so its pricing,
training helpers and pickle classes cannot replace the main project's engines.
No Express server, second browser frontend or hard-coded developer address needed.
"""
import asyncio
import atexit
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx
from fastapi import APIRouter, HTTPException, Request
from starlette.responses import Response

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {
    'health': 'GET', 'metadata': 'GET', 'models': 'GET', 'tiers': 'GET',
    'wage-history': 'GET', 'explainability': 'GET',
    'simulate': 'POST', 'price-simulation': 'POST', 'predict-requirements': 'POST',
    'disease/predict': 'POST',
}
MAX_BODY = 6 * 1024 * 1024  # A 5 MB image plus multipart boundaries.
router = APIRouter(prefix='/api/research', tags=['Input planning & leaf checks'])


class ResearchWorker:
    def __init__(self):
        self.process = None
        self.url = None
        self.ready = False
        self.lock = asyncio.Lock()

    async def ensure(self):
        async with self.lock:
            if self.process and self.process.poll() is None and self.ready:
                return self.url
            if not (ROOT / 'research model' / 'app.py').is_file():
                raise HTTPException(503, 'The research model folder is missing.')
            if not self.process or self.process.poll() is not None:
                self.ready = False
                with socket.socket() as sock:
                    sock.bind(('127.0.0.1', 0))
                    port = sock.getsockname()[1]
                self.url = f'http://127.0.0.1:{port}'
                logs = ROOT / '.runtime' / 'research'
                logs.mkdir(parents=True, exist_ok=True)
                environment = os.environ.copy()
                environment.setdefault('OMP_NUM_THREADS', '2')
                with (logs / 'worker.log').open('ab') as output:
                    self.process = subprocess.Popen(
                        [sys.executable, str(ROOT / 'scripts/run_research_worker.py'), '--port', str(port), '--parent-pid', str(os.getpid())],
                        cwd=str(ROOT), env=environment, stdout=output, stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                    )
            deadline = time.monotonic() + 90
            async with httpx.AsyncClient(timeout=2, trust_env=False) as client:
                while time.monotonic() < deadline:
                    if self.process.poll() is not None:
                        raise HTTPException(503, 'The input planning service could not start. See .runtime/research/worker.log.')
                    try:
                        response = await client.get(self.url + '/health')
                        if response.status_code == 200:
                            self.ready = True
                            return self.url
                    except httpx.RequestError:
                        pass
                    await asyncio.sleep(.25)
            raise HTTPException(503, 'The research models are still loading. Please retry shortly.')

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)
        self.ready = False


worker = ResearchWorker()
atexit.register(worker.stop)


@router.api_route('/{endpoint:path}', methods=['GET', 'POST'])
async def research_request(endpoint: str, request: Request):
    if endpoint not in ALLOWED:
        raise HTTPException(404, 'Unknown research endpoint.')
    if ALLOWED[endpoint] != request.method:
        raise HTTPException(405, 'Method not allowed.')
    chunks, length = [], 0
    async for chunk in request.stream():
        length += len(chunk)
        if length > MAX_BODY:
            raise HTTPException(413, 'Upload exceeds the 5 MB image limit.')
        chunks.append(chunk)
    url = await worker.ensure()
    try:
        async with httpx.AsyncClient(timeout=120, trust_env=False) as client:
            upstream = await client.request(
                request.method, url + '/' + endpoint,
                params=request.query_params,
                content=b''.join(chunks),
                headers={'content-type': request.headers.get('content-type', 'application/json')},
            )
        return Response(upstream.content, status_code=upstream.status_code,
                        headers={'content-type': upstream.headers.get('content-type', 'application/json'),
                                 'cache-control': 'no-store'})
    except httpx.TimeoutException:
        raise HTTPException(504, 'The research calculation timed out. Please retry.')
    except httpx.RequestError:
        worker.ready = False
        raise HTTPException(503, 'The research service is unavailable. Please retry.')
