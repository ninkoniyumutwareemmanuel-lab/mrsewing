#!/usr/bin/env python3
"""Read-only release barrier: public source marker and actual enquiry preflights.

No POST, form data, cookies, credentials, provider calls or deployment actions.
The marker identifies the public projection's Git commit, not a product version
or email-delivery proof. In-flight legacy consent is never submitted/coerced here.
"""
import argparse
import json
import re
import secrets
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

API = 'https://main.mrsewing-staging.pages.dev'
ORIGIN = 'https://mrsewingfashion.com'
# Cloudflare Pages documents descriptive application identities for automated clients.
# Identify this verifier truthfully; never impersonate a browser.
USER_AGENT = 'MrSewingReleaseVerifier/1.0 (+https://mrsewingfashion.com/)'
PATHS = ('/api/selected-design-request', '/api/shop-request')


class Unhealthy(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def probe(method, path, nonce, timeout, opener):
    headers = {'Cache-Control': 'no-cache, no-store', 'Pragma': 'no-cache',
               'User-Agent': USER_AGENT}
    if method == 'OPTIONS':
        headers.update({'Origin': ORIGIN, 'Access-Control-Request-Method': 'POST',
                        'Access-Control-Request-Headers': 'content-type'})
    request = Request(API + path + '?release_health=' + nonce, method=method, headers=headers)
    try:
        with opener.open(request, timeout=timeout) as response:
            if response.headers.get('X-Mr-Sewing-Rebuild-Preview') is not None or response.headers.get('X-Mr-Sewing-Preview-Commit') is not None:
                raise Unhealthy('Private preview runtime is serving')
            expected = 200 if method == 'GET' else 204
            if response.status != expected:
                raise Unhealthy(f'{method} {path}: HTTP {response.status}, expected {expected}')
            if method == 'GET':
                if response.headers.get_content_type() != 'application/json':
                    raise Unhealthy('Release marker is not JSON')
                raw = response.read(16385)
                if len(raw) > 16384:
                    raise Unhealthy('Release marker exceeds size limit')
                try:
                    marker = json.loads(raw)
                except (ValueError, UnicodeError):
                    raise Unhealthy('Invalid release marker JSON') from None
                if not isinstance(marker, dict) or marker.get('branch') != 'main' or marker.get('preview') is True:
                    raise Unhealthy('Release marker is not the public Main projection')
                return marker.get('commit')
            tokens = lambda name: {x.strip().lower() for x in response.headers.get(name, '').split(',') if x.strip()}
            if response.headers.get('Access-Control-Allow-Origin') != ORIGIN:
                raise Unhealthy(f'{path}: missing or incorrect exact production CORS origin')
            if not {'post', 'options'} <= tokens('Access-Control-Allow-Methods'):
                raise Unhealthy(f'{path}: missing POST/OPTIONS CORS methods')
            if 'content-type' not in tokens('Access-Control-Allow-Headers'):
                raise Unhealthy(f'{path}: missing Content-Type CORS permission')
            if 'origin' not in tokens('Vary') or 'no-store' not in tokens('Cache-Control'):
                raise Unhealthy(f'{path}: missing origin-specific non-cacheable preflight')
            if response.headers.get('Age', '0').strip() not in ('', '0'):
                raise Unhealthy(f'{path}: cached preflight cannot prove current serving route')
    except HTTPError as error:
        raise Unhealthy(f'{method} {path}: HTTP {error.code}; redirects are not followed') from None
    except (URLError, TimeoutError, OSError) as error:
        # Never log reflected response bodies, auth headers or redirect URLs.
        raise Unhealthy(f'{method} {path}: transport failure ({type(error).__name__})') from None


def verify(sha, *, timeout=180, request_timeout=10, interval=5, opener=None,
           clock=time.monotonic, sleep=time.sleep, nonce=lambda: secrets.token_hex(12)):
    if not re.fullmatch(r'[a-f0-9]{40}', sha or ''):
        raise ValueError('An exact lowercase 40-character release SHA is required')
    if not (0 < timeout <= 300 and 0 < request_timeout <= 15 and 0 < interval <= 15):
        raise ValueError('Invalid bounded timeout/interval')
    opener = opener or build_opener(NoRedirect())
    deadline = clock() + timeout
    attempts = []
    while clock() < deadline:
        try:
            # Marker before and after preflights fences a mixed/changed alias.
            for method, path in [('GET', '/build-info.json'), *[('OPTIONS', p) for p in PATHS], ('GET', '/build-info.json')]:
                remaining = deadline - clock()
                if remaining <= 0:
                    raise Unhealthy('Overall verification deadline reached')
                value = probe(method, path, nonce(), min(request_timeout, remaining), opener)
                if clock() >= deadline:
                    raise Unhealthy('Overall verification deadline reached')
                if method == 'GET' and value != sha:
                    raise Unhealthy('Release marker commit does not match the exact release SHA')
            attempts.append({'attempt': len(attempts) + 1, 'status': 'PASS'})
            return {'status': 'PASS', 'releaseSHA': sha, 'apiOrigin': API, 'productionOrigin': ORIGIN,
                    'markerBeforeAndAfter': True, 'paths': list(PATHS), 'attempts': attempts,
                    'realSubmissions': 0, 'emailDeliveryVerified': False}
        except Unhealthy as error:
            attempts.append({'attempt': len(attempts) + 1, 'status': 'FAIL', 'reason': str(error)})
            remaining = deadline - clock()
            if remaining > 0:
                sleep(min(interval, remaining))
    return {'status': 'FAIL', 'releaseSHA': sha, 'apiOrigin': API, 'attempts': attempts,
            'realSubmissions': 0, 'emailDeliveryVerified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release-sha', required=True)
    parser.add_argument('--evidence', required=True)
    args = parser.parse_args()
    result = verify(args.release_sha)
    target = Path(args.evidence)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    raise SystemExit(0 if result['status'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
