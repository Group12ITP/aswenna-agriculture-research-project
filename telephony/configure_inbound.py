"""Render a private IP-authenticated SIP trunk for one public Aswanna number."""
import argparse
from ipaddress import ip_network
from pathlib import Path
import re


def inbound_config(did, peers, transport, trusted_caller_id=False):
    if not re.fullmatch(r'\+?[0-9]{7,15}', did):
        raise ValueError('Use the exact numeric DID supplied in the SIP request URI')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', transport):
        raise ValueError('Use the name of the configured carrier transport')
    networks = [ip_network(peer, strict=False) for peer in peers]
    if not networks or any(net.prefixlen < (24 if net.version == 4 else 64) or net.is_unspecified for net in networks):
        raise ValueError('Specify individual provider addresses or their narrowly scoped networks')

    pjsip = f'''[aswanna-carrier]
type=endpoint
transport={transport}
context=aswanna-carrier-in
identify_by=ip
disallow=all
allow=ulaw,alaw
direct_media=no
rtp_symmetric=yes
force_rport=yes
trust_id_inbound={'yes' if trusted_caller_id else 'no'}

[aswanna-carrier-identify]
type=identify
endpoint=aswanna-carrier
match={','.join(str(net) for net in networks)}
'''
    extensions = f'''[aswanna-carrier-in]
exten => {did},1,Set(ASWANNA_WHATSAPP_TRUSTED={int(trusted_caller_id)})
 same => n,Goto(aswanna-advisory,s,1)
'''
    return pjsip, extensions


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--did', required=True, help='Exact Request-URI number from the provider')
    parser.add_argument('--peer', action='append', required=True, help='Provider SIP source IP or narrowly scoped CIDR')
    parser.add_argument('--transport', required=True, help='Existing PJSIP transport name for this provider')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--trusted-caller-id', action='store_true', help='Enable follow-ups for verified carrier-supplied caller IDs')
    options = parser.parse_args()
    try:
        pjsip, extensions = inbound_config(options.did, options.peer, options.transport, options.trusted_caller_id)
    except ValueError as error:
        parser.error(str(error))
    options.output.mkdir(parents=True, exist_ok=True)
    (options.output / 'aswanna-carrier.pjsip.conf').write_text(pjsip, encoding='utf-8')
    (options.output / 'aswanna-carrier.extensions.conf').write_text(extensions, encoding='utf-8')
