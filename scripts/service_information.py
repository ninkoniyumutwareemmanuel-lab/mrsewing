"""One customer-facing shared-information hub, projected from existing owners.

The JSON holds organization and source keys only. Prices, policies, contact
details and benefits remain owned by their existing approved authorities.
"""
from html import escape
import json
from pathlib import Path
import re

from customer_policies import facts
from public_content import public_texts
from service_options import _route

ROOT = Path(__file__).resolve().parents[1]


def configuration():
    value = json.loads((ROOT / '_data/service-information-hub.json').read_text())
    if value.get('schemaVersion') != 1 or value.get('route') != '/customer-information/':
        raise ValueError('Unsupported shared service information configuration')
    ids = [row['id'] for row in value['sections']]
    aliases = [alias for row in value['sections'] for alias in row.get('legacyAnchors', [])]
    if (any(not isinstance(ident, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', ident) for ident in ids)
            or any(not isinstance(ident, str) or not re.fullmatch(r'(?:[a-z][a-z0-9-]*|[0-9]+)', ident) for ident in aliases)
            or len(ids + aliases) != len(set(ids + aliases))):
        raise ValueError('Shared information section IDs and aliases must be safe and globally unique')
    for row in value['sections']:
        _route(row['destination'])
        for route, label in row.get('links', []):
            _route(route)
            if not isinstance(label, str) or not label.strip():
                raise ValueError('Information links need descriptive labels')
    for route, page in value.get('dedicatedPages', {}).items():
        _route(route)
        if not re.fullmatch(r'/[a-z][a-z0-9-]*/', route):
            raise ValueError('Dedicated information pages need a clean local route')
        sections = [section['id'] for section in page['sections']]
        if (any(not isinstance(ident, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', ident) for ident in sections)
                or len(sections) != len(set(sections))):
            raise ValueError('Dedicated information section IDs must be safe and unique')
    known_services = {'custom-tailoring', 'suits', 'alterations', 'garment-care', 'mobile-fitting', 'vip'}
    for row in value.get('panelTopics', []):
        if row['topic'] not in ids or not set(row['services']) <= known_services:
            raise ValueError('Information panel topics need a known service scope')
    return value


def destination(topic):
    """One source for service links, directory actions and compatibility anchors."""
    rows = {row['id']: row for row in configuration()['sections']}
    if topic not in rows:
        raise ValueError('Unknown service-information topic')
    return _route(rows[topic]['destination'])


def anchor_link(topic, label):
    return '<a class="home-text-link" href="' + escape(destination(topic), quote=True) + '">' + escape(label) + '</a>'


def links(department=None, topics=None):
    rows = {row['id']: row for row in configuration()['sections']}
    topics = topics or ['standard', 'express', 'payments', 'delivery']
    return '<nav class="service-information-links" aria-label="Shared service information">' + ''.join(anchor_link(key, rows[key]['title']) for key in topics) + '</nav>'


def tailoring_payment_notice(policy=None):
    """PAY discoverability; complete approved conditions have one payment home.

    Values come from the existing authority. This is not the newer inactive
    Flexible Advance Payment proposal or an independent eligibility schedule.
    """
    payments = (policy if policy is not None else facts())['payments']
    advance = str(payments['domesticCustomAdvancePercent']) + '%'
    balance = str(payments['domesticCustomBalancePercent']) + '%'
    return ('<aside class="tailoring-payment-notice" aria-label="Tailoring payment information"><p>'
            + escape('Normal domestic tailoring: ' + advance + ' advance and ' + balance
                     + ' at completion, before release. Eligible domestic Standard custom tailoring may request an individually approved advance below '
                     + advance + ', subject to operational and financial feasibility. Full settlement is due within three calendar days of the initial payment; Express is excluded.')
            + ' <a class="home-text-link" href="/payments/#advance">Read payment stages, eligibility &amp; full exception conditions</a></p></aside>')


def service_panel(department):
    config = configuration()
    if department not in {'custom-tailoring', 'suits', 'alterations', 'garment-care', 'mobile-fitting', 'vip'}:
        raise ValueError('Unknown service information scope')
    rows = [row for row in config['panelTopics'] if department in row['services']]
    items = []
    for row in rows:
        target = '/terms-and-conditions/current/' if row['topic'] == 'cancellations' else destination(row['topic'])
        items.append('<li><a href="' + escape(_route(target), quote=True) + '"><span>' + escape(row['label'])
                     + '</span><span aria-hidden="true">→</span></a>'
                     + ('<div class="service-panel-policy-links"><a href="/refund-policy/">Refunds &amp; Cancellations</a><a href="/privacy-policy/">Privacy Policy</a></div>' if row['topic'] == 'cancellations' else '')
                     + '</li>')
    return ('<aside class="service-information-sidebar" data-service-information="' + department + '">'
            '<details class="service-information-panel"><summary><span class="service-panel-mark" aria-hidden="true">ⓘ</span>'
            '<span><strong role="heading" aria-level="2">Service Information &amp; Options</strong><span class="service-panel-description">Everything you need to know before ordering.</span></span>'
            '<span class="service-panel-toggle" aria-hidden="true">+</span></summary>'
            '<nav aria-label="Service Information &amp; Options"><ul>' + ''.join(items) + '</ul>'
            '<a class="service-panel-directory" href="/customer-information/">View All Service Information <span aria-hidden="true">→</span></a></nav></details></aside>')


def service_layout(department, body):
    return ('<div class="service-information-layout">' + service_panel(department)
            + '<div class="service-information-main">' + body + '</div></div>')


def render_hub():
    """A directory, not a universal policy or completion-timeline document.

    Old topic/numeric anchors remain real targets beside their new destination;
    no root-relative base URL can turn a topic click into a Home navigation.
    """
    config = configuration()
    body = '<div class="service-information-hub service-information-directory"><section class="release-intro"><p class="home-eyebrow">Plan Your Service</p><h1>' + escape(config['title']) + '</h1><p>' + escape(config['description']) + '</p></section>'
    body += '<nav class="service-hub-topics" aria-label="Service information topics">' + ''.join('<a href="' + escape(destination(row['id']), quote=True) + '">' + escape(row['title']) + '</a>' for row in config['sections']) + '</nav>'
    body += '<div class="service-directory-grid">'
    for row in config['sections']:
        body += '<section class="service-hub-section" aria-labelledby="' + row['id'] + '">'
        body += ''.join('<span class="legacy-anchor" id="' + alias + '" aria-hidden="true"></span>' for alias in row.get('legacyAnchors', []))
        body += '<h2 id="' + row['id'] + '">' + escape(row['title']) + '</h2><p>' + escape(row['description']) + '</p>'
        body += '<div class="service-information-links">' + ''.join('<a class="home-text-link" href="' + escape(_route(url), quote=True) + '">' + escape(label) + '</a>' for url, label in row['links']) + '</div></section>'
    return body + '</div></div>'


def dedicated_pages():
    return configuration()['dedicatedPages']


def _policy_paragraphs(keys):
    texts = public_texts(facts()['texts'])
    return ''.join('<p>' + escape(texts[key]) + '</p>' for key in keys)


def render_destination(route):
    """Approved full shared rules; public visibility is applied before output."""
    config = configuration()
    from customer_information import expand
    if route in dedicated_pages():
        page = dedicated_pages()[route]
        sections = page['sections']
        intro = page['description']
    elif route in {'/benefits/', '/delivery-and-collection/'}:
        page = json.loads((ROOT / '_data/customer-release.json').read_text())['pages'][route]
        sections = page['sections']
        intro = page['intro']
    else:
        raise ValueError('Unknown shared information destination')
    section_ids = [row.get('id') for row in sections]
    if (any(not isinstance(ident, str) or not re.fullmatch(r'(?:[a-z][a-z0-9-]*|[0-9]+)', ident) for ident in section_ids)
            or len(section_ids) != len(set(section_ids))):
        raise ValueError('Shared information section IDs must be safe and unique')
    title = page['title']
    body = '<div class="service-information-hub shared-information-page"><section class="release-intro"><p class="home-eyebrow">Service Information &amp; Options</p><h1>' + escape(title) + '</h1><p>' + escape(intro) + '</p><a class="home-text-link" href="/customer-information/">All Service Information</a></section>'
    body += '<nav class="service-hub-topics" aria-label="' + escape(title, quote=True) + ' topics">' + ''.join('<a href="' + route + '#' + row['id'] + '">' + escape(row['title']) + '</a>' for row in sections) + '</nav>'
    for row in sections:
        body += '<section class="release-section service-hub-section" aria-labelledby="' + row['id'] + '"><h2 id="' + row['id'] + '">' + escape(row['title']) + '</h2>'
        body += _policy_paragraphs(row.get('policyKeys', []))
        body += ''.join('<p>' + escape(expand(value)) + '</p>' for value in row.get('paragraphs', []))
        if row.get('links'):
            body += '<div class="service-information-links">' + ''.join('<a class="home-text-link" href="' + escape(_route(url), quote=True) + '">' + escape(label) + '</a>' for url, label in row['links']) + '</div>'
        body += '</section>'
    body += '<p class="service-hub-terms">Read the <a href="/terms-and-conditions/current/">current Terms &amp; Conditions</a>, <a href="/refund-policy/">Refund &amp; Cancellation Policy</a> and your accepted quotation. Ask <a href="/customer-support/">Customer Support</a> if you need help.</p></div>'
    return body


def search_entries():
    """Search is projected from the same rules and links as each destination."""
    config = configuration()
    texts = public_texts(facts()['texts'])
    rows = []
    for section in config['sections']:
        keys = section['policyKeys'] + [key for detail in section.get('details', []) for key in detail['policyKeys']]
        answer = ' '.join(texts[key] for key in keys)
        if section['id'] == 'hours':
            from site_shell import hours_summary
            answer = hours_summary() + ' (Kigali time). Confirm visits before travelling.'
        url = destination(section['id'])
        rows.append({'id': 'service-information-' + section['id'], 'question': section['title'],
                     'topic': config['title'], 'url': url, 'source': 'https://mrsewingfashion.com' + url,
                     'answer': answer or section['description'], 'keywords': [section['id'], 'service information']})
    return rows


def styletext():
    return (ROOT / '_templates/service-information.css').read_text()
