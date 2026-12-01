import { randomUUID } from 'node:crypto';
import jwt from 'jsonwebtoken';
import request from 'supertest';
import app from '../src/app.js';
import { ENV } from '../src/config/env.js';
import { User } from '../src/models/User.js';
import { callRoute } from '../src/routes/callAvailability.js';

const mon = { day: 'Mon', start: '08:30', end: '16:00' };
const self = '/api/call-availability/self';
const route = '/api/call-availability/route';

async function account(role) {
  const user = await User.create({ name: 'Test User', email: `${randomUUID()}@example.test`, role, passwordHash: 'unused' });
  const token = jwt.sign({ sub: user.id }, ENV.JWT_SECRET);
  return { id: user.id, authorization: `Bearer ${token}` };
}

test('routes on Sri Lanka time and resumes at override expiry', () => {
  const at = new Date('2026-11-23T03:00:00Z');
  const config = { hours: [mon], unavailableUntil: null };
  expect(callRoute(config, at)).toBe('officer');
  expect(callRoute(config, new Date('2026-11-23T10:30:00Z'))).toBe('agent');
  expect(callRoute({ ...config, unavailableUntil: '2026-11-23T03:00:01Z' }, at)).toBe('agent');
  expect(callRoute({ ...config, unavailableUntil: at }, at)).toBe('officer');
});

test('public registration cannot provision a staff account', async () => {
  for (const role of ['officer', 'admin']) {
    await request(app).post('/api/auth/register').send({ name: 'Test', email: `${randomUUID()}@example.test`,
      password: 'test-password', role }).expect(422);
  }
});

test('officer sign-in issues a session only for an officer', async () => {
  const password = 'officer-test-password';
  const passwordHash = await User.hashPassword(password);
  for (const role of ['farmer', 'officer']) {
    const user = await User.create({ name: 'Test User', email: `${randomUUID()}@example.test`, role, passwordHash });
    const result = await request(app).post('/api/auth/officer-login').send({ email: user.email, password })
      .expect(role === 'officer' ? 200 : 403);
    if (role === 'officer') {
      await request(app).get(self).set('Authorization', `Bearer ${result.body.token}`).expect(200);
    } else {
      expect(result.body.token).toBeUndefined();
    }
  }
});

test('officer revisions are private, idempotent and protected from concurrent writes', async () => {
  const officer = await account('officer');
  const farmer = await account('farmer');
  const otherOfficer = await account('officer');
  const put = body => request(app).put(self).set('Authorization', officer.authorization).send(body);
  await request(app).get(self).set('Authorization', farmer.authorization).expect(403);
  const original = { hours: [mon], revision: 0, unavailableUntil: null, clientRequestId: randomUUID() };
  const attempts = [original, { ...original, clientRequestId: randomUUID() }];
  const choices = await Promise.all(attempts.map(put));
  expect(choices.map(result => result.status).sort()).toEqual([200, 409]);
  const winningRequest = attempts[choices.findIndex(result => result.status === 200)];
  await put(winningRequest).expect(200);
  const other = await request(app).get(self).set('Authorization', otherOfficer.authorization).expect(200);
  expect(other.body.hours).toEqual([]);
  await put({ ...original, revision: 1, clientRequestId: randomUUID(), hours: [{ ...mon, end: mon.start }] }).expect(422);
  await put({ ...original, revision: 1, clientRequestId: randomUUID(), unavailableUntil: new Date(Date.now() + 3600000).toISOString() }).expect(200);
  process.env.CALL_ROUTING_TOKEN = randomUUID();
  process.env.CALL_ROUTING_OFFICER_ID = officer.id;
  try {
    await request(app).get(route).set('Authorization', officer.authorization).expect(401);
    await request(app).get(route).set('Authorization', `Bearer ${process.env.CALL_ROUTING_TOKEN}`).expect(200, 'agent');
  } finally {
    delete process.env.CALL_ROUTING_TOKEN;
    delete process.env.CALL_ROUTING_OFFICER_ID;
  }
});
