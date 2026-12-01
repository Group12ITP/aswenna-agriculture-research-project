"""Authenticated caller metadata and signed WhatsApp delivery notifications."""
import asyncio
import hashlib
import hmac
import json
import re
from urllib.parse import parse_qs
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse

from profit_engine.call_followup import FollowupSettings, FollowupStore, caller_number

router = APIRouter(prefix='/api/call-followup', tags=['Aswanna call follow-ups'])


def settings(live_only=False):
    try:
        current = FollowupSettings.load()
    except ValueError:
        raise HTTPException(503, 'Call follow-ups are unavailable.') from None
    if current.mode == 'off' or (live_only and current.mode != 'live'):
        raise HTTPException(404, 'Call follow-ups are disabled.')
    return current


def matches(value, secret):
    return bool(secret) and hmac.compare_digest(value.encode(), secret.encode())


async def bounded_body(request, limit):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise HTTPException(413, 'Request is too large.')
        body.extend(chunk)
    return bytes(body)


def canonical_id(value):
    try:
        parsed = str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        return None
    return parsed if parsed == value else None


@router.post('/caller', status_code=204, include_in_schema=False)
async def register_caller(request: Request):
    current = settings()
    if not matches(request.headers.get('authorization', ''), 'Bearer ' + current.metadata_token):
        raise HTTPException(401, 'Call metadata credentials required.')
    try:
        fields = parse_qs((await bounded_body(request, 512)).decode('ascii'), strict_parsing=True, max_num_fields=3)
        key, caller = fields['call_id'], fields['caller']
        keypad = fields.get('keypad', ['0'])
        if len(key) != 1 or len(caller) != 1 or keypad not in (['0'], ['1']) or fields.keys() - {'call_id', 'caller', 'keypad'}:
            raise ValueError
    except (KeyError, ValueError):
        raise HTTPException(400, 'Invalid call metadata.') from None
    call_id, number = canonical_id(key[0]), caller_number(caller[0])
    if not call_id or not number:
        raise HTTPException(400, 'Invalid call identifier or caller number.')
    if current.mode == 'live' and keypad != ['1']:
        raise HTTPException(400, 'Keypad consent is required for live follow-ups.')
    await asyncio.to_thread(lambda: FollowupStore(current.database).register(call_id, number, keypad=keypad == ['1']))
    return Response(status_code=204)


@router.get('/whatsapp-webhook', include_in_schema=False)
async def webhook_challenge(request: Request):
    current = settings(live_only=True)
    query = request.query_params
    challenge = query.get('hub.challenge', '')
    if query.get('hub.mode') != 'subscribe' or not matches(query.get('hub.verify_token', ''), current.verify_token):
        raise HTTPException(403, 'Webhook verification failed.')
    if not re.fullmatch(r'[0-9]{1,80}', challenge):
        raise HTTPException(400, 'Invalid verification challenge.')
    return PlainTextResponse(challenge)


def objects(value):
    return (item for item in value if isinstance(item, dict)) if isinstance(value, list) else ()


def apply_delivery(current, payload):
    if not isinstance(payload, dict) or payload.get('object') != 'whatsapp_business_account':
        return
    store = FollowupStore(current.database)
    for entry in objects(payload.get('entry')):
        for change in objects(entry.get('changes')):
            value = change.get('value')
            if change.get('field') != 'messages' or not isinstance(value, dict):
                continue
            metadata = value.get('metadata')
            if not isinstance(metadata, dict) or str(metadata.get('phone_number_id')) != current.phone_id:
                continue
            for status in objects(value.get('statuses')):
                provider_id, state = status.get('id'), status.get('status')
                if not isinstance(provider_id, str) or not 0 < len(provider_id) <= 300:
                    continue
                if state not in ('delivered', 'read', 'failed'):
                    continue
                error = next(iter(objects(status.get('errors'))), {})
                code = str(error.get('code', ''))
                store.delivery(provider_id, canonical_id(status.get('biz_opaque_callback_data')), state,
                               int(code) if re.fullmatch(r'[0-9]{1,9}', code) else None)


@router.post('/whatsapp-webhook', include_in_schema=False)
async def whatsapp_webhook(request: Request):
    current = settings(live_only=True)
    body = await bounded_body(request, 1024 * 1024)
    expected = 'sha256=' + hmac.new(current.app_secret.encode(), body, hashlib.sha256).hexdigest()
    if not matches(request.headers.get('x-hub-signature-256', ''), expected):
        raise HTTPException(401, 'Invalid webhook signature.')
    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(400, 'Invalid webhook payload.') from None
    await asyncio.to_thread(apply_delivery, current, payload)
    return Response(status_code=200)
