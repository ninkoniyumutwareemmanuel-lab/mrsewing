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
    return value


def anchor_link(topic, label):
    if topic not in {row['id'] for row in configuration()['sections']}:
        raise ValueError('Unknown service-information topic')
    return '<a class="home-text-link" href="/customer-information/#' + topic + '">' + escape(label) + '</a>'


def links(department=None, topics=None):
    """Compact contextual entry points, never repeat full commercial rules."""
    rows = {row['id']: row for row in configuration()['sections']}
    topics = topics or ['standard', 'express', 'payments', 'delivery']
    return '<nav class="service-information-links" aria-label="Shared service information">' + ''.join(anchor_link(key, rows[key]['title']) for key in topics) + '</nav>'


def tailoring_payment_notice(policy=None):
    """Concise PAY-001/002 editorial projection, with full conditions at the hub.

    Authority: customer-policy-facts.json policyDomesticPayment and the existing
    policyFlexibleAdvance, owner-approved 25 November 2026 (latestPolicyApproval).
    The latter legacy key does not activate the newer Flexible Advance proposal.
    Its scope/deadline are unstructured approved prose: this single paraphrase
    deliberately avoids parsing prose or creating another commercial schedule.
    """
    payments = (policy if policy is not None else facts())['payments']
    advance = str(payments['domesticCustomAdvancePercent']) + '%'
    balance = str(payments['domesticCustomBalancePercent']) + '%'
    ordinary = ('Ordinary domestic tailoring normally requires a ' + advance + ' advance and the remaining '
                + balance + ' at completion, before release or delivery. For standard suits, the balance is due after tailoring '
                'completion, before final cleaning and release.')
    exception = ('Eligible domestic Standard custom tailoring may request an individually approved advance below '
                 + advance + ', subject to operational and financial feasibility and confirmed order conditions. '
                 'The entire outstanding balance is due within three calendar days of the initial payment, even '
                 'if the garment is unfinished. This exception is unavailable for Express orders.')
    return ('<div class="tailoring-payment-notice"><p>' + escape(ordinary) + '</p><p>' + escape(exception)
            + '</p><p>' + anchor_link('payments', 'Read full payment, exception & overdue conditions') + '</p></div>')


def render_hub():
    config = configuration()
    texts = public_texts(facts()['texts'])
    legacy = json.loads((ROOT / '_data/customer-release.json').read_text())['pages']['/customer-information/']
    legacy = {item['id']: item for item in legacy['sections']}
    from customer_information import expand
    from site_shell import hours_summary
    business = json.loads((ROOT / '_data/business.json').read_text())

    def paragraphs(keys):
        return ''.join('<p>' + escape(texts[key]) + '</p>' for key in keys)

    body = '<div class="service-information-hub"><section class="release-intro"><p class="home-eyebrow">Plan Your Service</p><h1>' + escape(config['title']) + '</h1><p>' + escape(config['description']) + '</p></section>'
    # Clean pages retain a root base URL. A bare #topic would resolve to Home.
    body += '<nav class="service-hub-topics" aria-label="Service information topics">' + ''.join('<a href="' + escape(config['route'] + '#' + row['id'], quote=True) + '">' + escape(row['title']) + '</a>' for row in config['sections']) + '</nav>'
    for row in config['sections']:
        body += '<section class="release-section service-hub-section" aria-labelledby="' + row['id'] + '">'
        body += ''.join('<span class="legacy-anchor" id="' + alias + '" aria-hidden="true"></span>' for alias in row.get('legacyAnchors', []))
        body += '<h2 id="' + row['id'] + '">' + escape(row['title']) + '</h2>'
        # Keep approved confirmation targets and support rules, without repeating
        # their embedded commercial text (now rendered once by source key below).
        for legacy_id in row.get('legacySections', []):
            for value in legacy[legacy_id]['paragraphs']:
                cleaned = __import__('re').sub(r'\s*{{policy\w+}}', '', value).strip()
                if cleaned:
                    body += '<p>' + escape(expand(cleaned)) + '</p>'
        body += paragraphs(row['policyKeys'])
        for detail in row.get('details', []):
            body += '<details class="service-information-detail"><summary>' + escape(detail['title']) + '</summary>' + paragraphs(detail['policyKeys']) + '</details>'
        if row['id'] == 'hours':
            body += '<p>' + escape(hours_summary()) + ' (Kigali time).</p><p>Confirm the location, date and availability with our team before travelling. After-hours and overnight work require an agreed arrangement.</p>'
        if row['id'] == 'contact':
            body += '<p><a href="tel:' + escape(business['telephone'], quote=True) + '">' + escape(business['telephone']) + '</a> · <a href="mailto:' + escape(business['email'], quote=True) + '">' + escape(business['email']) + '</a></p>'
        if row.get('links'):
            body += '<div class="service-information-links">' + ''.join('<a class="home-text-link" href="' + escape(_route(url), quote=True) + '">' + escape(label) + '</a>' for url, label in row['links']) + '</div>'
        body += '</section>'
    body += '<p class="service-hub-terms">These summaries help you plan. Read the <a href="/terms-and-conditions/current/">current Terms &amp; Conditions</a> and your applicable quotation before confirming work.</p></div>'
    return body


def search_entries():
    """FAQ search uses this same section model and approved text projection."""
    config = configuration()
    texts = public_texts(facts()['texts'])
    rows = []
    for section in config['sections']:
        keys = section['policyKeys'] + [key for detail in section.get('details', []) for key in detail['policyKeys']]
        answer = ' '.join(texts[key] for key in keys)
        if section['id'] == 'hours':
            from site_shell import hours_summary
            answer = hours_summary() + ' (Kigali time). Confirm visits before travelling.'
        url = config['route'] + '#' + section['id']
        rows.append({'id': 'service-information-' + section['id'], 'question': section['title'],
                     'topic': config['title'], 'url': url, 'source': 'https://mrsewingfashion.com' + url,
                     'answer': answer, 'keywords': [section['id'], 'service information']})
    return rows


def styletext():
    return (ROOT / '_templates/service-information.css').read_text()
