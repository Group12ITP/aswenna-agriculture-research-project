export function resolvePlantingScenario(calendar, key) {
  return calendar?.scenarios?.find(item => item.scenario === key) || calendar?.scenarios?.[0] || null;
}

export function getJourneyPlantingDetails(calendar, key, acreage) {
  const scenario = resolvePlantingScenario(calendar, key);
  const derived = scenario?.derived || {};
  const raw = scenario?.spacings ?? derived.spacings ?? derived.plant_spacing ?? derived.spacing;
  const selectedSpacing = raw && !Array.isArray(raw) && typeof raw === 'object'
    ? raw[key === 'true_seed' ? 'true_seeds' : 'bulb_crop'] : raw;
  const spacings = (Array.isArray(selectedSpacing) ? selectedSpacing : [selectedSpacing])
    .filter(value => typeof value === 'string' && value.trim());
  const nursery = scenario?.derived?.nursery_beds;
  const area = Number(acreage);
  return {
    spacings,
    nursery: nursery ? {
      ...nursery,
      totalBeds: Number.isFinite(area) && area > 0
        ? nursery.beds_per_acre.map(count => Math.ceil(count * area)) : null,
    } : null,
  };
}
