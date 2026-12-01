/**
 * Crop configuration for planting materials and survey coverage tiers.
 * All planting material types are marked "to be verified by supervisor".
 */

export const PLANTING_MATERIAL_TYPES = {
  // Direct seeded
  Paddy: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Maize: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Soybean: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  'Green Gram': { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  'Black Gram': { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Cowpea: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Gingelly: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Groundnut: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Kurakkan: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  'Bitter Gourd': { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Pumpkin: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  'Pole Bean': { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },
  Carrot: { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' },

  // Seedlings / nursery
  Brinjal: { type: 'seedlings', label: 'Seedlings', status: 'to be verified by supervisor' },
  Tomato: { type: 'seedlings', label: 'Seedlings', status: 'to be verified by supervisor' },
  Cabbage: { type: 'seedlings', label: 'Seedlings', status: 'to be verified by supervisor' },
  Capsicum: { type: 'seedlings', label: 'Seedlings', status: 'to be verified by supervisor' },
  'Green Chilli': { type: 'seedlings', label: 'Seedlings', status: 'to be verified by supervisor' },

  // Tubers / Sets / Bulbs
  Potato: { type: 'tubers_or_sets', label: 'Tubers or Sets', status: 'to be verified by supervisor' },
  'Red Onion': { type: 'tubers_or_sets', label: 'Tubers or Sets', status: 'to be verified by supervisor' },
  'Big Onion': { type: 'tubers_or_sets', label: 'Tubers or Sets', status: 'to be verified by supervisor' },

  // Cuttings / Vines
  Manioc: { type: 'cuttings', label: 'Cuttings', status: 'to be verified by supervisor' },
  'Sweet Potato': { type: 'cuttings', label: 'Cuttings', status: 'to be verified by supervisor' },
};

export const REQUIRED_COVERAGE_TARGETS = [
  { key: 'Urea_kg_ac', label: 'Urea' },
  { key: 'TSP_kg_ac', label: 'TSP' },
  { key: 'MOP_kg_ac', label: 'MOP' },
  { key: 'Labour_days_ac', label: 'Labour' },
  { key: 'Wage_rate', label: 'Wage' },
];

export const TIER_ROW_THRESHOLD = 10;

export const PLANTING_MATERIAL_LABEL_KEYS = {
  seed: 'pm.seed',
  seedlings: 'pm.seedlings',
  tubers_or_sets: 'pm.tubers_or_sets',
  cuttings: 'pm.cuttings',
};

/**
 * Get display label for planting material, optionally translated with t()
 */
export function getPlantingMaterialLabel(config, t) {
  if (!config) return t ? t('pm.seed') : 'Seed';
  const key = PLANTING_MATERIAL_LABEL_KEYS[config.type];
  if (t && key) return t(key);
  return config.label || 'Seed';
}

/**
 * Get planting material specification for a crop.
 */
export function getPlantingMaterialConfig(crop) {
  if (!crop) {
    return { type: 'seed', label: 'Seed', status: 'to be verified by supervisor' };
  }
  return (
    PLANTING_MATERIAL_TYPES[crop] || {
      type: 'seed',
      label: 'Seed',
      status: 'to be verified by supervisor',
    }
  );
}

/**
 * Compute coverage tier dynamically from /metadata response.
 *
 * Tier 1: Paddy
 * Tier 2: All five components (Urea, TSP, MOP, Labour, Wage) have >= 10 rows in metadata crop_counts
 * Tier 3: Otherwise (lists missing or low-data components below threshold, with their row counts)
 *
 * If counts are not loaded yet, never default to 0 and return empty missing list.
 */
export function getCoverageTier(crop, metadata, t = null) {
  const normalizedCrop = String(crop || '').trim();
  if (normalizedCrop.toLowerCase() === 'paddy') {
    return {
      tier: 1,
      crop: 'Paddy',
      allMeet: true,
      countsLoaded: true,
      counts: {},
      missingComponents: [],
      missingDetails: [],
    };
  }

  // Pooled targets from /metadata
  const targets = metadata?.pooled?.targets || metadata?.targets;
  const hasCounts = Boolean(
    targets &&
      typeof targets === 'object' &&
      Object.values(targets).some(
        (t) => t && t.crop_counts && typeof t.crop_counts === 'object' && Object.keys(t.crop_counts).length > 0
      )
  );

  // If counts are not loaded yet, do NOT guess or default missing counts to 0!
  if (!hasCounts) {
    return {
      tier: 3,
      crop: normalizedCrop,
      allMeet: false,
      countsLoaded: false,
      counts: {},
      missingComponents: [],
      missingDetails: [],
    };
  }

  const counts = {};
  const missingComponents = [];
  const missingDetails = [];
  const targetLower = normalizedCrop.toLowerCase();

  for (const { key, label } of REQUIRED_COVERAGE_TARGETS) {
    const tgtMeta = targets[key];
    const cropCounts = tgtMeta?.crop_counts || {};

    let foundCount = null;
    for (const [k, v] of Object.entries(cropCounts)) {
      if (k.toLowerCase() === targetLower) {
        foundCount = v;
        break;
      }
    }

    // Check crop aliases (e.g. Manioc / Cassava)
    if (foundCount === null) {
      if (targetLower === 'cassava') {
        for (const [k, v] of Object.entries(cropCounts)) {
          if (k.toLowerCase() === 'manioc') {
            foundCount = v;
            break;
          }
        }
      } else if (targetLower === 'manioc') {
        for (const [k, v] of Object.entries(cropCounts)) {
          if (k.toLowerCase() === 'cassava') {
            foundCount = v;
            break;
          }
        }
      }
    }

    // With counts confirmed loaded, missing crop in target dictionary genuinely represents 0 rows
    const count = foundCount !== null ? foundCount : 0;
    counts[label] = count;

    if (count < TIER_ROW_THRESHOLD) {
      missingComponents.push(label);
      const rowLabel = (t || ((_k, vars) => String(vars.count) + (vars.count === 1 ? ' row' : ' rows')))(
        count === 1 ? 'crop_config.row' : 'crop_config.rows',
        { count }
      );
      missingDetails.push(`${label} (${rowLabel})`);
    }
  }

  const allMeet = missingComponents.length === 0;

  return {
    tier: allMeet ? 2 : 3,
    crop: normalizedCrop,
    allMeet,
    countsLoaded: true,
    counts,
    missingComponents,
    missingDetails,
  };
}

export { getCoverageTier as computeCoverageTier };
