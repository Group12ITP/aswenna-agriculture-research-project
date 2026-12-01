// Additive, repeatable demonstration data through the same APIs as the forms.
// Never run the imported destructive seed.js for this presentation dataset.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { ActivityCode } from '../Aswanna/server/src/models/ActivityCode.js';
import { audit } from '../Aswanna/server/src/services/genericService.js';
const require = createRequire(new URL('../Aswanna/server/package.json', import.meta.url));
const mongoose = require('mongoose');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const base = 'http://127.0.0.1:8000/api/aswanna';
let token;
async function api(endpoint, body) {
  const result = await fetch(base + endpoint, { method: body ? 'POST' : 'GET', headers: {
    'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(65000) });
  const data = await result.json();
  if (!result.ok) throw new Error(`${endpoint}: ${result.status} ${JSON.stringify(data)}`);
  return data;
}
const session = await api('/auth/workspace', {});
token = session.token;
const profiles = (await api('/farmer-profile?pageSize=100')).items;
if (profiles.some(profile => profile.clientRequestId !== 'aswanna-demo-profile-v1')) {
  throw new Error('Existing non-demo farmer profile found. Refusing to replace real profile data.');
}
const profile = profiles[0];
const existingCycles = (await api('/cycles?pageSize=100')).items;
if (existingCycles.some(cycle => cycle.clientRequestId !== 'aswanna-demo-cycle-v1')) {
  throw new Error('Existing non-demo cultivation cycle found. Refusing to mix presentation data into real cycles.');
}
if (process.argv.includes('--inspect')) {
  console.log(JSON.stringify({ profiles: profiles.length, cycles: existingCycles.length, readyForDemo: true }));
  process.exit(0);
}
const uri = process.argv.find(arg => arg.startsWith('--mongo-uri='))?.slice('--mongo-uri='.length);
if (!uri) throw new Error('Supply the verified local database URI using --mongo-uri=.');
await mongoose.connect(uri, { serverSelectionTimeoutMS: 5000 });
try {
  const options = await mongoose.connection.db.admin().command({ getCmdLineOpts: 1 });
  if (path.resolve(options.parsed.storage.dbPath).toLowerCase() !== path.join(root, '.runtime/aswanna/database').toLowerCase()) {
    throw new Error('Refusing to write outside the verified local Aswanna demo database.');
  }
  for (const item of [
    { code: 'PH-01', nameEn: 'DEMO: Land preparation', nameSi: 'ආදර්ශ: බිම් සකස් කිරීම' },
    { code: 'PH-02', nameEn: 'DEMO: Nursery and seed', nameSi: 'ආදර්ශ: තවාන් සහ බීජ' },
    { code: 'PH-04', nameEn: 'DEMO: Fertilizer application', nameSi: 'ආදර්ශ: පොහොර යෙදීම' },
    { code: 'PH-07', nameEn: 'DEMO: Irrigation', nameSi: 'ආදර්ශ: ජල සම්පාදනය' },
    { code: 'PH-08', nameEn: 'DEMO: Crop protection', nameSi: 'ආදර්ශ: බෝග ආරක්ෂාව' },
    { code: 'PH-10', nameEn: 'DEMO: Harvest work', nameSi: 'ආදර්ශ: අස්වැන්න නෙලීම' },
  ]) {
    let code = await ActivityCode.findOne({ code: item.code });
    if (code && (!code.isPlaceholder || code.source !== 'placeholder')) throw new Error(`Refusing to replace confirmed code ${item.code}`);
    if (!code) {
      code = await ActivityCode.create({ ...item, isPlaceholder: true, source: 'placeholder', active: true,
        createdBy: session.user._id,
        clientRequestId: `aswanna-demo-activity-${item.code}-v1` });
      await audit({ entity: 'ActivityCode', entityId: code._id, action: 'create', userId: session.user._id, after: code.toObject() });
    }
  }
} finally { await mongoose.disconnect(); }
const farmer = profile || await api('/farmer-profile', {
  name: 'PH-DEMO Farmer (presentation only)', district: 'Badulla',
  address: 'PH-DEMO sample farm - no real personal information', clientRequestId: 'aswanna-demo-profile-v1',
});
const lands = (await api('/lands?pageSize=100')).items;
let land = lands.find(item => item.clientRequestId === 'aswanna-demo-land-v1');
if (!land) land = await api('/lands', {
  farmerId: farmer._id, landCode: 'DEMO-01', district: 'Badulla', landType: 'upland',
  extentValue: 1, extentUnit: 'acre', waterSourceType: 'irrigated', irrigationSource: 'PH-DEMO water source',
  clientRequestId: 'aswanna-demo-land-v1',
});
let cycle = existingCycles.find(item => item.clientRequestId === 'aswanna-demo-cycle-v1');
if (!cycle) cycle = await api('/cycles', {
  farmerId: farmer._id, landId: land._id, crop: 'Tomato', season: 'Yala', district: 'Badulla',
  startDate: '2026-08-01', extentValue: 1, extentUnit: 'acre', status: 'active', clientRequestId: 'aswanna-demo-cycle-v1',
});
const codes = (await api('/activity-codes?pageSize=100')).items;
const activity = code => codes.find(item => item.code === code)?._id;
for (const [id, entryDate, code, fields] of [
  ['land-prep', '2026-08-01', 'PH-01', { machinery: { method: 'PH-DEMO tractor hire', quantity: 1, unitPrice: 22000, cost: 22000 } }],
  ['seed', '2026-08-03', 'PH-02', { inputs: [{ inputType: 'PH-DEMO tomato seed and trays', categoryTag: 'seed', quantity: 1, unit: 'lot', cost: 8500 }] }],
  ['fertilizer', '2026-08-12', 'PH-04', { inputs: [{ inputType: 'PH-DEMO fertilizer purchase', categoryTag: 'fertilizer', quantity: 1, unit: 'lot', cost: 9000 }] }],
  ['labour-1', '2026-08-20', 'PH-01', { labour: { familyLabour: 0, hiredLabour: 4, dailyWage: 3000 } }],
  ['fuel', '2026-09-05', 'PH-07', { inputs: [{ inputType: 'PH-DEMO pump fuel', categoryTag: 'fuel', quantity: 1, unit: 'lot', cost: 4800 }] }],
  ['water', '2026-09-12', 'PH-07', { inputs: [{ inputType: 'PH-DEMO irrigation service', categoryTag: 'irrigation', quantity: 1, unit: 'lot', cost: 3200 }] }],
  ['protection', '2026-10-05', 'PH-08', { inputs: [{ inputType: 'PH-DEMO crop protection input', categoryTag: 'agrochemical', quantity: 1, unit: 'lot', cost: 2500 }] }],
  ['harvest-labour', '2026-10-20', 'PH-10', { labour: { familyLabour: 0, hiredLabour: 2, dailyWage: 3000 } }],
]) {
  await api('/expenses', { cycleId: cycle._id, entryDate, activityCode: activity(code), dayStatus: 'worked',
    clientRequestId: `aswanna-demo-expense-${id}-v1`, ...fields });
}
for (const [round, harvestDate, amount] of [[1, '2026-10-20', 400], [2, '2026-10-27', 350]]) {
  await api('/harvests', { cycleId: cycle._id, round, harvestDate, yield: amount, clientRequestId: `aswanna-demo-harvest-${round}-v1` });
}
for (const [round, saleDate, quantitySold, income] of [[1, '2026-10-21', 400, 60000], [2, '2026-10-28', 300, 48000]]) {
  await api('/sales', { cycleId: cycle._id, round, saleDate, quantitySold, income,
    soldTo: 'PH-DEMO Buyer (sample only)', clientRequestId: `aswanna-demo-sale-${round}-v1` });
}
await api('/cycle-notes', { cycleId: cycle._id,
  pestsAndDiseases: 'PH-DEMO: observation note for form demonstration; no real diagnosis.',
  otherCropLosses: 'PH-DEMO: no sample losses recorded.', areaNotHarvested: 0,
  other: 'DEMONSTRATION DATA ONLY. All entered expenses, quantities, wages and sales are sample values, not market prices or farming recommendations. Activity codes PH-xx are placeholders: CONFIRM WITH DoA. The sample receipt is an additional expense; do not enter it twice.',
  clientRequestId: 'aswanna-demo-notes-v1' });
const summary = await api(`/cycles/${cycle._id}/summary`);
const receiptActivityId = activity('PH-04');
const manifest = { demo: true, farmerId: farmer._id, landId: land._id, cycleId: cycle._id, receiptActivityId,
  expectedBeforeScan: { expenses: 68000, harvestKg: 750, soldKg: 700, income: 108000, netSoFar: 40000 },
  expectedAfterReceiptSave: { expenses: 80800, income: 108000, netSoFar: 27200 }, summary };
await fs.mkdir(path.join(root, '.runtime/aswanna'), { recursive: true });
await fs.writeFile(path.join(root, '.runtime/aswanna/demo-manifest.json'), JSON.stringify(manifest, null, 2));
console.log(JSON.stringify(manifest, null, 2));
