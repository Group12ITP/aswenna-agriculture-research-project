const errorHandler = (err, req, res, next) => {
  // If error comes from upstream axios response (e.g. 422, 400, 500 from FastAPI)
  if (err.response) {
    return res.status(err.response.status).json(err.response.data);
  }

  // If upstream connection failed (server down, ECONNREFUSED, timeout, etc.)
  if (err.code === 'ECONNREFUSED' || err.code === 'ENOTFOUND' || err.code === 'ECONNABORTED' || err.isAxiosError) {
    return res.status(502).json({
      error: 'Bad Gateway',
      message: 'FastAPI upstream service is unreachable or unavailable. Please ensure the Python service is running on ' + (err.config?.baseURL || 'FastAPI port') + '.',
      code: err.code || 'UPSTREAM_UNAVAILABLE',
    });
  }

  // Generic internal server error
  return res.status(500).json({
    error: 'Internal Server Error',
    message: err.message || 'An unexpected server error occurred.',
  });
};

module.exports = errorHandler;
