const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const path = require('path');

const artifactDir = "C:\\Users\\MSI\\.gemini\\antigravity-ide\\brain\\b4679f88-f9de-4c34-9b76-4d9bc2de8b58";

async function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, res => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => resolve(JSON.parse(data)));
    }).on('error', reject);
  });
}

async function runSession() {
  const edge = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
  const port = 9560;

  const proc = spawn(edge, [
    '--headless=new',
    '--disable-gpu',
    `--remote-debugging-port=${port}`,
    'about:blank'
  ]);

  await new Promise(r => setTimeout(r, 1500));

  const tabs = await getJson(`http://127.0.0.1:${port}/json`);
  const pageTab = tabs.find(t => t.type === 'page') || tabs[0];
  const ws = new globalThis.WebSocket(pageTab.webSocketDebuggerUrl);

  let msgId = 1;
  const callbacks = new Map();

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.id && callbacks.has(msg.id)) {
      const cb = callbacks.get(msg.id);
      callbacks.delete(msg.id);
      if (msg.error) cb.reject(msg.error);
      else cb.resolve(msg.result);
    }
  };

  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = msgId++;
    callbacks.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });

  await new Promise(r => ws.onopen = r);

  await send('Page.enable');
  await send('Runtime.enable');
  await send('DOM.enable');

  const evalInBrowser = async (code) => {
    const res = await send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true });
    if (res.exceptionDetails) {
      throw new Error(`Eval error: ${JSON.stringify(res.exceptionDetails)}`);
    }
    return res.result?.value;
  };

  const setViewport = async (width, height, isMobile = false) => {
    await send('Emulation.setDeviceMetricsOverride', {
      width,
      height,
      deviceScaleFactor: 1,
      mobile: isMobile
    });
  };

  const capture = async (name) => {
    await new Promise(r => setTimeout(r, 600));
    const screenshot = await send('Page.captureScreenshot', { format: 'png' });
    const buffer = Buffer.from(screenshot.data, 'base64');
    const outPath = path.join(artifactDir, `${name}.png`);
    fs.writeFileSync(outPath, buffer);
    console.log(`Saved screenshot: ${outPath} (${Math.round(buffer.length / 1024)} KB)`);
  };

  try {
    console.log('Navigating to http://localhost:5173/?nosplash=1&tab=journey ...');
    await send('Page.navigate', { url: 'http://localhost:5173/?nosplash=1&tab=journey' });
    await new Promise(r => setTimeout(r, 2500));

    // Initialize Store
    await evalInBrowser(`
      window.__journeyStore.getState().setCrop('Red Onion');
      window.__journeyStore.getState().setDistrict('Jaffna');
      window.__journeyStore.getState().setZone('dry');
      window.__journeyStore.getState().setIrrigation('irrigated');
      window.__journeyStore.getState().setPlantingDate('2026-10-15');
    `);

    // --- Test Case 19: Stage 7 Water & Weather Desktop ---
    console.log('\nCapturing test case: 19_stage7_water_weather_desktop');
    await setViewport(1440, 950, false);
    await evalInBrowser(`window.__journeyStore.getState().setStage(7);`);
    await new Promise(r => setTimeout(r, 800));
    await capture('19_stage7_water_weather_desktop');

    // --- Test Case 20: Stage 8 Protect (IPM) Desktop ---
    console.log('\nCapturing test case: 20_stage8_protect_ipm_desktop');
    await evalInBrowser(`window.__journeyStore.getState().setStage(8);`);
    await new Promise(r => setTimeout(r, 800));
    await capture('20_stage8_protect_ipm_desktop');

    // --- Test Case 21: Stage 9 Harvest Window Desktop ---
    console.log('\nCapturing test case: 21_stage9_harvest_window_desktop');
    await evalInBrowser(`window.__journeyStore.getState().setStage(9);`);
    await new Promise(r => setTimeout(r, 800));
    await capture('21_stage9_harvest_window_desktop');

    // --- Test Case 22: Stage 10 Sell & Profit Economics Desktop ---
    console.log('\nCapturing test case: 22_stage10_sell_profit_desktop');
    await evalInBrowser(`window.__journeyStore.getState().setStage(10);`);
    await new Promise(r => setTimeout(r, 1000));
    await capture('22_stage10_sell_profit_desktop');

    // --- Test Case 23: Stage 11 Summary Roadmap Desktop ---
    console.log('\nCapturing test case: 23_stage11_summary_roadmap_desktop');
    await evalInBrowser(`window.__journeyStore.getState().setStage(11);`);
    await new Promise(r => setTimeout(r, 800));
    await capture('23_stage11_summary_roadmap_desktop');

    // --- Test Case 24: Stage 11 Summary Mobile ---
    console.log('\nCapturing test case: 24_stage11_summary_mobile');
    await setViewport(390, 844, true);
    await new Promise(r => setTimeout(r, 600));
    await capture('24_stage11_summary_mobile');

    console.log('\nAll Phase 3 & Phase 4 test cases captured successfully!');
  } finally {
    ws.close();
    proc.kill();
  }
}

runSession().catch(err => {
  console.error('Session failed:', err);
  process.exit(1);
});
