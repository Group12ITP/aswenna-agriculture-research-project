const { spawn } = require('child_process');
const http = require('http');

async function test() {
  const edge = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
  const port = 9580;
  const proc = spawn(edge, ['--headless=new', '--disable-gpu', '--remote-debugging-port=' + port, 'http://localhost:5173/?nosplash=1&tab=journey']);
  await new Promise(r => setTimeout(r, 2500));
  const tabs = await new Promise(res => http.get('http://127.0.0.1:' + port + '/json', r => {
    let d = ''; r.on('data', c => d += c); r.on('end', () => res(JSON.parse(d)));
  }));
  const ws = new globalThis.WebSocket(tabs[0].webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);

  ws.send(JSON.stringify({
    id: 1,
    method: 'Runtime.evaluate',
    params: {
      expression: `(() => {
        const store = window.__journeyStore ? window.__journeyStore.getState() : null;
        return {
          hasStore: !!store,
          crop: store?.selectedCrop,
          district: store?.selectedDistrict,
          zone: store?.selectedZone,
          status: store?.resolutionStatus,
          hasCalData: !!store?.calendarData,
          calCrop: store?.calendarData?.crop,
          candidatesCount: store?.resolutionCandidates?.length
        };
      })()`,
      returnByValue: true
    }
  }));

  ws.onmessage = e => {
    const msg = JSON.parse(e.data);
    if (msg.id === 1) {
      console.log('Detailed Browser State:', msg.result?.result?.value);
      ws.close();
      proc.kill();
      process.exit(0);
    }
  };
}

test().catch(err => {
  console.error(err);
  process.exit(1);
});
