import request from 'supertest';
import app from '../src/app.js';
import { User } from '../src/models/User.js';
import { AuditLog } from '../src/models/AuditLog.js';

afterEach(() => { delete process.env.ASWANNA_DIRECT_ACCESS; });

test('workspace bootstrap is unavailable unless explicitly enabled', async () => {
  delete process.env.ASWANNA_DIRECT_ACCESS;
  expect((await request(app).post('/api/auth/workspace')).status).toBe(404);
  expect(await User.countDocuments()).toBe(0);
});

test('direct access opens record APIs without a login or registration form', async () => {
  process.env.ASWANNA_DIRECT_ACCESS = 'on';
  const response = await request(app).post('/api/auth/workspace');
  expect(response.status).toBe(200);
  expect(response.body.user.role).toBe('farmer');
  expect(response.body.user.passwordHash).toBeUndefined();
  const records = await request(app).get('/api/expenses').set('Authorization', `Bearer ${response.body.token}`);
  expect(records.status).toBe(200);
  expect(await AuditLog.countDocuments({ entity: 'User', action: 'create' })).toBe(1);
});

test('reloads and concurrent opens reuse one stable workspace owner', async () => {
  process.env.ASWANNA_DIRECT_ACCESS = 'on';
  const responses = await Promise.all([request(app).post('/api/auth/workspace'), request(app).post('/api/auth/workspace')]);
  expect(responses.map(result => result.status)).toEqual([200, 200]);
  const third = await request(app).post('/api/auth/workspace');
  expect(third.body.user._id).toBe(responses[0].body.user._id);
  expect(responses[1].body.user._id).toBe(responses[0].body.user._id);
  expect(await User.countDocuments()).toBe(1);
  expect(await AuditLog.countDocuments({ entity: 'User', action: 'create' })).toBe(1);
});

test('a workspace token does not take over existing users records or bypass normal API checks', async () => {
  process.env.ASWANNA_DIRECT_ACCESS = 'on';
  const existing = await request(app).post('/api/auth/register').send({ name: 'Test existing owner', email: 'existing@example.test', password: 'test-password' });
  const workspace = await request(app).post('/api/auth/workspace');
  expect(workspace.body.user._id).not.toBe(existing.body.user._id);
  expect((await request(app).get('/api/expenses')).status).toBe(401);
  expect((await request(app).post('/api/expenses').set('Authorization', `Bearer ${workspace.body.token}`).send({})).status).toBeGreaterThanOrEqual(400);
});
