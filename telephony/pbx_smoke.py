"""Exercise the shipped dialplan with Asterisk and SIPp inside a disposable container."""
import http.server
import itertools
import os
from pathlib import Path
from queue import Empty, Queue
import re
import socket
import socketserver
import struct
import subprocess
import tempfile
import threading
import time
import wave
from urllib.parse import parse_qs
from uuid import UUID

from configure_inbound import inbound_config

ASTERISK = Path('/etc/asterisk')
TOKEN = 'isolated-pbx-test'
CONFIG = '''
[loopback]
type=transport
protocol=udp
bind=127.0.0.1:5060

[synthetic-caller]
type=endpoint
transport=loopback
context=aswanna-test
disallow=all
allow=ulaw
direct_media=no

[synthetic-caller-ip]
type=identify
endpoint=synthetic-caller
match=127.0.0.2

[aswanna-officer]
type=endpoint
transport=loopback
context=aswanna-test
aors=aswanna-officer
disallow=all
allow=ulaw
direct_media=no

[aswanna-officer]
type=aor
contact=sip:officer@127.0.0.1:5071
'''
RING_ONLY = '''<?xml version="1.0" encoding="UTF-8" ?>
<scenario name="Officer does not answer">
  <recv request="INVITE"/>
  <send><![CDATA[
SIP/2.0 180 Ringing
[last_Via:]
[last_From:]
[last_To:];tag=ringing-officer
[last_Call-ID:]
[last_CSeq:]
Content-Length: 0

]]></send>
  <recv request="CANCEL" timeout="25000"/>
  <send><![CDATA[
SIP/2.0 200 OK
[last_Via:]
[last_From:]
[last_To:];tag=ringing-officer
[last_Call-ID:]
[last_CSeq:]
Content-Length: 0

]]></send>
</scenario>
'''


class RouteRequest(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Authorization') != f'Bearer {TOKEN}':
            self.send_error(401)
            return
        self.server.requests.put(self.server.route)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(self.server.route.encode('ascii'))

    def do_POST(self):
        if self.path != '/caller' or self.headers.get('Authorization') != f'Bearer {TOKEN}':
            self.send_error(401)
            return
        self.server.metadata.put(parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode('ascii')))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


class PhoneMedia(socketserver.StreamRequestHandler):
    def handle(self):
        header = self.rfile.read(3)
        kind, length = struct.unpack('!BH', header)
        assert kind == 1 and length == 16
        call_id = self.rfile.read(length)
        assert len(call_id) == 16
        self.server.identifiers.put(str(UUID(bytes=call_id)))
        if self.server.real_gateway:
            self.forward_greeting(header + call_id)
            return
        self.server.calls.put('fixture')
        # Keep the agent leg open until the SIP caller finishes.
        try:
            for _ in range(75):
                self.wfile.write(struct.pack('!BH', 0x10, 320) + bytes(320))
                time.sleep(.02)
            self.wfile.write(bytes(3))
        except (BrokenPipeError, ConnectionResetError):
            pass

    def forward_greeting(self, hello):
        started = time.monotonic()
        with socket.create_connection((self.server.real_gateway, 9019), timeout=12) as upstream:
            upstream.sendall(hello)
            with upstream.makefile('rb') as stream:
                voiced = 0
                deadline = time.monotonic() + 14
                while time.monotonic() < deadline:
                    header = stream.read(3)
                    if not header:
                        break
                    kind, length = struct.unpack('!BH', header)
                    pcm = stream.read(length)
                    assert kind == 0x10 and len(pcm) == 320
                    try:
                        self.wfile.write(header + pcm)
                    except (BrokenPipeError, ConnectionResetError):
                        break
                    if voiced < 20:
                        if any(pcm):
                            if not voiced:
                                print(f'      First voiced PCM reached AudioSocket in {time.monotonic() - started:.2f}s', flush=True)
                            voiced += 1
                        if voiced == 20:
                            self.server.calls.put('voice')
                assert voiced >= 20, 'The real gateway returned no audible greeting'


