import fs from 'node:fs';
import path from 'node:path';
import en from '../src/features/research/i18n/en.js';
import si from '../src/features/research/i18n/si.js';
const folder = path.resolve(import.meta.dirname, '../src/i18n');
const source = JSON.parse(fs.readFileSync(path.join(folder, 'source-catalog.json'), 'utf8'));
const sinhala = JSON.parse(fs.readFileSync(path.join(folder, 'si.json'), 'utf8'));
const normalize = text => text.replace(/\s+/g, ' ').trim();
for (const [id, value] of Object.entries(en)) {
  if (typeof value !== 'string' || !value.trim()) continue;
  const key = normalize(value);
  source[key] ||= ['features/research/i18n/en.js:' + id];
  if (typeof si[id] === 'string') sinhala[key] ||= normalize(si[id]);
}
fs.writeFileSync(path.join(folder, 'source-catalog.json'), JSON.stringify(source, null, 2) + '\n');
fs.writeFileSync(path.join(folder, 'si.json'), JSON.stringify(sinhala, null, 2) + '\n');
console.log('Source entries including research copy:', Object.keys(source).length);
