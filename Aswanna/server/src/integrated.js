// Portable local launcher. Real user accounts and persistent records; no seed data.
import { randomBytes } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import mongoose from 'mongoose';
import { MongoMemoryServer } from 'mongodb-memory-server';
import app from './app.js';
import { User } from './models/User.js';
import { register } from './services/authService.js';

const root = process.env.ASWANNA_ROOT;
const runtime = process.env.ASWANNA_RUNTIME;
if (!root || !runtime) throw new Error('Use the main project integration launcher.');
let database;
let server;

async function configureLocalCallOfficer() {
  if (process.env.CALL_ROUTING_OFFICER_ID || process.env.ASWANNA_MONGODB_URI || process.env.NODE_ENV === 'production') return;
  const credentials = path.join(runtime, 'call-officer.json');
  if (!fs.existsSync(credentials)) {
    if (process.env.ASWANNA_LOCAL_CALL_OFFICER !== 'on') return;
    fs.writeFileSync(credentials, JSON.stringify({
      email: 'call-test-officer@example.test', password: randomBytes(18).toString('hex'),
    }, null, 2), { flag: 'wx', mode: 0o600 });
  }
  const { email, password } = JSON.parse(fs.readFileSync(credentials, 'utf8'));
  if (email !== 'call-test-officer@example.test' || !/^[a-f\d]{36}$/.test(password ?? '')) {
    throw new Error('The local call officer credential file is invalid.');
  }
  const existing = await User.findOne({ email }).lean();
  if (existing && (existing.role !== 'officer' || existing.deletedAt)) {
    console.warn('The local call officer account is unavailable. Call routing will use the assistant.');
    return;
  }
  const officer = existing ?? (await register({ name: 'Local Call Test Officer', email, password, role: 'officer' })).user;
  process.env.CALL_ROUTING_OFFICER_ID = String(officer._id);
  if (!process.env.CALL_ROUTING_TOKEN) {
    const tokenFile = path.join(runtime, 'call-routing-token');
    if (!fs.existsSync(tokenFile)) fs.writeFileSync(tokenFile, randomBytes(32).toString('hex'), { flag: 'wx', mode: 0o600 });
    process.env.CALL_ROUTING_TOKEN = fs.readFileSync(tokenFile, 'utf8').trim();
  }
}

try {
  if (process.env.ASWANNA_MONGODB_URI) {
    await mongoose.connect(process.env.ASWANNA_MONGODB_URI, { serverSelectionTimeoutMS: 5000 });
  } else {
    const dbPath = path.join(runtime, 'database');
    fs.mkdirSync(dbPath, { recursive: true });
    database = await MongoMemoryServer.create({
      binary: { version: '7.0.14', downloadDir: path.join(root, '.mongo-cache') },
      instance: { dbPath, storageEngine: 'wiredTiger' },
    });
    await mongoose.connect(database.getUri('aswanna'));
  }
  try {
    await configureLocalCallOfficer();
  } catch {
    console.warn('The local call officer could not be configured. Check the call officer settings.');
  }
  server = app.listen(Number(process.env.PORT), '127.0.0.1', () => console.log('Aswanna farm records ready.'));
} catch (error) {
  console.error('Aswanna startup failed:', error.message);
  process.exitCode = 1;
  await mongoose.disconnect();
  if (database) await database.stop({ doCleanup: false });
}
async function shutdown() {
  if (server) await new Promise(resolve => server.close(resolve));
  await mongoose.disconnect();
  if (database) await database.stop({ doCleanup: false });
  process.exit();
}
process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
if (process.env.ASWANNA_PARENT_PID) {
  setInterval(() => {
    try { process.kill(Number(process.env.ASWANNA_PARENT_PID), 0); }
    catch { void shutdown(); }
  }, 2000).unref();
}
