import fs from 'node:fs';
import path from 'node:path';
import { overrides } from '../profit_engine/frontend/src/i18n/overrides.js';
const root = path.resolve(import.meta.dirname, '..');
const files = fs.readdirSync(path.join(root, 'profit_engine/frontend/src'), { recursive: true })
  .filter(file => /\.(jsx|js)$/.test(file) && !file.includes('__tests__'));
console.log('JavaScript files:', files.length);
fs.writeFileSync(path.join(root, 'profit_engine/frontend/src/i18n/curated.json'), JSON.stringify(overrides, null, 2));
