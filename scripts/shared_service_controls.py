"""Shared customer controls only; page content, routes and commercial facts stay owned elsewhere."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ('service-information-edge-tab.css', 'service-information-edge-tab.js')


def service_scope(route):
    """Use existing service identities for public browsing and request support."""
    if route == '/services/curtains/':
        return 'curtains'
    if route == '/services/express-tailoring/':
        return 'express'
    if route in {'/services/wedding-tailoring/','/services/graduation-tailoring/'}:
        return route.strip('/').split('/')[-1]
    if route.startswith(('/services/garment-care/', '/request/garment-care/')):
        return 'garment-care'
    if route.startswith(('/services/alterations/', '/request/alterations/')) or route == '/booking-adjustment/':
        return 'alterations'
    if route.startswith(('/services/mobile-fitting/', '/request/mobile-fitting/')) or route in {'/booking-housecall/', '/booking-workplace/'}:
        return 'mobile-fitting'
    if route.startswith(('/services/vip/', '/request/vip/', '/request/vip-subscription/')):
        return 'vip'
    if route == '/suits/' or route.startswith(('/mensuits/', '/womensuits/')) or re.fullmatch(r'/[mw]-(?:classicsuits|doublebreasted|modernsuits|kaundasuits)/', route):
        return 'suits'
    if route in {'/', '/services/', '/made-to-measure/', '/our-process/', '/request/', '/booking/', '/measurement-submission/', '/uniforms-group-orders/'}:
        return 'custom-tailoring'
    if route.startswith(('/services/custom-tailoring/', '/services/express-tailoring/', '/services/graduation-tailoring/', '/services/wedding-tailoring/', '/request/custom-tailoring/', '/clothing/', '/collections/', '/our-work/')):
        return 'custom-tailoring'
    return None


def decorate(source, path=None):
    """Install one instance, reuse its service config, and opt into the shared tab."""
    from service_experience import service_tools, contact_actions
    from site_seo import route_for
    if '<body' not in source or '</body>' not in source:
        return source
    scope = service_scope(route_for(path)) if path else None
    if not scope:
        canonical = re.search(r'<link\b[^>]*rel="canonical"[^>]*href="https://mrsewingfashion[.]com([^"]+)"', source)
        if canonical:
            scope = service_scope(canonical[1])
    existing = re.findall(r'<script\b[^>]*data-service-experience-config[^>]*>(.*?)</script>', source, re.S)
    if len(existing) > 1 or source.count('id="mrServiceInformation"') > 1:
        raise ValueError('A page must not contain duplicate service information panels')
    if existing:
        scope = json.loads(existing[0])['service']
    elif not scope:
        return source
    else:
        # Tiny compatibility/holding documents only redirect; the actual target
        # owns the customer interface. Do not turn them into new service pages.
        if '<h1' not in source or re.search(r'<meta\b[^>]*http-equiv=["\']refresh["\']', source, re.I) and '<main' not in source:
            return source
        source = source.replace('</body>', service_tools(scope) + '</body>', 1)

    # Some older service layouts supplied their panel with contacts=False.
    # A panel's internal actions do not replace the current review contact bar.
    # The owner-approved collapsed Contact launcher is queued for the next batch.
    if not re.search(r'<nav\b[^>]*class="[^"]*\bmr-service-contact-bar\b', source):
        source = source.replace('</body>', contact_actions(scope) + '</body>', 1)

    def body(match):
        tag = re.sub(r'\sdata-information-tab="[^"]*"', '', match[0])
        return tag[:-1] + ' data-information-tab="edge">'
    source = re.sub(r'<body\b[^>]*>', body, source, count=1)
    # Existing per-page panels keep all topics and service-specific destinations.
    def summary(match):
        tag = match[0]
        if 'service-edge-label' not in tag:
            tag = tag[:-len('</summary>')] + '<span class="service-edge-label" aria-hidden="true">Service Information &amp; Options</span></summary>'
        return tag
    source = re.sub(r'<summary\b[^>]*data-service-information-open[^>]*>.*?</summary>', summary, source, flags=re.S)
    # Functional preferences only; the information itself retains one authority.
    if 'data-service-position-open' not in source:
        source = source.replace('<div data-service-info-home>', '<div data-service-info-home><p class="mr-service-position-action"><button type="button" data-service-position-open>Move or hide the information button</button></p>', 1)
    source = re.sub(r'(<a\b[^>]*href="/customer-information/"[^>]*)(>)',
                    lambda row: row[1] + ('' if 'data-service-launcher-restore' in row[1] else ' data-service-launcher-restore') + row[2], source)
    # Minimal footers also need a discoverable, in-flow way to restore a hidden
    # launcher. Never add a fourth fixed contact action.
    def footer(row):
        markup = row[0]
        if 'data-service-launcher-restore' not in markup:
            markup = markup[:-len('</footer>')] + '<button type="button" class="mr-service-launcher-restore" data-service-launcher-restore>Service Information &amp; Options</button></footer>'
        return markup
    source = re.sub(r'<footer\b[^>]*>.*?</footer>', footer, source, flags=re.S)

    def contact(match):
        text = match[0]
        for key, label in [('call', 'Call'), ('whatsapp', 'WhatsApp'), ('quote', 'Request a Quote')]:
            pattern = r'(<a\b[^>]*data-service-contact="' + key + r'"[^>]*>.*?<span>)[^<]*(</span>)'
            text = re.sub(pattern, lambda row: row[1] + label + row[2], text, flags=re.S)
        return text
    source = re.sub(r'<nav\b[^>]*data-service-contact-bar[^>]*>.*?</nav>', contact, source, flags=re.S)
    for name in ASSETS:
        source = re.sub(r'<link\b[^>]*href=["\']/assets/' + re.escape(name) + r'(?:\?[^"\']*)?["\'][^>]*>', '', source)
        source = re.sub(r'<script\b[^>]*src=["\']/assets/' + re.escape(name) + r'(?:\?[^"\']*)?["\'][^>]*>\s*</script>', '', source)
    return source.replace('</head>', '<link rel="stylesheet" href="/assets/service-information-edge-tab.css"><script src="/assets/service-information-edge-tab.js" defer></script></head>', 1)


def outputs():
    return {ROOT / 'assets' / name: (ROOT / '_templates' / name).read_text() for name in ASSETS}
