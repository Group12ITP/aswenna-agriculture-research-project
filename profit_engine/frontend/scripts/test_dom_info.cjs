const { spawn } = require('child_process');
const http = require('http');

async function test() {
  const edge = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
  const port = 9590;
  const proc = spawn(edge, ['--headless=new', '--disable-gpu', '--remote-debugging-port=' + port, 'http://localhost:5173/?nosplash=1&tab=journey']);
  await new Promise(r => setTimeout(r, 2500));
  const tabs = await new Promise(res => http.get('http://127.0.0.1:' + port + '/json', r => {
    let d = ''; r.on('data', c => d += c); r.on('end', () => res(JSON.parse(d)));
  }));
  const ws = new globalThis.WebSocket(tabs[0].webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.method === 'Runtime.consoleAPICalled') {
      console.log(`[BROWSER CONSOLE ${msg.params.type}]:`, msg.params.args.map(a => a.value || a.description).join(' '));
    }
    if (msg.method === 'Runtime.exceptionThrown') {
      console.error(`[BROWSER EXCEPTION]:`, msg.params.exceptionDetails.text, msg.params.exceptionDetails.exception?.description);
    }
  };

  await new Promise(resolve => {
    ws.send(JSON.stringify({ id: 10, method: 'Runtime.enable' }));
    ws.send(JSON.stringify({ id: 11, method: 'Page.enable' }));
    setTimeout(resolve, 500);
  });

  const res = await new Promise(resolve => {
    ws.send(JSON.stringify({
      id: 1,
      method: 'Runtime.evaluate',
      params: {
        expression: `(() => {
          return {
            title: document.title,
            bodySnippet: document.body.innerHTML.substring(0, 500),
            scripts: Array.from(document.querySelectorAll('script')).map(s => s.src || s.textContent.substring(0, 50))
          };
        })()`,
        returnByValue: true
      }
    }));
    const handler = e => {
      const msg = JSON.parse(e.data);
      if (msg.id === 1) {
        ws.removeEventListener('message', handler);
        resolve(msg.result?.result?.value);
      }
    };
    ws.addEventListener('message', handler);
  });

  console.log('DOM Info:', res);
  await new Promise(r => setTimeout(r, 1000));
  ws.close();
  proc.kill();
}

test().catch(console.error);
