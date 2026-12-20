#!/usr/bin/env python3
"""Opt-in GET-only release smoke checks; no submissions, SDKs or telemetry.

Nothing runs on a schedule. Results stay local. The protected profile checks
unauthenticated denial, not authenticated content or provider/inbox receipt.
"""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PAGES = ['/services/custom-tailoring/', '/mensuits/', '/womensuits/',
         '/services/alterations/', '/services/garment-care/', '/contact/']
HOSTS = {'mrsewingfashion.com', 'mrsewing-staging.pages.dev'}


class Metadata(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.canonicals, self.robots = [], []
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if tag == 'link' and values.get('rel') == 'canonical':
            self.canonicals.append(values.get('href'))
        if tag == 'meta' and values.get('name') == 'robots':
            self.robots.append(values.get('content', ''))


def allowed_base(raw, allow_loopback=False):
    url = urlsplit(raw)
    local = allow_loopback and url.hostname in ('127.0.0.1', 'localhost')
    if (url.username or url.password or url.query or url.fragment or url.path not in ('', '/')
            or url.scheme != ('http' if local else 'https')
            or not local and (url.hostname not in HOSTS or url.port not in (None, 443))):
        raise ValueError('Use a clean approved HTTPS origin; no credentials, query or fragment')
    return raw.rstrip('/')


class SameOriginRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        old, new = urlsplit(request.full_url), urlsplit(new_url)
        if ((new.scheme, new.netloc) != (old.scheme, old.netloc)
                or new.username or new.password or new.query or new.fragment):
            raise URLError('Redirect outside the approved clean origin')
        return super().redirect_request(request, response, code, message, headers, new_url)


def fetch_page(url):
    opener = build_opener(SameOriginRedirect())
    request = Request(url, method='GET', headers={'User-Agent': 'MrSewing-ReadOnly-Health/1'})
    try:
        response = opener.open(request, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError('Response exceeds smoke-check limit')
        headers = {}
        for key in response.headers.keys():
            headers[key] = ', '.join(response.headers.get_all(key))
        return response.status, headers, body.decode('utf-8', errors='replace')


def check(base, profile='protected', fetcher=fetch_page, allow_loopback=False):
    base = allowed_base(base, allow_loopback)
    if profile not in ('protected', 'public'):
        raise ValueError('Unknown health profile')
    rows = []
    for route in PAGES + ['/robots.txt', '/sitemap.xml']:
        try:
            status, headers, text = fetcher(base + route)
            headers = {key.lower(): value for key, value in headers.items()}
            noindex = 'noindex' in headers.get('x-robots-tag', '').lower()
            valid = False
            if profile == 'protected':
                valid = (status == 200 and 'Disallow: /' in text) if route == '/robots.txt' else status == 401 and noindex
            elif route in PAGES:
                meta = Metadata(text)
                directives = {value.strip() for value in meta.robots[0].lower().split(',')} if len(meta.robots) == 1 else set()
                valid = status == 200 and not noindex and meta.canonicals == ['https://mrsewingfashion.com' + route] and {'index', 'follow'} <= directives and not {'noindex', 'none'} & directives
            elif route == '/robots.txt':
                valid = status == 200 and not any(re.fullmatch(r'\s*Disallow:\s*/\s*(?:#.*)?', line, re.I) for line in text.splitlines())
            else:
                urls = {node.text for node in ET.fromstring(text).findall('.//{*}loc')}
                valid = status == 200 and {"https://mrsewingfashion.com" + page for page in PAGES} <= urls and all(url and url.startswith('https://mrsewingfashion.com/') and not urlsplit(url).query and not urlsplit(url).fragment for url in urls) and not any('/shop/' in (url or '') for url in urls)
            rows.append({'route': route, 'http': status, 'status': 'PASS' if valid else 'FAIL'})
        except (OSError, URLError, ValueError, ET.ParseError):
            # Do not log response bodies, credentials, referrers or raw errors.
            rows.append({'route': route, 'http': None, 'status': 'BLOCKED', 'code': 'UNAVAILABLE_OR_INVALID_RESPONSE'})
    return {'profile': profile, 'origin': base, 'scope': 'GET-only local report; no API submission, vendor SDK or inbox/event verification',
            'status': 'PASS' if all(row['status'] == 'PASS' for row in rows) else 'INCOMPLETE',
            'checks': rows, 'submissions': False, 'externalDataCollection': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--profile', choices=['protected', 'public'], default='protected')
    parser.add_argument('--output', required=True)
    parser.add_argument('--allow-loopback', action='store_true')
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output.is_relative_to(ROOT):
        raise ValueError('Keep internal health evidence outside the deployed checkout')
    result = check(args.base_url, args.profile, allow_loopback=args.allow_loopback)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'checks': len(result['checks']), 'submissions': False}))
    raise SystemExit(0 if result['status'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
