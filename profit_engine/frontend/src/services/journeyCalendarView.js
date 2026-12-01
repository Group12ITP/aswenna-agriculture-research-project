import { resolvePlantingScenario } from './journeyPlanting.js';

const INSECTS = new Set('aphids bean_fly big_onion_caterpillar blister_beetle brown_planthopper bruchid bruchids cut_worms gall_midge leaf_eating_caterpillar leaf_hopper leafhopper leaf_miner leaf_rolling_caterpillar paddy_bug planthopper pod_borer pod_sucking_bug stem_borer thrips white_backed_planthopper white_fly whitefly'.split(' '));
const FUNGI = new Set('anthracnose anthracnose_brown_spot ascochyta_blight blast brown_leaf_spot brown_spot cercospora_brown_spot cercospora_leaf_spot choanephora_blight fungal_bulb_rot penicillium_seedling_blight powdery_mildew purple_blotch purple_seed_stain rice_blast rust sheath_rot_blight white_mold'.split(' '));
const BACTERIA = new Set('bacterial_bulb_rot bacterial_sheath_blight bacterial_wilt black_leg erwinia_collar_rot erwinia_stalk_rot'.split(' '));
const VIRUSES = new Set('chilli_leaf_curl_complex mosaic_virus mung_bean_mosaic_virus virus'.split(' '));
export function pestCategory(item) {
  const key = String(item.canonical_name || '').toLowerCase().trim().replace(/\s+/g, '_').replace('blights', 'blight');
  if (INSECTS.has(key)) return 'Insect';
  if (key === 'mites' || key === 'sheath_and_leaf_mites') return 'Mite';
  if (FUNGI.has(key)) return 'Fungal';
  if (key === 'late_blight') return 'Fungus-like';
  if (BACTERIA.has(key)) return 'Bacterial';
  if (VIRUSES.has(key)) return 'Viral';
  // Rot/wilt/blight alone does not identify a causal organism.
  return 'Unclassified';
}
export function calendarPests(calendar) {
  const items = new Map();
  for (const month of calendar?.pests_diseases || []) for (const entry of month.items || []) {
    const id = entry.canonical_name || entry.verbatim_text;
    if (!id) continue;
    if (!items.has(id)) items.set(id, { id, name: entry.verbatim_text || id.replaceAll('_',' '), type: pestCategory(entry), months: [], severity: 'Not assessed', sinhala: '',
      symptoms: 'Listed in the selected crop calendar.', cultural: 'Inspect the crop before choosing a management action.',
      biological: 'Ask your extension officer about control options for the identified field problem.', etl: 'The source entry does not specify a treatment threshold.' });
    const label = month.month_name || String(month.month);
    if (!items.get(id).months.includes(label)) items.get(id).months.push(label);
  }
  return [...items.values()];
}
export function calendarWaterGuidance(calendar, key) {
  const scenario = resolvePlantingScenario(calendar,key);
  return (scenario?.operations || []).filter(op => /irrigat|watering|water management|moisture/i.test([op.key,op.label,op.details].join(' ')))
    .map(op=>({label:op.label,details:op.details}));
}
export function calculateWaterBudget({ acreage, depthMm, effectiveRainMm, efficiencyPct }) {
  const numeric = v => v !== '' && v !== null && v !== undefined && Number.isFinite(Number(v));
  if (![acreage,depthMm,effectiveRainMm,efficiencyPct].every(numeric)) return null;
  const [ac,depth,rain,efficiency] = [acreage,depthMm,effectiveRainMm,efficiencyPct].map(Number);
  if (ac<=0 || depth<0 || rain<0 || efficiency<=0 || efficiency>100) return null;
  const netDepth = Math.max(0,depth-rain);
  return { netDepthMm:netDepth, netLitres:ac*4046.8564224*netDepth, appliedLitres:ac*4046.8564224*netDepth/(efficiency/100) };
}
export function calculateJourneyBudget({ acreage, yieldPerAcre, pricePerKg, costPerAcre }) {
  const value = n => n !== '' && n !== null && n !== undefined && Number.isFinite(Number(n)) && Number(n)>=0 ? Number(n) : null;
  const [ac,yield_,price,cost] = [acreage,yieldPerAcre,pricePerKg,costPerAcre].map(value);
  const harvestKg = ac!==null && ac>0 && yield_!==null ? ac*yield_ : null;
  const revenue = harvestKg!==null && price!==null ? harvestKg*price : null;
  const totalCost = ac!==null && ac>0 && cost!==null ? ac*cost : null;
  return { harvestKg, revenue, totalCost, profit:revenue!==null && totalCost!==null ? revenue-totalCost : null,
    breakEvenPrice:harvestKg>0 && totalCost!==null ? totalCost/harvestKg : null };
}
