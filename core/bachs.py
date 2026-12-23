# core/bachs.py
# Small client for the Bachs API (hosted checkout + signed webhooks).
# Uses only the standard library, so nothing new to install.
# Docs: https://docs.bachs.io

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request


class BachsError(Exception):
    """Bachs refused a request or could not be reached."""


def _cfg():
    from django.conf import settings
    return {
        'key': getattr(settings, 'BACHS_API_KEY', ''),
        'base': getattr(settings, 'BACHS_API_BASE', 'https://sandbox-api.bachs.io').rstrip('/'),
    }


def _request(method, path, payload=None, idempotency_key=None, key=None, base=None):
    cfg = _cfg() if (key is None or base is None) else {'key': key, 'base': base}
    if not cfg['key']:
        raise BachsError('BACHS_API_KEY is not set.')
    headers = {
        'Authorization': f"Bearer {cfg['key']}",
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'User-Agent': 'SMPR-Community/1.0 (+https://smpr-community-production.up.railway.app)',
    }
    if idempotency_key:
        headers['Idempotency-Key'] = idempotency_key
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(cfg['base'] + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            return json.loads(res.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors='replace')[:500]
        raise BachsError(f'Bachs returned {e.code}: {detail}') from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise BachsError(f'Could not reach Bachs: {e}') from e


def create_checkout(product_id, email, name, success_url, cancel_url, reference, metadata=None, **kw):
    """Create a hosted checkout. Returns the JSON with checkout_id and checkout_url."""
    payload = {
        'product_cart': [{'product_id': product_id, 'quantity': 1}],
        'customer': {'email': email, **({'name': name} if name else {})},
        'success_url': success_url,
        'cancel_url': cancel_url,
        'reference': reference,
        'metadata': metadata or {},
    }
    return _request('POST', '/v1/checkout-sessions', payload,
                    idempotency_key=f'checkout-{reference}', **kw)


def get_checkout(checkout_id, **kw):
    return _request('GET', f'/v1/checkout-sessions/{checkout_id}', **kw)


def verify_webhook(raw_body, headers, secret, tolerance=300, now=None):
    """
    True only if the delivery really came from Bachs.
    Signed message is "{timestamp}.{raw_body}", HMAC-SHA256 with the endpoint's
    signing secret. Prefers X-Bachs-Signature-V2 ("t=...,v1=..."), accepts any
    matching v1 (secrets overlap during rotation), falls back to the legacy header.
    raw_body must be the bytes exactly as received, before any JSON parsing.
    """
    if not secret:
        return False
    get = lambda k: headers.get(k) or headers.get(k.lower()) or ''
    v2 = get('X-Bachs-Signature-V2')
    ts, candidates = '', []
    if v2:
        for part in v2.split(','):
            k, _, v = part.strip().partition('=')
            if k == 't':
                ts = v
            elif k == 'v1':
                candidates.append(v)
        if not ts or not candidates:
            return False            # malformed V2: no fallback to legacy
    else:
        ts = get('X-Bachs-Timestamp')
        legacy = get('X-Bachs-Signature')
        candidates = [legacy] if legacy else []
    if not ts or not candidates:
        return False
    try:
        if abs((now or time.time()) - int(ts)) > tolerance:
            return False
    except ValueError:
        return False
    body = raw_body if isinstance(raw_body, bytes) else raw_body.encode()
    expected = hmac.new(secret.encode(), ts.encode() + b'.' + body, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, c) for c in candidates)
