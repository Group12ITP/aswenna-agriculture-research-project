const axios = require('axios');
const env = require('../config/env');

const apiClient = axios.create({
  baseURL: env.FASTAPI_URL,
  timeout: 10000, // 10 seconds timeout as requested
  headers: {
    'Content-Type': 'application/json',
  },
});

const getHealth = async () => {
  const response = await apiClient.get('/health');
  return { status: response.status, data: response.data };
};

const getMetadata = async () => {
  const response = await apiClient.get('/metadata');
  return { status: response.status, data: response.data };
};

const getModels = async () => {
  const response = await apiClient.get('/models');
  return { status: response.status, data: response.data };
};

const getTiers = async () => {
  const response = await apiClient.get('/tiers');
  return { status: response.status, data: response.data };
};

const simulate = async (payload) => {
  const response = await apiClient.post('/simulate', payload);
  return { status: response.status, data: response.data };
};

const priceSimulation = async (payload) => {
  const response = await apiClient.post('/price-simulation', payload);
  return { status: response.status, data: response.data };
};

const predictDisease = async (req) => {
  const headers = { ...req.headers };
  delete headers.host;
  delete headers.connection;

  const response = await axios({
    method: 'post',
    url: `${env.FASTAPI_URL}/disease/predict`,
    data: req,
    headers: headers,
    maxBodyLength: 5 * 1024 * 1024,
    maxContentLength: 5 * 1024 * 1024,
    validateStatus: () => true,
  });
  return { status: response.status, data: response.data };
};

module.exports = {
  apiClient,
  getHealth,
  getMetadata,
  getModels,
  getTiers,
  simulate,
  priceSimulation,
  predictDisease,
};
