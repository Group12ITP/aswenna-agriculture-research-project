import { timingSafeEqual } from 'node:crypto';
import { Router } from 'express';
import { z } from 'zod';
import { requireAuth, requireRole } from '../middleware/auth.js';
import { CallAvailability } from '../models/CallAvailability.js';
import { User } from '../models/User.js';
import { AppError, asyncHandler } from '../utils/errors.js';

const router = Router();
const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const time = z.string().regex(/^(?:[01]\d|2[0-3]):[0-5]\d$/);
const schedule = z.array(z.strictObject({ day: z.enum(DAYS), start: time, end: time }))
  .max(7).refine(hours => new Set(hours.map(item => item.day)).size === hours.length
    && hours.every(item => item.start < item.end), 'Use one period per day with the end after the start.');
const change = z.strictObject({
  hours: schedule,
  unavailableUntil: z.iso.datetime().nullable(),
  revision: z.number().int().nonnegative().max(Number.MAX_SAFE_INTEGER - 1),
  clientRequestId: z.uuid(),
});
const localTime = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Colombo', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
});

export function callRoute(availability, now = new Date()) {
  if (!availability || (availability.unavailableUntil && new Date(availability.unavailableUntil) > now)) return 'agent';
  const parts = Object.fromEntries(localTime.formatToParts(now).map(part => [part.type, part.value]));
  const clock = `${parts.hour}:${parts.minute}`;
  return availability.hours.some(period => period.day === parts.weekday && period.start <= clock && clock < period.end)
    ? 'officer' : 'agent';
}

const current = officerId => CallAvailability.findOne({ officerId }).sort({ revision: -1 }).lean();
const response = (doc) => ({
  revision: doc?.revision ?? 0,
  hours: doc?.hours ?? [],
  unavailableUntil: doc?.unavailableUntil ?? null,
  route: callRoute(doc),
});

router.get('/route', asyncHandler(async (req, res) => {
  const token = process.env.CALL_ROUTING_TOKEN;
  const officerId = process.env.CALL_ROUTING_OFFICER_ID;
  if (!token || !/^[a-f\d]{24}$/i.test(officerId ?? '')) throw new AppError('NOT_FOUND', 'Route not configured', 404);
  const expected = Buffer.from(`Bearer ${token}`);
  const supplied = Buffer.from(req.get('authorization') ?? '');
  if (expected.length !== supplied.length || !timingSafeEqual(expected, supplied)) {
    throw new AppError('UNAUTHORIZED', 'Routing credentials required', 401);
  }
  const officer = await User.exists({ _id: officerId, role: 'officer', deletedAt: null });
  res.set('Cache-Control', 'no-store').type('text').send(officer ? callRoute(await current(officerId)) : 'agent');
}));

router.use('/self', requireAuth, requireRole('officer'));
router.get('/self', asyncHandler(async (req, res) => {
  res.set('Cache-Control', 'no-store').json(response(await current(req.user._id)));
}));

router.put('/self', asyncHandler(async (req, res) => {
  const input = change.parse(req.body);
  const officerId = req.user._id;
  const hours = [...input.hours].sort((a, b) => DAYS.indexOf(a.day) - DAYS.indexOf(b.day));
  const unavailableUntil = input.unavailableUntil && new Date(input.unavailableUntil);
  const previous = await current(officerId);
  const scope = { officerId, clientRequestId: input.clientRequestId };
  const sameRequest = (doc) => doc.revision === input.revision + 1
    && (doc.unavailableUntil?.getTime() ?? null) === (unavailableUntil?.getTime() ?? null)
    && doc.hours.length === hours.length
    && doc.hours.every((period, index) => ['day', 'start', 'end'].every(key => period[key] === hours[index][key]));
  const conflict = () => new AppError('AVAILABILITY_CONFLICT', 'Reload availability and try again', 409);

  let saved = await CallAvailability.findOne(scope).lean();
  if (!saved) {
    if ((previous?.revision ?? 0) !== input.revision) throw conflict();
    await CallAvailability.init();
    try {
      saved = await CallAvailability.create({ ...scope, revision: input.revision + 1, hours, unavailableUntil });
    } catch (error) {
      if (error.code !== 11000) throw error;
      saved = await CallAvailability.findOne(scope).lean();
      if (!saved) throw conflict();
    }
  }
  if (!sameRequest(saved)) throw conflict();
  res.json(response(await current(officerId)));
}));

export default router;
