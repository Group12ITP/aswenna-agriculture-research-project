import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const baseDir = path.resolve(__dirname, '../src/data/calendars');

function getFiles(dir) {
  let res = [];
  for (const item of fs.readdirSync(dir)) {
    const full = path.join(dir, item);
    if (fs.statSync(full).isDirectory()) res = res.concat(getFiles(full));
    else if (item.endsWith('.json') && !item.endsWith('.geo.json')) res.push(full);
  }
  return res;
}

const files = getFiles(baseDir);
const allDetails = [];
for (const f of files) {
  const data = JSON.parse(fs.readFileSync(f, 'utf8'));
  for (const sc of data.scenarios || []) {
    for (const op of sc.operations || []) {
      if (op.details && typeof op.details === 'string') {
        allDetails.push({ file: path.relative(baseDir, f), key: op.key, details: op.details.trim() });
      }
    }
  }
}

console.log('Total op details:', allDetails.length);
const distinctDetails = Array.from(new Set(allDetails.map(d => d.details)));
console.log('Distinct details strings:', distinctDetails.length);

const sampleMatches = [];
const sampleFails = [];

for (const d of distinctDetails) {
  if (/Maha|Yala/i.test(d) && /W[1-4]/i.test(d)) {
    sampleMatches.push(d);
  } else {
    sampleFails.push(d);
  }
}

console.log('Explicit Season+Week format:', sampleMatches.length);
console.log('Other format or descriptive:', sampleFails.length);

console.log('\n--- 10 Samples of Explicit Season+Week ---');
sampleMatches.slice(0, 10).forEach(s => console.log('MATCH:', s));

console.log('\n--- 10 Samples of Other ---');
sampleFails.slice(0, 10).forEach(s => console.log('OTHER:', s));
