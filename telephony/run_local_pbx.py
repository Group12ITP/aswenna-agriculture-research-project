"""Configure an isolated Windows-loopback SIP test extension inside Docker."""
import json
import os
import re
import shutil
import socket
from pathlib import Path

CONFIG = Path('/etc/asterisk')
RUNTIME = Path('/run/aswanna-local')
SIP_PORT = 5070


def endpoint(name, password):
    if not re.fullmatch(r'[a-f0-9]{32}', password):
        raise ValueError('Invalid local SIP password')
    return f'''
[{name}]
type=endpoint
transport=local-udp
context=aswanna-local
auth={name}-auth
aors={name}
disallow=all
allow=ulaw
direct_media=no
rtp_symmetric=yes
force_rport=yes
rewrite_contact=yes

[{name}-auth]
type=auth
auth_type=userpass
username={name}
password={password}

[{name}]
type=aor
max_contacts=1
remove_existing=yes
'''


def main():
    credentials = json.loads((RUNTIME / 'accounts.json').read_text(encoding='utf-8-sig'))
    container_address = socket.gethostbyname(socket.gethostname())
    transport = f'''[local-udp]
type=transport
protocol=udp
bind=0.0.0.0:{SIP_PORT}
local_net={container_address}/32
external_signaling_address=127.0.0.1
external_signaling_port={SIP_PORT}
external_media_address=127.0.0.1
'''
    accounts = ''.join(endpoint(user, credentials[user]) for user in ('farmer-test', 'aswanna-officer'))
    (CONFIG / 'pjsip.conf').write_text(transport + accounts, encoding='utf-8')
    (CONFIG / 'extensions.conf').write_text(
        '#include /test/aswanna.conf\n[aswanna-local]\n'
        'exten => 7000,1,Goto(aswanna-advisory,s,1)\n', encoding='utf-8')
    (CONFIG / 'rtp.conf').write_text('[general]\nrtpstart=10020\nrtpend=10029\n', encoding='utf-8')

    clip = RUNTIME / 'aswanna-unavailable.wav'
    if clip.is_file():
        sounds = Path('/usr/share/asterisk/sounds/en')
        sounds.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(clip, sounds / clip.name)

    os.environ['CALL_MEDIA_ADDRESS'] = 'host.docker.internal:9019'
    os.execvp('asterisk', ['asterisk', '-f'])


if __name__ == '__main__':
    main()
