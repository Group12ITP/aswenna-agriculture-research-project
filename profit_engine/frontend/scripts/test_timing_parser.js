import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { parseTimingText } from '../src/services/timingParser.js';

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
const allDetails = new Set();
for (const f of files) {
  const d = JSON.parse(fs.readFileSync(f, 'utf8'));
  for (const sc of d.scenarios || []) {
    for (const op of sc.operations || []) {
      if (op.details && typeof op.details === 'string') {
        allDetails.add(op.details.trim());
      }
    }
  }
}

const arr = Array.from(allDetails);
console.log('Testing', arr.length, 'distinct details strings:');

let parsedCount = 0;
let failedCount = 0;
const failuresWithWeeks = [];

for (const str of arr) {
  const res = parseTimingText(str);
  if (Array.isArray(res)) {
    parsedCount++;
  } else {
    failedCount++;
    if (/W[1-4]/i.test(str)) {
      failuresWithWeeks.push({ str, res });
    }
  }
}

console.log(`Successfully parsed structured windows: ${parsedCount}`);
console.log(`Safely flagged parseFailed (non-calendar advice or no weeks): ${failedCount}`);
if (failuresWithWeeks.length > 0) {
  console.log('UNEXPECTED FAILURES WITH W[1-4]:', failuresWithWeeks.length);
  failuresWithWeeks.forEach(f => console.log('FAIL:', f.str, 'REASON:', f.res.reason));
} else {
  console.log('All 100% of calendar week strings parsed cleanly without failure!');
}

// Check sample required strings from the prompt:
const promptTests = [
  "Maha Jan W3-W4; Yala May W2-W3",
  "Maha Feb W4-Mar W1",
  "Yala Jun W1-W2, Jun W3-W4, Jul W1-W2"
];
console.log('\n--- Specific brief test cases ---');
for (const pt of promptTests) {
  console.log(pt, '->', JSON.stringify(parseTimingText(pt)));
}
