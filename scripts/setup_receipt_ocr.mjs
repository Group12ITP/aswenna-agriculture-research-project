import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const output = path.join(root, '.runtime/aswanna/ocr');
await fs.mkdir(output, { recursive: true });
for (const language of ['eng', 'sin']) {
  const target = path.join(output, `${language}.traineddata`);
  try { if ((await fs.stat(target)).size > 100000) continue; } catch { /* download below */ }
  const url = `https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/${language}.traineddata`;
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Language download failed: ${language} (${response.status})`);
  const bytes = Buffer.from(await response.arrayBuffer());
  await fs.writeFile(target, bytes);
  console.log(`Installed ${language}: ${bytes.length} bytes`);
}
