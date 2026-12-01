/**
 * Central Media and Data Registry for Aswenna Home / Landing Page
 * Allows instant changing of video and poster filenames without touching UI code.
 */

export const HOME_MEDIA = {
  hero: {
    video: '/videos/hero.mp4',
    videoMobile: '/videos/hero-mobile.mp4',
    poster: '/videos/hero.jpg',
    posterMobile: '/videos/hero-mobile.jpg',
    alt: 'Lush Sri Lankan highland vegetable farming terraces at golden dawn'
  },
  highlands: {
    video: '/videos/highlands.mp4',
    poster: '/videos/highlands.jpg',
    alt: 'Misty highland valleys and agricultural terraced rows'
  },
  harvestHands: {
    video: '/videos/harvest-hands.mp4',
    poster: '/videos/harvest-hands.jpg',
    alt: 'Weathered hands of a Sri Lankan farmer harvesting ripe vegetables'
  },
  transport: {
    video: '/videos/transport.mp4',
    poster: '/videos/transport.jpg',
    alt: 'Agricultural transport truck navigating winding mountain roads'
  },
  market: {
    video: '/videos/market.mp4',
    poster: '/videos/market.jpg',
    alt: 'Bustling Sri Lankan Dedicated Economic Centre wholesale floor'
  },
  aiData: {
    video: '/videos/ai-data.mp4',
    poster: '/videos/ai-data.jpg',
    alt: 'Neural network topographic data mesh over agricultural fields'
  },
  monsoon: {
    video: '/videos/monsoon.mp4',
    poster: '/videos/monsoon.jpg',
    alt: 'Moody monsoon rain sweeping across emerald cultivation lands'
  },
  sunset: {
    video: '/videos/sunset.mp4',
    poster: '/videos/sunset.jpg',
    alt: 'Golden hour sunset over Sri Lankan farmlands and palms'
  }
};

export const LIVE_TICKER_ITEMS = [
  { crop: 'Tomato', price: 'LKR 185/kg', change: '+4.2%', trend: 'up', centre: 'Dambulla DEC' },
  { crop: 'Carrot', price: 'LKR 260/kg', change: '+2.8%', trend: 'up', centre: 'Keppetipola DEC' },
  { crop: 'Green Chilli', price: 'LKR 420/kg', change: '-1.5%', trend: 'down', centre: 'Narahenpita' },
  { crop: 'Beans Green', price: 'LKR 290/kg', change: '+5.6%', trend: 'up', centre: 'Meegoda DEC' },
  { crop: 'Brinjal', price: 'LKR 165/kg', change: '+1.1%', trend: 'up', centre: 'Dambulla DEC' },
  { crop: 'Cabbage', price: 'LKR 140/kg', change: '-3.2%', trend: 'down', centre: 'Thambuththegama' },
  { crop: 'Pumpkin', price: 'LKR 115/kg', change: '+0.8%', trend: 'up', centre: 'Embilipitiya DEC' },
  { crop: 'Capsicum', price: 'LKR 380/kg', change: '+6.1%', trend: 'up', centre: 'Nuwara Eliya' },
  { crop: 'Bitter Gourd', price: 'LKR 245/kg', change: '-0.9%', trend: 'down', centre: 'Dambulla DEC' },
  { crop: 'Beet Root', price: 'LKR 210/kg', change: '+3.4%', trend: 'up', centre: 'Keppetipola DEC' },
  { crop: 'Mukunuwenna', price: 'LKR 65/bdl', change: '+2.0%', trend: 'up', centre: 'Manning Market' },
  { crop: 'Gotukola', price: 'LKR 75/bdl', change: '+4.0%', trend: 'up', centre: 'Manning Market' }
];

export const STORY_SCENES = [
  {
    id: 'plan',
    tag: 'Step 1 • Pre-Planting',
    title: 'Know what it will cost before you plant.',
    description: 'Input your district, acreage and water regime. Our ExtraTrees champion model calculates land prep, seed, fertilizer, chemical and labor costs with 80% conformal confidence intervals.',
    videoKey: 'highlands',
    metricLabel: 'Cost Accuracy',
    metricVal: 'R² 0.9329',
    metricSub: 'Calibrated across 23 Department of Agriculture crops'
  },
  {
    id: 'harvest',
    tag: 'Step 2 • Growth & Yield',
    title: 'Estimate your yield and plan with confidence.',
    description: 'Dynamic yield intensity curves adjust your harvesting crates, labor logistics, and transport weight so you never face unexpected post-harvest bottlenecks.',
    videoKey: 'harvestHands',
    metricLabel: 'Yield Coverage',
    metricVal: '100% LOSO',
    metricSub: 'Leave-One-Season-Out validation across 2004–2024 records'
  },
  {
    id: 'sell',
    tag: 'Step 3 • Market Dispatch',
    title: 'Choose the channel that pays the most.',
    description: 'Compare farmgate vs. 14 Dedicated Economic Centres. Factoring vehicle fuel, crate loss, driver wages and live wholesale forecasts to maximize cash in hand.',
    videoKey: 'market',
    metricLabel: 'Price Horizon',
    metricVal: '1 to 12 Wks',
    metricSub: 'Auto-tuned forecasting suite for 32 vegetable varieties'
  }
];

