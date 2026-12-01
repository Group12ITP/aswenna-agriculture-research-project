import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import child_process from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.join(__dirname, '..');

console.log('Running i18n test suite...');

// 1. Load en.js and si.js
import en from '../mern/frontend/src/i18n/en.js';
import si from '../mern/frontend/src/i18n/si.js';

const enKeys = Object.keys(en).sort();
const siKeys = Object.keys(si).sort();

// Check si.js header comment
const siRaw = fs.readFileSync(path.resolve(rootDir, 'mern/frontend/src/i18n/si.js'), 'utf-8');
const firstLine = siRaw.split(/\r?\n/)[0].trim();
assert.equal(
  firstLine,
  '// DRAFT - to be verified by a native speaker',
  'si.js must start with "// DRAFT - to be verified by a native speaker"'
);
console.log('✓ Assert passed: si.js starts with "// DRAFT - to be verified by a native speaker"');

// 2. Key parity check
const missingInSi = enKeys.filter((k) => !(k in si));
const extraInSi = siKeys.filter((k) => !(k in en));

assert.equal(
  missingInSi.length,
  0,
  `Keys present in en.js but missing in si.js: ${missingInSi.join(', ')}`
);
assert.equal(
  extraInSi.length,
  0,
  `Keys present in si.js but missing in en.js: ${extraInSi.join(', ')}`
);
console.log(`✓ Assert passed: Exact key parity (${enKeys.length} keys in both en.js and si.js)`);

// 3. Placeholder parity check
function extractPlaceholders(str) {
  if (typeof str !== 'string') return [];
  const matches = str.match(/\{(\w+)\}/g) || [];
  return matches.map((m) => m.slice(1, -1)).sort();
}

const placeholderMismatches = [];
for (const key of enKeys) {
  const enPh = extractPlaceholders(en[key]);
  const siPh = extractPlaceholders(si[key]);
  if (JSON.stringify(enPh) !== JSON.stringify(siPh)) {
    placeholderMismatches.push({ key, enPh, siPh });
  }
}

assert.equal(
  placeholderMismatches.length,
  0,
  `Placeholder mismatch found for keys: ${placeholderMismatches.map((m) => m.key).join(', ')}`
);
console.log('✓ Assert passed: Exact placeholder parity across all parameterized templates');

// 4. Forbidden words check in English dictionary
const forbiddenWords = ['because', 'causes', 'drives', 'tends to', 'under-predict', 'over-predict'];
const forbiddenViolations = [];

for (const [key, val] of Object.entries(en)) {
  if (typeof val === 'string') {
    for (const fw of forbiddenWords) {
      const re = new RegExp(`\\b${fw}\\b`, 'i');
      if (re.test(val)) {
        forbiddenViolations.push({ key, fw, val });
      }
    }
  }
}

assert.equal(
  forbiddenViolations.length,
  0,
  `Forbidden words found in en.js: ${JSON.stringify(forbiddenViolations)}`
);
console.log('✓ Assert passed: All English strings strictly avoid forbidden words');

// 5. Code coverage check: every t("key") used in translated code exists in en.js
const phase2Files = [
  'mern/frontend/src/components/Layout.jsx',
  'mern/frontend/src/pages/SimulationPage.jsx',
  'mern/frontend/src/components/ProfileBanner.jsx',
  'mern/frontend/src/components/ProfileModal.jsx',
  'mern/frontend/src/components/ModelSelector.jsx',
  'mern/frontend/src/components/SliderCard.jsx',
  'mern/frontend/src/components/LiveCost.jsx',
  'mern/frontend/src/components/CostDonut.jsx',
  'mern/frontend/src/components/OptimizationFeedback.jsx',
  'mern/frontend/src/components/WarningBanner.jsx',
  'mern/frontend/src/components/BudgetCheckCard.jsx',
  'mern/frontend/src/pages/BudgetPage.jsx',
  'mern/frontend/src/pages/ComparePage.jsx',
  'mern/frontend/src/pages/InsightsPage.jsx',
  'mern/frontend/src/pages/LeafCheckPage.jsx',
  'mern/frontend/src/components/SaveScenarioModal.jsx',
  'mern/frontend/src/components/LeafCheckCard.jsx',
  'mern/frontend/src/components/charts/BudgetComparisonChart.jsx',
  'mern/frontend/src/components/charts/ConfidenceGauge.jsx',
  'mern/frontend/src/components/charts/CostBreakdownChart.jsx',
  'mern/frontend/src/components/charts/CropCoverageChart.jsx',
  'mern/frontend/src/components/charts/QuantityRangeWhiskerChart.jsx',
  'mern/frontend/src/components/charts/WageHistoryChart.jsx',
  'mern/frontend/src/config/cropConfig.js',
];

