const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const temp = path.resolve(root, '../.runtime/aswanna-tests');
fs.mkdirSync(temp, { recursive: true });
let failed = false;
for (const workspace of ['server', 'client']) {
  const result = spawnSync(process.execPath, [process.env.npm_execpath, 'test', `--workspace=${workspace}`], {
    cwd: root, stdio: 'inherit', env: { ...process.env, TMP: temp, TEMP: temp },
  });
  console.log(`${workspace} test exit code: ${result.status}`);
  if (result.status !== 0) failed = true;
}
process.exitCode = failed ? 1 : 0;