export const BENTO_FEATURES = [
  {
    id: 'calculator',
    isLarge: true,
    title: 'Farmer Profit Calculator',
    badge: 'Core Engine',
    blurb: 'The unified end-to-end decision engine. Combines cultivation costs, harvest yield curves, multi-horizon price forecasting and transport logistics to project net profit.',
    tabId: 'calculator',
    ctaText: 'Launch Calculator',
    accentColor: '#10b981',
    videoKey: 'hero'
  },
  {
    id: 'cost',
    isLarge: false,
    title: 'Cultivation Cost Estimator',
    badge: 'DOA Verified',
    blurb: 'Predict total and cash out-of-pocket costs across 23 national crops and 25 agrarian districts.',
    tabId: 'cost',
    ctaText: 'Explore Costs',
    accentColor: '#059669',
    videoKey: 'highlands'
  },
  {
    id: 'price',
    isLarge: false,
    title: 'Market Price Forecaster',
    badge: 'CBSL Time-Series',
    blurb: '1 to 12-week ahead wholesale price predictions across 32 commodities with 80% prediction bands.',
    tabId: 'price',
    ctaText: 'View Forecasts',
    accentColor: '#2563eb',
    videoKey: 'market'
  },
  {
    id: 'logistics',
    isLarge: false,
    title: 'Logistics & 14 Centres',
    badge: 'Route Engine',
    blurb: 'Real road distances, vehicle payload capacities (Dimo Batta to 5-ton trucks) and fuel net margins.',
    tabId: 'logistics',
    ctaText: 'Compare Routes',
    accentColor: '#f59e0b',
    videoKey: 'transport'
  },
  {
    id: 'leafy',
    isLarge: false,
    title: 'Leafy Greens Side Income',
    badge: 'Inter-Cropping',
    blurb: 'Short-cycle leafy crops (Gotukola, Mukunuwenna, Kankun) providing interim cash flow while main harvest matures.',
    tabId: 'calculator',
    ctaText: 'Calculate Greens',
    accentColor: '#10b981',
    videoKey: 'harvestHands'
  }
];

export const HOW_IT_WORKS_STEPS = [
  {
    step: '01',
    title: 'Tell us about your field',
    desc: 'Select your crop, district, season (Yala or Maha), water regime, and acreage. Aswenna loads your local soil and climate baselines.'
  },
  {
    step: '02',
    title: 'We run the ML models',
    desc: 'Our ExtraTrees cost estimator and CBSL time-series price engines process 10+ years of historical market cycles in milliseconds.'
  },
  {
    step: '03',
    title: 'Get your profit plan',
    desc: 'Receive transparent cost breakdowns, net profit forecasts, optimal harvest dates, and highest-paying economic centre recommendations.'
  }
];

export const TRUST_METRICS = [
  { val: '23', suffix: '', label: 'Crops Covered', sub: 'Department of Agriculture audited agronomic profiles' },
  { val: '32', suffix: '', label: 'Vegetables Forecast', sub: 'Central Bank & DCS historical price series' },
  { val: '14', suffix: '', label: 'Economic Centres', sub: 'Dedicated wholesale trading terminals across Sri Lanka' },
  { val: '0.93', prefix: 'R² ', suffix: '', label: 'Cost Explanatory Power', sub: 'ExtraTrees champion model leave-one-season-out accuracy' }
];

export const TRUST_BADGES = [
  {
    title: 'ExtraTrees Champion Model',
    desc: 'Selected through extensive benchmarking against 37 algorithms. Outperforms classical OLS regression and neural models on smallholder tabular regimes.'
  },
  {
    title: '80% Conformal Prediction Bands',
    desc: 'Guaranteed statistical coverage intervals so you know both your baseline expected profit and worst-case price scenarios.'
  },
  {
    title: 'Explainable AI (SHAP Drivers)',
    desc: 'Transparent factor attribution shows exactly how much fertilizer costs, transport fuel, or inflation affected your net margin.'
  }
];

export const DISTRICT_TEASERS = [
  { id: 'Badulla', name: 'Badulla', topCrops: ['Tomato', 'Beans Green', 'Cabbage', 'Potato'], season: 'Yala & Maha', avgMargin: '+38%' },
  { id: 'Nuwara Eliya', name: 'Nuwara Eliya', topCrops: ['Carrot', 'Potato', 'Leeks', 'Beetroot'], season: 'Year-Round', avgMargin: '+44%' },
  { id: 'Matale', name: 'Matale', topCrops: ['Big Onion', 'Tomato', 'Green Chilli', 'Brinjal'], season: 'Yala Prime', avgMargin: '+35%' },
  { id: 'Anuradhapura', name: 'Anuradhapura', topCrops: ['Pumpkin', 'Bitter Gourd', 'Green Chilli', 'Finger Millet'], season: 'Maha Prime', avgMargin: '+31%' },
  { id: 'Kandy', name: 'Kandy', topCrops: ['Beans Green', 'Capsicum', 'Tomato', 'Cabbage'], season: 'Intermediate', avgMargin: '+36%' },
  { id: 'Kurunegala', name: 'Kurunegala', topCrops: ['Brinjal', 'Pumpkin', 'Long Beans', 'Cucumber'], season: 'Rainfed & Irrigated', avgMargin: '+29%' },
  { id: 'Monaragala', name: 'Monaragala', topCrops: ['Pumpkin', 'Manioc', 'Sweet Potato', 'Green Chilli'], season: 'Yala / Maha', avgMargin: '+32%' },
  { id: 'Jaffna', name: 'Jaffna', topCrops: ['Red Onion', 'Potato', 'Carrot', 'Beetroot'], season: 'Maha Specialty', avgMargin: '+40%' }
];
