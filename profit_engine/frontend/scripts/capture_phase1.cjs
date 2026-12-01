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
  const port = 9550;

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
    const res = await send('Runtime.evaluate', {
      expression: code,
      returnByValue: true,
      awaitPromise: true
    });
    if (res.exceptionDetails) {
      console.error('Eval Exception:', res.exceptionDetails.text, res.exceptionDetails.exception?.description);
    }
    return res.result?.value;
  };

  // Navigate once with ?nosplash=1&tab=journey
  console.log('Navigating to http://localhost:5173/?nosplash=1&tab=journey ...');
  await send('Page.navigate', { url: 'http://localhost:5173/?nosplash=1&tab=journey' });
  await new Promise(r => setTimeout(r, 2500));

  const testCases = [
    // 1. Stage 1 Desktop (Red Onion default)
    {
      name: '01_stage1_choose_crop_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setDistrict('Jaffna');
          store.setStage(1);
        })()`);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 2. Stage 1 Mobile
    {
      name: '02_stage1_choose_crop_mobile',
      width: 390,
      height: 844,
      mobile: true,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setStage(1);
        })()`);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 3. Stage 2 Case A: Red Onion in Jaffna (Dry Zone Verified)
    {
      name: '03_stage2_red_onion_jaffna_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        const res = await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setDistrict('Jaffna');
          store.setStage(2);
          return { crop: store.selectedCrop, district: store.selectedDistrict, zone: store.selectedZone, status: store.resolutionStatus };
        })()`);
        console.log('Case 3 Store State:', res);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 4. Stage 2 Case B: Red Onion in Badulla (Ambiguous Zone Prompt)
    {
      name: '04_stage2_red_onion_badulla_ambiguous',
      width: 1440,
      height: 960,
      setup: async () => {
        const res = await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setDistrict('Badulla');
          store.setStage(2);
          return { crop: store.selectedCrop, district: store.selectedDistrict, status: store.resolutionStatus, candidates: store.resolutionCandidates.length };
        })()`);
        console.log('Case 4 Badulla State:', res);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 5. Stage 2 Case C: Paddy Dry-Intermediate Irrigated
    {
      name: '05_stage2_paddy_dry_irrigated',
      width: 1440,
      height: 960,
      setup: async () => {
        const res = await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Paddy');
          store.setDistrict('Anuradhapura');
          store.setIrrigation('irrigated');
          store.setStage(2);
          return { crop: store.selectedCrop, district: store.selectedDistrict, zone: store.selectedZone, irrigation: store.selectedIrrigation };
        })()`);
        console.log('Case 5 Paddy Irrigated State:', res);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 6. Stage 2 Case D: Paddy Wet Zone (Colombo)
    {
      name: '06_stage2_paddy_wet_zone',
      width: 1440,
      height: 960,
      setup: async () => {
        const res = await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Paddy');
          store.setDistrict('Colombo');
          store.setStage(2);
          return { crop: store.selectedCrop, district: store.selectedDistrict, zone: store.selectedZone };
        })()`);
        console.log('Case 6 Paddy Wet Zone State:', res);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 7. Stage 2 Case E: Tomato (No Calendar Crop)
    {
      name: '07_stage2_tomato_no_calendar',
      width: 1440,
      height: 960,
      setup: async () => {
        const res = await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Tomato');
          store.setDistrict('Kandy');
          store.setStage(2);
          return { crop: store.selectedCrop, district: store.selectedDistrict, status: store.resolutionStatus };
        })()`);
        console.log('Case 7 Tomato No Calendar State:', res);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 8. Stage 3 Desktop: Plan the Season (Year Ring, Maha Window)
    {
      name: '08_stage3_year_ring_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        const res = await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setDistrict('Jaffna');
          store.setSeason('maha');
          store.setStage(3);
          return { crop: store.selectedCrop, stage: store.currentStage, season: store.selectedSeason };
        })()`);
        console.log('Case 8 Year Ring Desktop:', res);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 9. Stage 3 Mobile: Year Ring
    {
      name: '09_stage3_year_ring_mobile',
      width: 390,
      height: 844,
      mobile: true,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setDistrict('Jaffna');
          store.setSeason('maha');
          store.setStage(3);
        })()`);
        await new Promise(r => setTimeout(r, 800));
      }
    }
  ];

  for (const tc of testCases) {
    console.log(`\nCapturing test case: ${tc.name}`);
    await send('Emulation.setDeviceMetricsOverride', {
      width: tc.width || 1440,
      height: tc.height || 960,
      deviceScaleFactor: 1,
      mobile: !!tc.mobile
    });

    await tc.setup();

    const { data } = await send('Page.captureScreenshot', { format: 'png' });
    const outFile = path.join(artifactDir, `${tc.name}.png`);
    fs.writeFileSync(outFile, Buffer.from(data, 'base64'));
    console.log(`Saved screenshot: ${outFile} (${Math.round(data.length / 1024)} KB)`);
  }

  ws.close();
  proc.kill();
  console.log('\nAll 9 visual test cases captured successfully!');
}

runSession().catch(err => {
  console.error('Capture session error:', err);
  process.exit(1);
});
