"""Private, consented WhatsApp outbox for Aswanna's phone agent."""
import argparse
import asyncio
from contextlib import contextmanager, closing
from dataclasses import dataclass, field
import json
import logging
import os
from pathlib import Path
import re
import sqlite3
import time

import httpx

LOG = logging.getLogger(__name__)
DEFAULT_DB = Path(__file__).resolve().parents[1] / '.runtime/aswanna-call/followups.sqlite3'
SUMMARY_LIMIT = 700
PAYLOAD_TTL = 24 * 3600
RECEIPT_TTL = 7 * PAYLOAD_TTL


def caller_number(value):
    """Accept Sri Lankan national numbers or a provider's explicit international format."""
    value = value.strip()
    if re.fullmatch(r'0[1-9][0-9]{8}', value):
        value = '+94' + value[1:]
    elif value.startswith('00'):
        value = '+' + value[2:]
    elif re.fullmatch(r'94[1-9][0-9]{8}', value):
        value = '+' + value
    if not re.fullmatch(r'\+[1-9][0-9]{7,14}', value):
        return None
    if value.startswith('+94') and not re.fullmatch(r'\+94[1-9][0-9]{8}', value):
        return None
    return value


def merge_answers(answers, text):
    text = ' '.join(text.split())
    if not text or len(text) > SUMMARY_LIMIT or text in answers:
        return
    answers.append(text)
    while len(' '.join(answers)) > SUMMARY_LIMIT:
        del answers[0]


@dataclass(frozen=True)
class FollowupSettings:
    mode: str
    database: Path
    metadata_token: str = field(repr=False)
    version: str = ''
    phone_id: str = ''
    access_token: str = field(default='', repr=False)
    template: str = ''
    language: str = ''
    app_secret: str = field(default='', repr=False)
    verify_token: str = field(default='', repr=False)

    @classmethod
    def load(cls):
        mode = os.getenv('CALL_WHATSAPP_MODE', 'off')
        path = Path(os.getenv('CALL_WHATSAPP_DB', str(DEFAULT_DB))).resolve()
        metadata = os.getenv('CALL_FOLLOWUP_TOKEN', '')
        if mode not in {'off', 'preview', 'live'}:
            raise ValueError('Invalid WhatsApp mode')
        if mode != 'off' and not re.fullmatch(r'[A-Za-z0-9._~-]{32,256}', metadata):
            raise ValueError('A private call metadata token is required')
        settings = cls(mode, path, metadata, *(os.getenv(name, '') for name in (
            'WHATSAPP_GRAPH_VERSION', 'WHATSAPP_PHONE_NUMBER_ID', 'WHATSAPP_ACCESS_TOKEN',
            'WHATSAPP_TEMPLATE_NAME', 'WHATSAPP_TEMPLATE_LANGUAGE', 'WHATSAPP_APP_SECRET',
            'WHATSAPP_WEBHOOK_VERIFY_TOKEN',
        )))
        if mode == 'live' and not (
            re.fullmatch(r'v[0-9]+\.[0-9]+', settings.version)
            and re.fullmatch(r'[0-9]{5,32}', settings.phone_id)
            and settings.access_token
            and re.fullmatch(r'[a-z0-9_]{1,250}', settings.template)
            and re.fullmatch(r'[a-z]{2,3}(?:_[A-Za-z]{2,8})?', settings.language)
            and settings.app_secret and settings.verify_token
        ):
            raise ValueError('Complete the WhatsApp sender, template, and webhook settings')
        return settings


