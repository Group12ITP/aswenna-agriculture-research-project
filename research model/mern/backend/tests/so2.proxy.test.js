const request = require('supertest');
const app = require('../server');
const fastapiService = require('../services/fastapi.service');

jest.mock('../services/fastapi.service');

describe('SO2 Express Backend Proxy Tests', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('1. 200 Passthrough: Successfully proxies /api/simulate response from FastAPI', async () => {
    const mockSimulateResponse = {
      prediction: {
        model_used: 'tree',
        warnings: ['Year 2026 is beyond training data'],
      },
      applied_quantities: {
        seed_kg: { value: 27.9, source: 'ml_default' },
      },
      pricing: {
        inputs_expenditure_total_rs: 50041,
        expenditure_range_rs: { low: 34676, high: 66562 },
      },
    };

    fastapiService.simulate.mockResolvedValueOnce({
      status: 200,
      data: mockSimulateResponse,
    });

    const res = await request(app)
      .post('/api/simulate')
      .send({
        crop: 'Paddy',
        district: 'Kurunegala',
        season: 'Maha',
        area_acres: 0.5,
        year: 2026,
      });

    expect(res.status).toBe(200);
    expect(res.body.prediction.model_used).toBe('tree');
    expect(res.body.pricing.inputs_expenditure_total_rs).toBe(50041);
  });

  test('2. 422 Passthrough: Forward validation errors from FastAPI unchanged', async () => {
    const mockAxiosError = new Error('Request failed with status code 422');
    mockAxiosError.response = {
      status: 422,
      data: {
        detail: {
          error: "Unknown model 'invalid_model'",
          allowed: ['tree', 'dl', 'dl_quantile', 'ensemble'],
        },
      },
    };

    fastapiService.simulate.mockRejectedValueOnce(mockAxiosError);

    const res = await request(app)
      .post('/api/simulate')
      .send({
        crop: 'Paddy',
        model: 'invalid_model',
      });

    expect(res.status).toBe(422);
    expect(res.body.detail.error).toBe("Unknown model 'invalid_model'");
  });

  test('3. 502 Bad Gateway: Returns friendly 502 when upstream FastAPI is down', async () => {
    const connectionRefusedError = new Error('connect ECONNREFUSED 127.0.0.1:8000');
    connectionRefusedError.code = 'ECONNREFUSED';
    connectionRefusedError.isAxiosError = true;
    connectionRefusedError.config = { baseURL: 'http://127.0.0.1:8000' };

    fastapiService.simulate.mockRejectedValueOnce(connectionRefusedError);

    const res = await request(app)
      .post('/api/simulate')
      .send({
        crop: 'Paddy',
      });

    expect(res.status).toBe(502);
    expect(res.body.error).toBe('Bad Gateway');
    expect(res.body.message).toContain('FastAPI upstream service is unreachable');
  });

  test('4. GET /api/health passes through status and payload', async () => {
    fastapiService.getHealth.mockResolvedValueOnce({
      status: 200,
      data: { status: 'ok', scopes_loaded: ['paddy', 'pooled'] },
    });

    const res = await request(app).get('/api/health');
    expect(res.status).toBe(200);
    expect(res.body.status).toBe('ok');
    expect(res.body.scopes_loaded).toEqual(['paddy', 'pooled']);
  });

  test('5. POST /api/disease/predict passes through multipart response', async () => {
    fastapiService.predictDisease.mockResolvedValueOnce({
      status: 200,
      data: {
        supported: true,
        top3: [{ label: 'blast', probability: 0.95 }],
        accepted: true,
        message: 'Possible match, not a diagnosis. Check with an agricultural extension officer.',
        model_info: { test_macro_f1: 0.885, test_accuracy: 0.912, date: '2026-10-24' },
      },
    });

    const res = await request(app)
      .post('/api/disease/predict')
      .field('crop', 'Paddy')
      .attach('file', Buffer.from([0xff, 0xd8, 0xff, 0xe0]), 'leaf.jpg');

    expect(res.status).toBe(200);
    expect(res.body.supported).toBe(true);
    expect(res.body.top3[0].label).toBe('blast');
  });

  test('6. POST /api/disease/predict returns 413 if content-length exceeds 5 MB', async () => {
    const res = await request(app)
      .post('/api/disease/predict')
      .set('content-length', (6 * 1024 * 1024).toString())
      .send('fake-large-data');

    expect(res.status).toBe(413);
    expect(res.body.detail).toContain('exceeds 5 MB limit');
  });
});
