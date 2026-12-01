require('dotenv').config();

const env = {
  PORT: process.env.PORT || 5000,
  FASTAPI_URL: (process.env.FASTAPI_URL || 'http://127.0.0.1:8000').replace(/\/$/, ''),
  CLIENT_ORIGIN: process.env.CLIENT_ORIGIN || 'http://localhost:5173',
};

module.exports = env;