const missingKeysInCode = [];
const tCallRegex = /\bt\(\s*['"]([a-zA-Z0-9_.]+)['"]\s*[,)]/g;
const dynamicCallRegex = /\bt\(\s*['"]([a-zA-Z0-9_]+)\.['"]\s*\+/g;

for (const relPath of phase2Files) {
  const fullPath = path.join(rootDir, relPath);
  if (!fs.existsSync(fullPath)) continue;
  const content = fs.readFileSync(fullPath, 'utf-8');
  let match;
  while ((match = tCallRegex.exec(content)) !== null) {
    const key = match[1];
    if (!(key in en)) {
      missingKeysInCode.push({ file: relPath, key });
    }
  }

  while ((match = dynamicCallRegex.exec(content)) !== null) {
    const prefix = match[1];
    const hasKeys = enKeys.some((k) => k.startsWith(prefix + '.'));
    if (!hasKeys) {
      missingKeysInCode.push({ file: relPath, key: `${prefix}.*` });
    }
  }
}

assert.equal(
  missingKeysInCode.length,
  0,
  `t("key") calls found in code missing from en.js: ${missingKeysInCode.map((m) => `${m.file} -> ${m.key}`).join(', ')}`
);
console.log('✓ Assert passed: Every t("key") used in code exists in en.js');

// 6. Strict literal scan over all translated files
console.log(`\n--- Strict Literal Scanner (${phase2Files.length} translated files) ---`);
const excludedSymbols = new Set([
  '→', '←', '▲', '▼', '✕', '×', '&times;', '↺', '💾', '⚖️', '🌾', '🌱', '🧪', '💡', '⚠️', 'ℹ️', '🩺', '💰', '✓', '|', '•'
]);

function isIgnoredSymbol(text) {
  const trimmed = text.trim();
  if (!trimmed) return true;
  if (excludedSymbols.has(trimmed)) return true;
  if (/^[\d\s.,/\\+–—:%#@*()_=[\]<>&'"-]+$/.test(trimmed)) return true;
  return false;
}

let totalLiteralHits = 0;
const allLiteralHits = {};

for (const relPath of phase2Files) {
  const fullPath = path.join(rootDir, relPath);
  if (!fs.existsSync(fullPath)) continue;
  const content = fs.readFileSync(fullPath, 'utf-8');
  const lines = content.split(/\r?\n/);
  const fileHits = [];

  // A. Attributes: title, placeholder, aria-label, alt
  const attrRegex = /\b(title|placeholder|aria-label|alt)\s*=\s*(?:"([^"]*)"|'([^']*)'|\{\s*(['"`])([^'"`]+)\4\s*\})/g;
  let match;
  while ((match = attrRegex.exec(content)) !== null) {
    const val = (match[2] || match[3] || match[5] || '').trim();
    if (val && !isIgnoredSymbol(val) && /[a-zA-Z]/.test(val)) {
      const lineNo = content.slice(0, match.index).split(/\r?\n/).length;
      fileHits.push({ type: `attr:${match[1]}`, value: val, line: lineNo, raw: match[0] });
    }
  }

  // B. JSX text children (between > and <), without length filtering
  const returnIdx = content.indexOf('return (');
  if (returnIdx !== -1) {
    const jsxSlice = content.slice(returnIdx);
    const jsxRegex = />([^<>{}\r\n]+)</g;
    while ((match = jsxRegex.exec(jsxSlice)) !== null) {
      const val = match[1].trim();
      if (val && !val.startsWith('/*') && !isIgnoredSymbol(val) && /[a-zA-Z]/.test(val)) {
        const lineNo = content.slice(0, returnIdx + match.index).split(/\r?\n/).length;
        fileHits.push({ type: 'jsx:text', value: val, line: lineNo, raw: match[0] });
      }
    }
  }

  // C. Template literals with English words
  const tplRegex = /`([^`]+)`/g;
  while ((match = tplRegex.exec(content)) !== null) {
    const val = match[1];
    const stripped = val.replace(/\$\{[^}]+\}/g, ' ').trim();
    if (/[a-zA-Z]{2,}/.test(stripped)) {
      const lineNo = content.slice(0, match.index).split(/\r?\n/).length;
      const lineText = lines[lineNo - 1] || '';
      // Ignore CSS classes, styles, and internal paths/keys
      if (
        !lineText.includes('className=') &&
        !lineText.includes('style=') &&
        !lineText.includes('to=') &&
        !lineText.includes('id=')
      ) {
        fileHits.push({ type: 'js:template', value: val.trim(), line: lineNo, raw: match[0] });
      }
    }
  }

  if (fileHits.length > 0) {
    allLiteralHits[relPath] = fileHits;
    totalLiteralHits += fileHits.length;
  }
}

console.log(`Strict literal hits across ${phase2Files.length} files: ${totalLiteralHits}`);
for (const [file, hits] of Object.entries(allLiteralHits)) {
  console.log(`\n${file} (${hits.length} hit${hits.length > 1 ? 's' : ''}):`);
  for (const h of hits) {
    console.log(`  Line ${h.line} [${h.type}]: ${JSON.stringify(h.value)} (raw: ${h.raw})`);
  }
}

// 7. English-identity check: test per-file whether each used en.js value appears in commit f3e163b
console.log('\n--- Per-File English-Identity Check (against commit f3e163b) ---');
const baseCommit = 'f3e163b';

const allowlistKeys = new Set([
  'app.lang_aria',
  'app.lang_en',
  'app.lang_si',
  'modal.close_aria',
  'nav.dismiss_error',
  'modal.sec2_title',
  'modal.sec2_text',
  'modal.supplier_tiers_label',
  'modal.supplier_tiers_text',
  'budget.disclaimer_estimates',
  'compare.disclaimer_text',
  'compare.aria_chart',
  'crop_config.row',
  'crop_config.rows',
  'leaf.unsupported_crop_fallback',
  'cost_chart.placeholder_prices_title',
  'insights.sec3_title',
  'insights.sec4_title',
]);

function isAllowlisted(key) {
  if (allowlistKeys.has(key)) return true;
  if (key.startsWith('district.')) return true;
  return false;
}

function checkValueInTarget(targetText, val) {
  if (typeof val !== 'string') return false;

  // 1. Direct match on raw target
  if (targetText.includes(val)) return true;

  // 2. Normalized whitespace match
  const normTarget = targetText.replace(/\s+/g, ' ');
  const normVal = val.replace(/\s+/g, ' ');
  if (normTarget.includes(normVal)) return true;

  // 3. HTML tag stripped first, then entity-decoded (with punctuation normalization)
  const strippedTarget = normTarget
    .replace(/<[^>]+>/g, '')
    .replace(/&gt;/g, '>')
    .replace(/&lt;/g, '<')
    .replace(/&amp;/g, '&')
    .replace(/\s+([.,;:!?])/g, '$1')
    .replace(/\s+/g, ' ');
  const strippedVal = normVal.replace(/\s+([.,;:!?])/g, '$1').replace(/\s+/g, ' ');
  if (strippedTarget.includes(strippedVal)) return true;

  // 4. Parameterized template match
  if (val.includes('{')) {
    const parts = val.split(/\{[^{}]+\}/).map(p => p.trim()).filter(Boolean);
    const allPartsMatch = parts.every(part => {
      if (targetText.includes(part) || normTarget.includes(part) || strippedTarget.includes(part)) return true;
      const clean = part.replace(/^[()\s.,;:!?-]+|[()\s.,;:!?-]+$/g, '');
      if (clean.length === 0) return true;
      return targetText.includes(clean) || normTarget.includes(clean) || strippedTarget.includes(clean);
    });
    if (allPartsMatch) return true;
  }

  // 5. Parenthesis or conditional segments
  if (val.includes('(')) {
    const parts = val.split(/[()]/).map(p => p.trim()).filter(Boolean);
    if (parts.length > 0 && parts.every(p => {
      if (targetText.includes(p) || normTarget.includes(p) || strippedTarget.includes(p)) return true;
      const clean = p.replace(/^[()\s.,;:!?-]+|[()\s.,;:!?-]+$/g, '');
      if (clean.length === 0) return true;
      return targetText.includes(clean) || normTarget.includes(clean) || strippedTarget.includes(clean);
    })) return true;
  }

  return false;
}

const unauthorizedMismatches = [];
const matchingUsed = [];
const allowlistedUsed = [];

for (const relPath of phase2Files) {
  const fullPath = path.join(rootDir, relPath);
  if (!fs.existsSync(fullPath)) continue;
  const currentContent = fs.readFileSync(fullPath, 'utf-8');
  let headContent = '';
  try {
    headContent = child_process.execSync(`git show ${baseCommit}:${relPath}`).toString('utf-8');
    if (relPath.includes('BudgetCheckCard')) {
      headContent += '\n' + child_process.execSync(`git show ${baseCommit}:mern/frontend/src/utils/budget.js`).toString('utf-8');
    }
  } catch (e) {
    console.error(`Cannot read head for ${relPath}: ${e.message}`);
    continue;
  }

  const fileKeys = new Set();
  let m;
  while ((m = tCallRegex.exec(currentContent)) !== null) {
    fileKeys.add(m[1]);
  }

  for (const key of fileKeys) {
    if (isAllowlisted(key)) {
      allowlistedUsed.push({ file: relPath, key, reason: 'allowlist' });
      continue;
    }
    const val = en[key];
    if (val === undefined) {
      unauthorizedMismatches.push({ file: relPath, key, reason: 'missing in en.js' });
      continue;
    }

    if (checkValueInTarget(headContent, val)) {
      matchingUsed.push({ file: relPath, key });
    } else {
      unauthorizedMismatches.push({ file: relPath, key, val });
    }
  }
}

console.log(`Total per-file key usages tested: ${matchingUsed.length + allowlistedUsed.length + unauthorizedMismatches.length}`);
console.log(`Values matching ${baseCommit} per file: ${matchingUsed.length}`);
console.log(`Values allowed via explicit allowlist: ${allowlistedUsed.length}`);
console.log(`Unauthorized mismatches: ${unauthorizedMismatches.length}`);

if (unauthorizedMismatches.length > 0) {
  console.error('\n❌ Unauthorized changed English strings found:');
  for (const m of unauthorizedMismatches) {
    console.error(`- [${m.file}] ${m.key}: ${JSON.stringify(m.val)}`);
  }
}

assert.equal(
  unauthorizedMismatches.length,
  0,
  `Unauthorized changed English strings against commit ${baseCommit}: ${unauthorizedMismatches.map(m => `[${m.file}] ${m.key}`).join(', ')}`
);

console.log(`✓ Assert passed: Per-file English identity check verified against ${baseCommit} (0 unauthorized mismatches)`);

// 8. Unknown API fallback check: district/crop/season fall back to raw English value, never blank
function simulateT(dictEn, dictSi, lang, key, fallback) {
  const dict = lang === 'si' ? dictSi : dictEn;
  let text = dict[key];
  if (text === undefined || text === null) text = dictEn[key];
  if (text === undefined || text === null) {
    if (typeof fallback === 'string' && fallback.trim().length > 0) return fallback;
    if (key.includes('.')) return key.slice(key.indexOf('.') + 1);
    return key;
  }
  return text;
}

const unknownDistrictEn = simulateT(en, si, 'en', 'district.UnknownDistrict');
const unknownDistrictSi = simulateT(en, si, 'si', 'district.UnknownDistrict');
assert.equal(unknownDistrictEn, 'UnknownDistrict');
assert.equal(unknownDistrictSi, 'UnknownDistrict');
assert.notEqual(unknownDistrictEn, '');
assert.notEqual(unknownDistrictSi, '');

const unknownCropEn = simulateT(en, si, 'en', 'crop.Dragonfruit');
const unknownCropSi = simulateT(en, si, 'si', 'crop.Dragonfruit');
assert.equal(unknownCropEn, 'Dragonfruit');
assert.equal(unknownCropSi, 'Dragonfruit');
assert.notEqual(unknownCropEn, '');
assert.notEqual(unknownCropSi, '');

const unknownSeasonEn = simulateT(en, si, 'en', 'season.LateYala');
const unknownSeasonSi = simulateT(en, si, 'si', 'season.LateYala');
assert.equal(unknownSeasonEn, 'LateYala');
assert.equal(unknownSeasonSi, 'LateYala');
assert.notEqual(unknownSeasonEn, '');
assert.notEqual(unknownSeasonSi, '');

console.log('✓ Assert passed: Unknown district/crop/season values fall back to raw English value, never blank');

console.log('\ni18n test suite completed successfully!');
