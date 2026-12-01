/**
 * GrowthStages.js
 * Maps farmer's current journey stage, crop type, and timeline scrubber (days since planting)
 * into precise 3D visual parameters for the persistent Three.js field.
 */

export function calculateGrowthParameters({
  crop = 'Red Onion',
  daysSincePlanting = 0,
  currentStage = 4,
  soilTilthOverride = null,
  inspectPests = false
}) {
  const isPaddy = crop.toLowerCase().includes('paddy') || crop.toLowerCase().includes('rice');
  
  // 1. Soil State Determination
  let soilType = 'raised_beds';
  if (isPaddy) {
    soilType = currentStage <= 4 ? 'furrows' : 'flooded';
  } else if (currentStage === 4) {
    soilType = soilTilthOverride || 'furrows';
  } else {
    soilType = 'raised_beds';
  }

  // 2. Growth Factor (0.0 to 1.0)
  let plantScale = 0;
  let leafColor = '#4ade80';
  let fruitStage = 'none';
  let fruitScale = 0;
  let isHarvestReady = false;

  if (currentStage === 4) {
    // Land Prep: Soil only, zero crops visible
    plantScale = 0;
  } else if (currentStage === 5 || daysSincePlanting <= 10) {
    // Planting: Tiny emergent green sprouts / seeds
    const progress = Math.min(1.0, Math.max(0.1, daysSincePlanting / 10));
    plantScale = 0.08 + progress * 0.12;
    leafColor = '#86efac'; // Young light green
    fruitStage = 'none';
  } else if (currentStage === 6 || daysSincePlanting <= 45) {
    // Vegetative feeding: Rapid leafy expansion
    const progress = Math.min(1.0, Math.max(0.0, (daysSincePlanting - 10) / 35));
    plantScale = 0.2 + progress * 0.45;
    leafColor = '#22c55e'; // Lush vibrant vegetative green
    fruitStage = progress > 0.7 ? 'buds' : 'none';
    fruitScale = 0.2;
  } else if (currentStage === 7 || daysSincePlanting <= 75) {
    // Flowering & early fruiting
    const progress = Math.min(1.0, Math.max(0.0, (daysSincePlanting - 45) / 30));
    plantScale = 0.65 + progress * 0.25;
    leafColor = '#16a34a'; // Deep green
    fruitStage = 'young_fruit';
    fruitScale = 0.4 + progress * 0.4;
  } else if (currentStage === 8 || daysSincePlanting <= 90) {
    // Protection / Bulb swelling / Maturity
    const progress = Math.min(1.0, Math.max(0.0, (daysSincePlanting - 75) / 15));
    plantScale = 0.9 + progress * 0.1;
    leafColor = '#15803d'; // Forest green
    fruitStage = 'ripe_fruit';
    fruitScale = 0.8 + progress * 0.2;
  } else {
    // Stage 9+: Harvest ready / Golden dry down
    plantScale = 1.0;
    leafColor = isPaddy ? '#eab308' : '#ca8a04'; // Golden harvest straw
    fruitStage = 'ripe_fruit';
    fruitScale = 1.0;
    isHarvestReady = true;
  }

  // 3. Pest Damage factor
  let pestDamage = 0;
  if (inspectPests || currentStage === 8) {
    pestDamage = inspectPests ? 0.8 : 0.4;
  }

  // 4. Water Layer (Paddy or irrigated bed furrows)
  const hasWaterLayer = isPaddy && currentStage >= 4;
  const waterOpacity = isPaddy ? 0.75 : 0.0;

  return {
    crop,
    soilType,
    hasWaterLayer,
    waterOpacity,
    plantScale,
    leafColor,
    fruitStage,
    fruitScale,
    pestDamage,
    isHarvestReady,
    isPaddy
  };
}
