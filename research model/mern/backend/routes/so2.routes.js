const express = require('express');
const router = express.Router();
const controller = require('../controllers/so2.controller');

router.get('/health', controller.getHealth);
router.get('/metadata', controller.getMetadata);
router.get('/models', controller.getModels);
router.get('/tiers', controller.getTiers);
router.post('/simulate', controller.simulate);
router.post('/price-simulation', controller.priceSimulation);
router.post('/disease/predict', controller.predictDisease);

module.exports = router;
