const fastapiService = require('../services/fastapi.service');

const getHealth = async (req, res, next) => {
  try {
    const result = await fastapiService.getHealth();
    return res.status(result.status).json(result.data);
  } catch (err) {
    next(err);
  }
};

const getMetadata = async (req, res, next) => {
  try {
    const result = await fastapiService.getMetadata();
    return res.status(result.status).json(result.data);
  } catch (err) {
    next(err);
  }
};

const getModels = async (req, res, next) => {
  try {
    const result = await fastapiService.getModels();
    return res.status(result.status).json(result.data);
  } catch (err) {
    next(err);
  }
};

const getTiers = async (req, res, next) => {
  try {
    const result = await fastapiService.getTiers();
    return res.status(result.status).json(result.data);
  } catch (err) {
    next(err);
  }
};

const simulate = async (req, res, next) => {
  try {
    const result = await fastapiService.simulate(req.body);
    return res.status(result.status).json(result.data);
  } catch (err) {
    next(err);
  }
};

const priceSimulation = async (req, res, next) => {
  try {
    const result = await fastapiService.priceSimulation(req.body);
    return res.status(result.status).json(result.data);
  } catch (err) {
    next(err);
  }
};

const predictDisease = async (req, res, next) => {
  try {
    const contentLength = parseInt(req.headers['content-length'], 10);
    const MAX_SIZE = 5 * 1024 * 1024; // 5 MB
    if (contentLength && contentLength > MAX_SIZE) {
      return res.status(413).json({ detail: 'File too large (exceeds 5 MB limit)' });
    }

    const result = await fastapiService.predictDisease(req);
    return res.status(result.status).json(result.data);
  } catch (err) {
    if (err.response) {
      return res.status(err.response.status).json(err.response.data);
    }
    if (err.message && (err.message.includes('maxBodyLength') || err.message.includes('maxContentLength'))) {
      return res.status(413).json({ detail: 'File too large (exceeds 5 MB limit)' });
    }
    next(err);
  }
};

module.exports = {
  getHealth,
  getMetadata,
  getModels,
  getTiers,
  simulate,
  priceSimulation,
  predictDisease,
};
