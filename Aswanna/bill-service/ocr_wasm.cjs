// Local CPU fallback when no native Tesseract executable is installed.
// Language assets must already exist: this process never downloads models.
const fs = require('node:fs');
const path = require('node:path');
const { createWorker } = require('../node_modules/tesseract.js');
const runtime = process.env.ASWANNA_OCR_DATA || path.resolve(__dirname, '../../.runtime/aswanna/ocr');
async function main() {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  for (const language of ['eng', 'sin']) {
    if (!fs.existsSync(path.join(runtime, `${language}.traineddata`))) throw new Error('OCR_ENGINE_MISSING: Run the receipt OCR setup first.');
  }
  const worker = await createWorker(['eng', 'sin'], 1, { langPath: runtime, cachePath: runtime, gzip: false, cacheMethod: 'none' });
  try {
    const { data } = await worker.recognize(Buffer.concat(chunks), {}, { text: true, tsv: true });
    const words = [];
    for (const row of (data.tsv || '').split('\n').slice(1)) {
      const cols = row.split('\t');
      if (cols[0] !== '5' || !cols[11]?.trim()) continue;
      words.push({ text: cols.slice(11).join('\t').trim(), confidence: Number(cols[10]) / 100,
        box: { left: Number(cols[6]), top: Number(cols[7]), width: Number(cols[8]), height: Number(cols[9]) } });
    }
    process.stdout.write(JSON.stringify({ raw_text: data.text || '', words, lang: 'eng+sin', engine: 'tesseract.js-local' }));
  } finally { await worker.terminate(); }
}
main().catch(error => { process.stderr.write(error.message); process.exitCode = 1; });
