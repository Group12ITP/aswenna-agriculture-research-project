const { spawn } = require('child_process');
const http = require('http');

async function test() {
  const edge = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
  const port = 9600;
  const proc = spawn(edge, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${port}`, 'about:blank']);
  await new Promise(r => setTimeout(r, 1200));

  const tabs = await new Promise((resolve, reject) => {
    http.get(`http://127.0.0.1:${port}/json`, res => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => resolve(JSON.parse(data)));
    }).on('error', reject);
  });

  const pageTab = tabs.find(t => t.type === 'page') || tabs[0];
  const ws = new globalThis.WebSocket(pageTab.webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);

  let msgId = 1;
  const send = (method, params = {}) => new Promise(resolve => {
    const id = msgId++;
    const handler = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.id === id) {
        ws.removeEventListener('message', handler);
        resolve(msg.result);
      }
    };
    ws.addEventListener('message', handler);
    ws.send(JSON.stringify({ id, method, params }));
  });

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.method === 'Runtime.consoleAPICalled') {
      console.log(`[BROWSER CONSOLE ${msg.params.type}]:`, msg.params.args.map(a => a.value || a.description).join(' '));
    }
    if (msg.method === 'Runtime.exceptionThrown') {
      console.error(`[BROWSER EXCEPTION]:`, msg.params.exceptionDetails?.text, msg.params.exceptionDetails?.exception?.description);
    }
  };

  await send('Page.enable');
  await send('Runtime.enable');

  console.log('Navigating page to http://localhost:5173/?nosplash=1&tab=journey ...');
  await send('Page.navigate', { url: 'http://localhost:5173/?nosplash=1&tab=journey' });

  // Wait for load
  await new Promise(resolve => {
    const handler = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.method === 'Page.loadEventFired') {
        ws.removeEventListener('message', handler);
        resolve();
      }
    };
    ws.addEventListener('message', handler);
    setTimeout(resolve, 3000); // fallback timeout
  });

  // Additional wait for React hydration
  await new Promise(r => setTimeout(r, 1500));

  const evalRes = await send('Runtime.evaluate', {
    expression: `(() => {
      const store = window.__journeyStore ? window.__journeyStore.getState() : null;
      return {
        hasStore: !!store,
        crop: store?.selectedCrop,
        district: store?.selectedDistrict,
        stage: store?.currentStage,
        status: store?.resolutionStatus,
        candidates: store?.resolutionCandidates?.length,
        hasCalData: !!store?.calendarData,
        calCrop: store?.calendarData?.crop,
        activeTabElement: document.querySelector('.nav-item-btn.active span')?.textContent,
        journeyRootPresent: !!document.querySelector('.journey-page-root'),
        stagesCount: document.querySelectorAll('.milestone-btn').length
      };
    })()`,
    returnByValue: true
  });

  console.log('Page Evaluation Result:', evalRes?.result?.value);

  ws.close();
  proc.kill();
}

test().catch(console.error);
