const express = require('express');
const cors = require('cors');
const env = require('./config/env');
const so2Routes = require('./routes/so2.routes');
const errorHandler = require('./middleware/errorHandler');

const app = express();

// CORS setup: allow CLIENT_ORIGIN, plus flexible local origins if specified
const allowedOrigins = [env.CLIENT_ORIGIN, 'http://localhost:5173', 'http://127.0.0.1:5173'].filter(Boolean);
app.use(cors({
  origin: function (origin, callback) {
    if (!origin || allowedOrigins.includes(origin) || allowedOrigins.includes('*')) {
      callback(null, true);
    } else {
      callback(new Error(`CORS blocked for origin: ${origin}`));
    }
  },
  methods: ['GET', 'POST', 'OPTIONS'],
  credentials: true,
}));

app.use(express.json());

// Routes
app.use('/api', so2Routes);

// Root health check for the proxy itself
app.get('/', (req, res) => {
  res.json({
    service: 'SO2 Agricultural MERN Express Proxy',
    status: 'ok',
    upstream: env.FASTAPI_URL,
  });
});

// Centralized error handler
app.use(errorHandler);

const { spawn, execSync } = require('child_process');
const http = require('http');
const path = require('path');
const fs = require('fs');

let fastApiProcess = null;

function checkFastApiHealth(url) {
  return new Promise((resolve) => {
    try {
      const u = new URL(url);
      const req = http.get({
        hostname: u.hostname,
        port: u.port || 80,
        path: '/docs',
        timeout: 1000,
      }, (res) => {
        resolve(res.statusCode < 500);
      });
      req.on('error', () => resolve(false));
      req.on('timeout', () => { req.destroy(); resolve(false); });
    } catch (_) {
      resolve(false);
    }
  });
}

function stopFastApi() {
  if (fastApiProcess && !fastApiProcess.killed) {
    try {
      if (process.platform === 'win32' && fastApiProcess.pid) {
        execSync(`taskkill /pid ${fastApiProcess.pid} /T /F`, { stdio: 'ignore' });
      } else {
        fastApiProcess.kill('SIGTERM');
      }
    } catch (_) {}
    fastApiProcess = null;
  }
}

async function ensureFastApiRunning() {
  const isRunning = await checkFastApiHealth(env.FASTAPI_URL);
  if (isRunning) {
    console.log(`[SO2 Express Backend] Upstream FastAPI is already active at: ${env.FASTAPI_URL}`);
    return;
  }

  console.log(`[SO2 Express Backend] Upstream FastAPI not detected at ${env.FASTAPI_URL}. Auto-starting Python service...`);
  const rootDir = path.resolve(__dirname, '../..');
  const venvPythonWin = path.join(rootDir, '.venv', 'Scripts', 'python.exe');
  const venvPythonPosix = path.join(rootDir, '.venv', 'bin', 'python');

  let pythonBin = 'python';
  if (fs.existsSync(venvPythonWin)) {
    pythonBin = venvPythonWin;
  } else if (fs.existsSync(venvPythonPosix)) {
    pythonBin = venvPythonPosix;
  }

  const u = new URL(env.FASTAPI_URL);
  const port = u.port || '8000';
  const host = u.hostname || '127.0.0.1';

  fastApiProcess = spawn(pythonBin, ['-m', 'uvicorn', 'app:app', '--port', port, '--host', host], {
    cwd: rootDir,
    stdio: 'inherit',
    windowsHide: true,
  });

  fastApiProcess.on('error', (err) => {
    console.error(`[SO2 Express Backend] Could not auto-start FastAPI: ${err.message}`);
  });

  fastApiProcess.on('exit', (code) => {
    if (code !== 0 && code !== null) {
      console.warn(`[SO2 Express Backend] Upstream FastAPI exited with code ${code}`);
    }
  });

  process.on('SIGINT', () => {
    stopFastApi();
    process.exit(0);
  });
  process.on('SIGTERM', () => {
    stopFastApi();
    process.exit(0);
  });
  process.on('exit', () => {
    stopFastApi();
  });
}

// Start server if not running inside test environment
if (process.env.NODE_ENV !== 'test') {
  app.listen(env.PORT, async () => {
    console.log(`[SO2 Express Backend] Running on http://127.0.0.1:${env.PORT}`);
    console.log(`[SO2 Express Backend] Forwarding to FastAPI at: ${env.FASTAPI_URL}`);
    await ensureFastApiRunning();
  });
}

module.exports = app;

