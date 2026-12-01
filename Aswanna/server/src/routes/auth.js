import { Router } from 'express';
import * as authController from '../controllers/authController.js';
import { requireAuth } from '../middleware/auth.js';
import rateLimit from 'express-rate-limit';
import { ENV } from '../config/env.js';
import { openWorkspace } from '../services/authService.js';
import { asyncHandler } from '../utils/errors.js';

const authLimiter = rateLimit({
  windowMs: ENV.RATE_LIMIT_WINDOW_MS,
  max: ENV.RATE_LIMIT_MAX,
  message: { error: { code: 'TOO_MANY_REQUESTS', message: 'Too many requests, try later' } },
  standardHeaders: true,
  legacyHeaders: false,
  skip: () => process.env.NODE_ENV === 'test',
});

const router = Router();

router.post('/workspace', asyncHandler(async (_req, res) => {
  res.json(await openWorkspace());
}));

router.post('/register', authLimiter, authController.register);
router.post('/login', authLimiter, authController.login);
router.post('/officer-login', authLimiter, authController.officerLogin);
router.get('/me', requireAuth, authController.me);

export default router;
