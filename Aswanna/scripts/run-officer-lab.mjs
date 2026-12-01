import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { MongoMemoryServer } from 'mongodb-memory-server';
import mongoose from 'mongoose';
import { createServer } from 'vite';

const root = fileURLToPath(new URL('../', import.meta.url));
const clientRoot = path.join(root, 'client');
const runtime = path.resolve(root, '../.runtime/officer-lab');
const credentialsPath = path.join(runtime, 'credentials.json');
const apiPort = 8730;
const clientPort = 8731;

const secret = () => randomBytes(32).toString('hex');

async function credentials() {
  try {
    return JSON.parse(await readFile(credentialsPath, 'utf8'));
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  const fixture = {
    email: 'officer-lab@example.test', password: randomBytes(18).toString('hex'),
    routingToken: secret(), jwtSecret: secret(),
  };
  await writeFile(credentialsPath, JSON.stringify(fixture, null, 2), { flag: 'wx', mode: 0o600 });
  return fixture;
}

let database;
let server;
let client;

async function stop() {
  if (client) await client.close();
  if (server?.listening) await new Promise(resolve => server.close(resolve));
  await mongoose.disconnect();
  if (database) await database.stop({ doCleanup: false });
}

try {
  const dbPath = path.join(runtime, 'database');
  await mkdir(dbPath, { recursive: true });
  const account = await credentials();

  // Keep the local officer demonstration independent of the main application environment.
  Object.assign(process.env, {
    NODE_ENV: 'development', JWT_SECRET: account.jwtSecret,
    CALL_ROUTING_TOKEN: account.routingToken, ASWANNA_DIRECT_ACCESS: 'off',
    VOICE_DATASET_COLLECTION: 'off', VOICE_CAPTURE: 'off', FORECAST_MODE: 'off', BILL_SCAN: 'off',
    VITE_VOICE_DATASET_COLLECTION: 'off', VITE_VOICE_CAPTURE: 'off',
    BACKEND_URL: `http://127.0.0.1:${apiPort}`,
  });

  database = await MongoMemoryServer.create({
    binary: { version: '7.0.14', downloadDir: path.join(root, '.mongo-cache') },
    instance: { dbPath, storageEngine: 'wiredTiger' },
  });
  const uri = database.getUri('aswanna_officer_lab');
  process.env.MONGODB_URI = uri;
  await mongoose.connect(uri);

  const { User } = await import('../server/src/models/User.js');
  const { register } = await import('../server/src/services/authService.js');
  let officer = await User.findOne({ email: account.email }).lean();
  if (!officer) {
    ({ user: officer } = await register({ name: 'Officer Lab', role: 'officer', email: account.email, password: account.password }));
  }
  if (officer.role !== 'officer' || officer.deletedAt) throw new Error('The local officer account is unavailable.');
  process.env.CALL_ROUTING_OFFICER_ID = String(officer._id);

  const { default: app } = await import('../server/src/app.js');
  server = app.listen(apiPort, '127.0.0.1');
  await once(server, 'listening');
  process.chdir(clientRoot);
  client = await createServer({
    root: clientRoot,
    configFile: path.join(clientRoot, 'vite.config.js'),
    cacheDir: path.join(runtime, 'vite-cache'),
    server: { host: '127.0.0.1', port: clientPort, strictPort: true },
  });
  await client.listen();
  console.log(`Officer lab ready at http://127.0.0.1:${clientPort}/call-availability`);
  console.log(`Local sign-in details are in ${credentialsPath}`);
  const shutdown = async () => {
    await stop();
    process.exit(0);
  };
  process.once('SIGINT', shutdown);
  process.once('SIGTERM', shutdown);
} catch (error) {
  console.error('Officer lab startup failed:', error.message);
  await stop();
  process.exitCode = 1;
}
