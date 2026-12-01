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
  const port = 9555;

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

  console.log('Navigating to http://localhost:5173/?nosplash=1&tab=journey ...');
  await send('Page.navigate', { url: 'http://localhost:5173/?nosplash=1&tab=journey' });
  await new Promise(r => setTimeout(r, 2500));

  const testCases = [
    // 10. Stage 4 Prepare Land Desktop (Red Onion, Jaffna)
    {
      name: '10_stage4_prepare_land_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setDistrict('Jaffna');
          store.setStage(4);
        })()`);
        await new Promise(r => setTimeout(r, 1200));
      }
    },
    // 11. Stage 4 Prepare Land Mobile
    {
      name: '11_stage4_prepare_land_mobile',
      width: 390,
      height: 844,
      mobile: true,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setStage(4);
        })()`);
        await new Promise(r => setTimeout(r, 1000));
      }
    },
    // 12. Stage 5 Plant & Seeds Desktop (1.0 Acre)
    {
      name: '12_stage5_plant_seeds_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setAcreage(1.0);
          store.setStage(5);
        })()`);
        await new Promise(r => setTimeout(r, 1200));
      }
    },
    // 13. Stage 5 Plant & Seeds Scaled Acreage (2.5 Acres)
    {
      name: '13_stage5_plant_seeds_scaled_acreage',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setAcreage(2.5);
          store.setStage(5);
        })()`);
        await new Promise(r => setTimeout(r, 1200));
      }
    },
    // 14. Stage 6 Feed & Fertilizer Desktop (Dated Timeline & Shopping List)
    {
      name: '14_stage6_feed_fertilizer_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setAcreage(1.0);
          store.setStage(6);
        })()`);
        await new Promise(r => setTimeout(r, 1200));
      }
    },
    // 15. Stage 6 Fertilizer Granules Sprinkling
    {
      name: '15_stage6_feed_fertilizer_sprinkling',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const btn = document.querySelector('.apply-fertilizer-btn');
          if (btn) btn.click();
        })()`);
        await new Promise(r => setTimeout(r, 800));
      }
    },
    // 16. Stage 6 Feed Mobile
    {
      name: '16_stage6_feed_mobile',
      width: 390,
      height: 844,
      mobile: true,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setStage(6);
        })()`);
        await new Promise(r => setTimeout(r, 1000));
      }
    },
    // 17. Stage 4 Paddy Flooded Mud Pad Desktop
    {
      name: '17_stage4_paddy_flooded_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Paddy');
          store.setDistrict('Anuradhapura');
          store.setStage(4);
        })()`);
        await new Promise(r => setTimeout(r, 1200));
      }
    },
    // 18. Stage 6 Polythene Rain Shelter Tunnel Desktop
    {
      name: '18_stage6_polythene_tunnel_desktop',
      width: 1440,
      height: 960,
      setup: async () => {
        await evalInBrowser(`(() => {
          const store = window.__journeyStore.getState();
          store.setCrop('Red Onion');
          store.setScenario('off_season');
          store.setStage(6);
        })()`);
        await new Promise(r => setTimeout(r, 1400));
      }
    }
  ];

  for (const tc of testCases) {
    console.log(`\nCapturing Phase 2 test case: ${tc.name}`);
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
  console.log('\nAll 9 Phase 2 visual test cases captured successfully!');
}

runSession().catch(err => {
  console.error('Capture session error:', err);
  process.exit(1);
});