class FollowupStore:
    def __init__(self, path):
        self.path = path
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS call_followups (
                call_id TEXT PRIMARY KEY, recipient TEXT, summary TEXT,
                state TEXT NOT NULL, created REAL NOT NULL, due REAL NOT NULL,
                expires REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
                consented REAL, provider_id TEXT UNIQUE, provider_code INTEGER
            )''')
        path.chmod(0o600)

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA secure_delete = ON')
            yield db

    @staticmethod
    def prune(db, now):
        db.execute("""UPDATE call_followups SET state='expired', recipient=NULL, summary=NULL
            WHERE state IN ('awaiting', 'preview', 'queued') AND expires <= ?""", (now,))
        db.execute("""UPDATE call_followups SET state='uncertain', recipient=NULL, summary=NULL
            WHERE state='sending' AND due <= ?""", (now,))
        db.execute('DELETE FROM call_followups WHERE created <= ?', (now - RECEIPT_TTL,))

    def register(self, call_id, recipient, keypad=False):
        now = time.time()
        with self.connect() as db:
            self.prune(db, now)
            db.execute('''INSERT INTO call_followups (call_id, recipient, state, created, due, expires, consented)
                VALUES (?, ?, 'awaiting', ?, ?, ?, ?) ON CONFLICT(call_id) DO NOTHING''',
                (call_id, recipient, now, now, now + 45 * 60, now if keypad else None))

    def permission(self, call_id):
        with self.connect() as db:
            row = db.execute("SELECT consented FROM call_followups WHERE call_id=? AND state='awaiting' AND expires>?",
                             (call_id, time.time())).fetchone()
        return None if row is None else 'keypad' if row['consented'] is not None else 'voice'

    def close_call(self, call_id, mode, consented, summary):
        now = time.time()
        with self.connect() as db:
            if mode in {'preview', 'live'} and consented and 0 < len(summary) <= SUMMARY_LIMIT:
                state = 'preview' if mode == 'preview' else 'queued'
                db.execute("""UPDATE call_followups SET state=?, summary=?, consented=COALESCE(consented, ?), due=?, expires=?
                    WHERE call_id=? AND state='awaiting' AND expires>? AND (?='preview' OR consented IS NOT NULL)""",
                    (state, summary, now, now, now + PAYLOAD_TTL, call_id, now, mode))
            else:
                db.execute("UPDATE call_followups SET state='discarded', recipient=NULL WHERE call_id=? AND state='awaiting'", (call_id,))

    def claim(self):
        now = time.time()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            self.prune(db, now)
            return db.execute("""UPDATE call_followups SET state='sending', due=?, attempts=attempts+1
                WHERE call_id=(SELECT call_id FROM call_followups WHERE state='queued' AND due<=? ORDER BY due LIMIT 1)
                RETURNING call_id, recipient, summary, attempts""", (now + 120, now)).fetchone()

    def outcome(self, call_id, state, provider_id=None, provider_code=None, delay=0):
        with self.connect() as db:
            if state == 'queued':
                db.execute("UPDATE call_followups SET state='queued', due=? WHERE call_id=? AND state='sending'",
                           (time.time() + delay, call_id))
            else:
                db.execute("""UPDATE call_followups SET state=?, provider_id=?, provider_code=?, recipient=NULL, summary=NULL
                    WHERE call_id=? AND state='sending'""", (state, provider_id, provider_code, call_id))

    def delivery(self, provider_id, call_id, state, code=None):
        with self.connect() as db:
            db.execute("""UPDATE call_followups SET state=?, provider_id=?, provider_code=?, recipient=NULL, summary=NULL
                WHERE (provider_id=? OR (provider_id IS NULL AND call_id=?))
                  AND (state IN ('sending', 'accepted', 'uncertain')
                    OR (state='delivered' AND ?='read') OR (state='failed' AND ? IN ('delivered', 'read')))""",
                (state, provider_id, code, provider_id, call_id, state, state))

    def counts(self):
        with self.connect() as db:
            self.prune(db, time.time())
            return dict(db.execute('SELECT state, COUNT(*) FROM call_followups GROUP BY state').fetchall())


async def submit_one(settings, store, client):
    if settings.mode != 'live':
        return False
    entry = await asyncio.to_thread(store.claim)
    if not entry:
        return False
    call_id = entry['call_id']
    payload = {
        'messaging_product': 'whatsapp', 'recipient_type': 'individual',
        'to': entry['recipient'][1:], 'type': 'template', 'biz_opaque_callback_data': call_id,
        'template': {'name': settings.template, 'language': {'code': settings.language}, 'components': [
            {'type': 'body', 'parameters': [{'type': 'text', 'text': entry['summary']}]},
        ]},
    }
    state, provider_id, code, delay = 'uncertain', None, None, 0
    try:
        response = await client.post(f'https://graph.facebook.com/{settings.version}/{settings.phone_id}/messages',
                                     headers={'Authorization': f'Bearer {settings.access_token}'}, json=payload)
        if response.is_success:
            provider_id = response.json()['messages'][0]['id']
            if isinstance(provider_id, str) and 0 < len(provider_id) <= 300:
                state = 'accepted'
            else:
                provider_id = None
        elif response.status_code == 429 and entry['attempts'] < 3:
            retry = response.headers.get('Retry-After', '')
            delay = min(3600, max(30, int(retry))) if re.fullmatch(r'[0-9]{1,8}', retry) else 60 * entry['attempts']
            state = 'queued'
        elif 400 <= response.status_code < 500:
            state, code = 'failed', response.status_code
    except (httpx.RequestError, ValueError, KeyError, IndexError, TypeError):
        # The provider may have accepted a request whose response was lost.
        pass
    await asyncio.to_thread(store.outcome, call_id, state, provider_id, code, delay)
    return True


async def deliver_followups(settings, store, client):
    while True:
        try:
            if settings.mode == 'live':
                await submit_one(settings, store, client)
            else:
                await asyncio.to_thread(store.counts)
        except sqlite3.Error:
            LOG.warning('The call follow-up outbox is temporarily unavailable')
        await asyncio.sleep(3 if settings.mode == 'live' else 60)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Show call follow-up totals without caller numbers or answers.')
    parser.add_argument('--database', type=Path, default=Path(os.getenv('CALL_WHATSAPP_DB', str(DEFAULT_DB))))
    args = parser.parse_args()
    print(json.dumps(FollowupStore(args.database.resolve()).counts(), sort_keys=True))
