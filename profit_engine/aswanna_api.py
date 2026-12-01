"""Same-origin bridge to Aswanna's authenticated ledger and receipt service."""
import asyncio
import atexit
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
import httpx
from fastapi import APIRouter, HTTPException, Request
from starlette.responses import Response

ROOT = Path(__file__).resolve().parents[1]
router = APIRouter(tags=['Aswanna farm records'])

def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]

class AswannaServices:
    def __init__(self):
        self.processes = []
        self.url = None
        self.ready = False
        self.lock = asyncio.Lock()

    async def ensure(self):
        async with self.lock:
            if self.ready and self.processes and self.processes[-1].poll() is None:
                return self.url
            node = shutil.which('node')
            if not node or not (ROOT / 'Aswanna/node_modules/express').exists():
                raise HTTPException(503, 'Install dependencies with npm install in Aswanna.')
            self.stop()
            runtime = ROOT / '.runtime/aswanna'
            runtime.mkdir(parents=True, exist_ok=True)
            secret_file = runtime / 'session-secret'
            if not secret_file.exists():
                secret_file.write_text(secrets.token_urlsafe(48), encoding='utf-8')
                secret_file.chmod(0o600)
            node_port, bill_port, model_port = free_port(), free_port(), free_port()
            env = os.environ.copy()
            env.update({
                'PORT': str(node_port), 'ASWANNA_ROOT': str(ROOT / 'Aswanna'),
                'ASWANNA_RUNTIME': str(runtime), 'BILL_SCAN': 'on',
                'BILL_INTERNAL_TOKEN': secrets.token_urlsafe(48),
                'BILL_SERVICE_URL': f'http://127.0.0.1:{bill_port}',
                'SO1_MODE': 'real', 'SO1_BASE_URL': f'http://127.0.0.1:{model_port}',
                'SO1_TIMEOUT_MS': '15000',
                'ASWANNA_PARENT_PID': str(os.getpid()),
                'ASWANNA_DIRECT_ACCESS': 'on',
                'JWT_SECRET': os.environ.get('ASWANNA_JWT_SECRET') or secret_file.read_text().strip(),
            })
            flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            with (runtime / 'cost-baseline.log').open('ab') as log:
                self.processes.append(subprocess.Popen([sys.executable, str(ROOT / 'scripts/run_aswanna_service.py'), '--service', 'model', '--port', str(model_port), '--parent-pid', str(os.getpid())],
                    cwd=str(ROOT / 'Aswanna/so1-service'), env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags))
            with (runtime / 'bill-service.log').open('ab') as log:
                self.processes.append(subprocess.Popen([sys.executable, str(ROOT / 'scripts/run_aswanna_service.py'), '--service', 'bill', '--port', str(bill_port), '--parent-pid', str(os.getpid())],
                    cwd=str(ROOT / 'Aswanna/bill-service'), env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags))
            with (runtime / 'server.log').open('ab') as log:
                server = subprocess.Popen([node, 'src/integrated.js'], cwd=str(ROOT / 'Aswanna/server'), env=env,
                    stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
                self.processes.append(server)
            self.url = f'http://127.0.0.1:{node_port}'
            deadline = time.monotonic() + 45
            async with httpx.AsyncClient(timeout=2, trust_env=False) as client:
                while time.monotonic() < deadline:
                    if server.poll() is not None:
                        raise HTTPException(503, 'Aswanna could not start. Check .runtime/aswanna/server.log.')
                    try:
                        response = await client.get(self.url + '/api/integration-health')
                        if response.is_success and response.json().get('service') == 'Aswanna':
                            self.ready = True
                            return self.url
                    except (httpx.RequestError, ValueError):
                        pass
                    await asyncio.sleep(.3)
            raise HTTPException(503, 'Farm records are still starting. Retry shortly.')

    def stop(self):
        for process in reversed(self.processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)
        self.processes = []
        self.ready = False

services = AswannaServices()
atexit.register(services.stop)

async def forward(path, request):
    if '..' in path.split('/') or '\\' in path:
        raise HTTPException(400, 'Invalid path.')
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > 16 * 1024 * 1024:
            raise HTTPException(413, 'Upload exceeds the 16 MB request limit.')
        chunks.append(chunk)
    url = await services.ensure()
    headers = {name: request.headers[name] for name in ['authorization', 'content-type', 'accept'] if name in request.headers}
    try:
        async with httpx.AsyncClient(timeout=65, trust_env=False) as client:
            response = await client.request(request.method, url + path, params=request.query_params,
                headers=headers, content=b''.join(chunks))
        return Response(response.content, status_code=response.status_code, headers={
            'content-type': response.headers.get('content-type', 'application/json'),
            'cache-control': 'no-store', 'x-content-type-options': 'nosniff',
        })
    except httpx.TimeoutException:
        raise HTTPException(504, 'Farm records request timed out. Please retry.')
    except httpx.RequestError:
        services.ready = False
        raise HTTPException(503, 'Farm records service is unavailable. Please retry.')

@router.api_route('/api/aswanna/{endpoint:path}', methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
async def api_request(endpoint: str, request: Request):
    return await forward('/api/' + endpoint, request)

@router.api_route('/aswanna/{path:path}', methods=['GET', 'HEAD'])
async def client_request(path: str, request: Request):
    if not (ROOT / 'Aswanna/client/dist/index.html').is_file():
        raise HTTPException(503, 'Build the client with npm run build:integrated in Aswanna.')
    return await forward('/' + path, request)
