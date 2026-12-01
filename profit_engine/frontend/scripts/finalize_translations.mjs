// Never publish draft translations that change numeric facts or placeholders.
// Retain the English source for failed entries, and record it for native review.
import fs from 'node:fs';
import path from 'node:path';
import { overrides } from '../src/i18n/overrides.js';
const folder = path.resolve(import.meta.dirname, '../src/i18n');
const source = JSON.parse(fs.readFileSync(path.join(folder, 'source-catalog.json'), 'utf8'));
const digits = text => [...text.matchAll(/(?<![A-Za-z])\d+(?:[.,]\d+)*/g)].map(m => m[0]).sort();
const slots = text => [...text.matchAll(/\{\w+\}/g)].map(m => m[0]).sort();
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const technical = text => /<!doctype|<style>|rgba?\(|#[0-9a-f]{3,8}\b|\dpx\b|https?:|^\/|^--|^\[Aswenna Dev/i.test(text);
const report = {};
for (const language of ['si', 'ta']) {
  const file = path.join(folder, language + '.json');
  const dictionary = JSON.parse(fs.readFileSync(file, 'utf8'));
  const manual = new Map(overrides.map(row => [row[0], row[language === 'si' ? 1 : 2]]));
  const retained = [];
  for (const key of Object.keys(source)) {
    if (manual.has(key)) { dictionary[key] = manual.get(key); continue; }
    const value = dictionary[key];
    let reason;
    if (technical(key)) reason = 'technical_literal';
    else if (!value?.trim()) reason = 'missing';
    else if (!same(slots(key), slots(value))) reason = 'placeholders';
    else if (!same(digits(key), digits(value)) || /8712\d{3,}/.test(value)) reason = 'numeric_fidelity';
    else if (['USD', 'LKR', 'kg/ha', 'kg/ac', 'kg/acre', 'kg/m2', 'NPK', 'TSP', 'MOP', 'WAP', 'WAT'].some(unit => key.includes(unit) && !value.includes(unit))) reason = 'unit_or_code';
    else if (value === key) reason = 'original_or_literal';
    if (reason) { dictionary[key] = key; retained.push({ key, reason }); }
  }
  fs.writeFileSync(file, JSON.stringify(dictionary, null, 2) + '\n');
  report[language] = retained;
  console.log(language, 'retained English entries:', retained.length);
}
fs.writeFileSync(path.join(folder, 'translation-review.json'), JSON.stringify(report, null, 2) + '\n');
