import fs from 'node:fs';
import path from 'node:path';
import { overrides } from '../src/i18n/overrides.js';
const folder = path.resolve(import.meta.dirname, '../src/i18n');
const source = JSON.parse(fs.readFileSync(path.join(folder, 'source-catalog.json'), 'utf8'));
const digits = text => [...text.matchAll(/(?<![A-Za-z])\d+(?:[.,]\d+)*/g)].map(m => m[0]).sort();
const placeholders = text => [...text.matchAll(/\{\w+\}/g)].map(m => m[0]).sort();
const issues = [];
const summary = {};
for (const language of ['si', 'ta']) {
  const dictionary = JSON.parse(fs.readFileSync(path.join(folder, language + '.json'), 'utf8'));
  const curated = new Map(overrides.map(row => [row[0], language === 'si' ? row[1] : row[2]]));
  let count = 0;
  for (const key of Object.keys(source)) {
    const value = curated.get(key) || dictionary[key];
    if (!value?.trim()) { issues.push({ language, key, issue: 'missing' }); continue; }
    count += 1;
    if (JSON.stringify(placeholders(key)) !== JSON.stringify(placeholders(value))) issues.push({ language, key, value, issue: 'placeholders' });
    // Curated unit/counter translations are checked by their own contract tests.
    if (!curated.has(key) && JSON.stringify(digits(key)) !== JSON.stringify(digits(value))) issues.push({ language, key, value, issue: 'numbers' });
    for (const token of ['USD', 'LKR', 'kg/ha', 'kg/ac', 'kg/acre', 'kg/m2', 'NPK', 'TSP', 'MOP', 'WAP', 'WAT']) {
      if (!curated.has(key) && key.includes(token) && !value.includes(token)) issues.push({ language, key, value, issue: 'currency_unit' });
    }
  }
  summary[language] = { covered: count, total: Object.keys(source).length };
}
fs.writeFileSync(path.join(folder, 'translation-audit.json'), JSON.stringify({ summary, issues }, null, 2) + '\n');
console.log(JSON.stringify({ summary, issueCounts: issues.reduce((out, item) => ({ ...out, [item.issue]: (out[item.issue] || 0) + 1 }), {}) }, null, 2));
if (process.argv.includes('--details')) console.log(JSON.stringify(issues.filter(item => item.issue !== 'missing').slice(0, 25), null, 2));
if (issues.length) process.exitCode = 1;