def run_fixture(path, running, route, media):
    carrier = os.getenv('CALL_SMOKE_CARRIER') == '1'
    did = '+12025550129'
    carrier_config, carrier_extensions = inbound_config(did, ['127.0.0.3'], 'loopback', True) if carrier else ('', '')
    if carrier:
        carrier_config = carrier_config.replace('identify_by=ip\n', 'identify_by=ip\ndtmf_mode=info\n')
    (ASTERISK / 'pjsip.conf').write_text(CONFIG + carrier_config, encoding='utf-8')
    (ASTERISK / 'extensions.conf').write_text(
        '#include /test/aswanna.conf\n[aswanna-test]\nexten => 7000,1,Goto(aswanna-advisory,s,1)\n' + carrier_extensions,
        encoding='utf-8')
    no_answer = path / 'ring-only.xml'
    no_answer.write_text(RING_ONLY, encoding='utf-8')
    env = {**os.environ, 'CALL_ROUTING_TOKEN': TOKEN,
           'CALL_ROUTING_URL': f'http://127.0.0.1:{route.server_port}/route',
           'CALL_MEDIA_ADDRESS': f'127.0.0.1:{media.server_address[1]}'}
    if carrier:
        keypad_prompt = path / 'consent'
        with wave.open(str(keypad_prompt.with_suffix('.wav')), 'wb') as clip:
            clip.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
            clip.writeframes(bytes(4000))
        env.update(CALL_FOLLOWUP_URL=f'http://127.0.0.1:{route.server_port}/caller', CALL_FOLLOWUP_TOKEN=TOKEN)
        env['CALL_FOLLOWUP_KEYPAD_PROMPT'] = str(keypad_prompt)
    running('asterisk', '-f', '-vvv', env=env, name='asterisk')
    for _ in range(40):
        probe = subprocess.run(['asterisk', '-rx', 'dialplan show 7000@aswanna-test'], capture_output=True, text=True)
        if 'aswanna-advisory,s,1' in probe.stdout:
            break
        time.sleep(.25)
    else:
        raise RuntimeError('Asterisk did not load the test extension')

    caller = ['sipp', '127.0.0.1:5060', '-sn', 'uac', '-s', '7000', '-i', '127.0.0.2',
              '-p', '5070', '-m', '1', '-recv_timeout', '25000']

    if carrier:
        route.route = 'agent'
        scenario = path / 'carrier-caller.xml'
        default = subprocess.run(['sipp', '-sd', 'uac'], capture_output=True, text=True)
        assert default.returncode in (0, 99) and 'sip:sipp@' in default.stdout, 'Unable to dump SIPp caller scenario'
        caller_xml = default.stdout.replace('sip:sipp@', 'sip:+12025550173@')
        bye = re.search(r'<send retrans="500">\s*<!\[CDATA\[\s*BYE .*?\]\]>\s*</send>', caller_xml, re.S)[0]
        info = bye.replace('BYE', 'INFO').replace('Content-Length: 0',
            'Content-Type: application/dtmf-relay\nContent-Length: [len]\n\nSignal=1\nDuration=160')
        caller_xml = caller_xml.replace(bye, bye.replace('CSeq: 2 BYE', 'CSeq: 3 BYE'))
        caller_xml = caller_xml.replace('<pause/>', f'<pause milliseconds="2500"/>\n{info}\n<recv response="200"/>\n<pause/>', 1)
        scenario.write_text(caller_xml, encoding='utf-8')
        trunk = ['sipp', '127.0.0.1:5060', '-sf', str(scenario), '-i', '127.0.0.3',
                 '-p', '5072', '-m', '1', '-recv_timeout', '8000', '-d', '700']
        rejected = subprocess.run([*trunk, '-s', '+12025550128', '-trace_err'], cwd=path,
                                  capture_output=True, text=True, timeout=15)
        errors = ''.join(log.read_text(encoding='utf-8', errors='replace') for log in path.glob('*_errors.log'))
        assert rejected.returncode != 0 and '404 Not Found' in rejected.stdout + rejected.stderr + errors, 'Wrong DID was not rejected'
        assert route.requests.empty() and route.metadata.empty()
        accepted = subprocess.run([*trunk, '-s', did, '-trace_msg'], cwd=path, capture_output=True, text=True, timeout=15)
        assert accepted.returncode == 0, f'Carrier call failed: {accepted.stdout[-3000:]} {accepted.stderr}'
        assert route.requests.get(timeout=2) == 'agent' and media.calls.get(timeout=2) == 'fixture'
        try:
            info_metadata = route.metadata.get(timeout=2)
        except Empty:
            for trace in path.glob('*_messages.log'):
                print(trace.read_text(encoding='utf-8', errors='replace')[-4000:])
            raise AssertionError('The provider keypad choice did not register metadata') from None
        assert info_metadata == {
            'call_id': [media.identifiers.get(timeout=2)], 'caller': ['+12025550173'], 'keypad': ['1'],
        }
        scenario.write_text(caller_xml.replace('Signal=1', 'Signal=2'), encoding='utf-8')
        declined = subprocess.run([*trunk, '-s', did], capture_output=True, text=True, timeout=15)
        assert declined.returncode == 0 and route.requests.get(timeout=2) == 'agent'
        assert media.calls.get(timeout=2) == 'fixture' and route.metadata.empty()
        print('PASS  Trusted carrier DID, matched keypad consent, decline without metadata, and rejection of the wrong DID.', flush=True)
        return

    def call(selected_route, officer_scenario, expect_agent, expected_media='fixture', duration='1000'):
        route.route = selected_route
        officer = running('sipp', *officer_scenario, '-i', '127.0.0.1', '-p', '5071', '-m', '1', name='officer')
        time.sleep(.25)
        result = subprocess.run([*caller, '-d', duration], capture_output=True, text=True, timeout=35)
        assert result.returncode == 0, f'Caller SIP exchange failed: {result.stdout[-3500:]} {result.stderr}'
        assert route.requests.get(timeout=2) == selected_route
        if expect_agent:
            assert media.calls.get(timeout=2) == expected_media, 'Asterisk did not receive the expected agent media'
        else:
            try:
                media.calls.get_nowait()
            except Empty:
                pass
            else:
                raise AssertionError('Asterisk opened the agent socket after the officer answered')
        return officer

    if gateway := os.getenv('CALL_SMOKE_REAL_MEDIA_HOST'):
        media.real_gateway = gateway
        speech = call('agent', ['-sn', 'uas'], expect_agent=True, expected_media='voice', duration='5000')
        assert speech.poll() is None, 'The officer should not receive the voice-only test call'
        print('PASS  Asterisk received actual SinhalaVITS greeting audio from the local voice gateway', flush=True)
        return

    answered = call('officer', ['-sn', 'uas'], expect_agent=False)
    assert answered.wait(timeout=5) == 0, 'The officer did not complete a SIP call'
    print('PASS  available officer answers a SIP call', flush=True)

    paused = call('agent', ['-sn', 'uas'], expect_agent=True)
    assert paused.poll() is None, 'The paused officer should not receive the call'
    paused.terminate()
    paused.wait(timeout=5)
    print('PASS  paused officer goes directly to AudioSocket', flush=True)

    unanswered = call('officer', ['-sf', str(no_answer)], expect_agent=True)
    assert unanswered.wait(timeout=5) == 0, 'The unanswered officer leg did not receive CANCEL'
    print('PASS  unanswered officer leg is cancelled and the agent receives the call', flush=True)

def main():
    from contextlib import ExitStack

    with tempfile.TemporaryDirectory(prefix='aswanna-pbx-') as temp, ExitStack() as stack:
        path = Path(temp)
        names = itertools.count()
        logs = []

        def running(*args, name, **kwargs):
            log_path = path / f'{next(names)}-{name}.log'
            logs.append(log_path)
            with log_path.open('w', encoding='utf-8') as log:
                process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, **kwargs)

            def stop():
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()

            stack.callback(stop)
            return process

        route = stack.enter_context(http.server.ThreadingHTTPServer(('127.0.0.1', 0), RouteRequest))
        route.requests = Queue()
        route.metadata = Queue()
        media = stack.enter_context(socketserver.ThreadingTCPServer(('127.0.0.1', 0), PhoneMedia))
        media.calls = Queue()
        media.identifiers = Queue()
        media.real_gateway = None
        for service in (route, media):
            threading.Thread(target=service.serve_forever, daemon=True).start()
            stack.callback(service.shutdown)
        try:
            run_fixture(path, running, route, media)
        except Exception:
            for log in logs:
                print(f'\n{log.name}\n{log.read_text(encoding="utf-8", errors="replace")[-5500:]}')
            raise


if __name__ == '__main__':
    main()
