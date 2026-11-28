"""Scoped service-option summaries over the existing approved policy authority.

Phase 2B consumes Custom Tailoring and Suits only. Alterations/Care configurations
are prepared for later gated page integration, never automatically injected.
No tariff, offer, eligibility or accepted-quotation data is owned here.
"""
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from customer_policies import facts
from public_content import policy as public_policy, public_texts
from site_shell import destination

ROOT = Path(__file__).resolve().parents[1]
OPTION_IDS = ('standard', 'express', 'vip', 'on-site', 'collection-delivery', 'after-hours')
DEPARTMENTS = ('custom-tailoring', 'suits', 'alterations', 'garment-care')


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Service-option text must be a non-empty string')
    return escape(value, quote=True)


def _route(value):
    if not isinstance(value, str) or not value.startswith('/') or value.startswith('//'):
        raise ValueError('Service information destinations must be local absolute routes')
    decoded = unquote(value)
    parsed = urlsplit(value)
    if ('\\' in decoded or decoded.startswith('//') or parsed.scheme or parsed.netloc
            or any(ord(char) < 32 or ord(char) == 127 for char in decoded)
            or any(part in ('.', '..') for part in unquote(parsed.path).split('/'))):
        raise ValueError('Unsafe service information destination')
    return value


def configuration():
    data = json.loads((ROOT / '_data/service-options.json').read_text())
    if data.get('schemaVersion') != 1 or data.get('title') != 'Service Options & Convenience':
        raise ValueError('Unsupported service-option configuration')
    if [row.get('id') for row in data.get('options', [])] != list(OPTION_IDS):
        raise ValueError('Expected the six scoped service options in their approved order')
    _text(data.get('description'))
    for item in data['options']:
        _text(item.get('title'))
        _text(item.get('action'))
        _route(item.get('href'))
        if item['id'] not in ('on-site', 'collection-delivery'):
            _text(item.get('description'))
    if set(data.get('departments', {})) != set(DEPARTMENTS):
        raise ValueError('Expected the four independent service departments')
    for name, department in data['departments'].items():
        service = 'custom-tailoring' if name == 'suits' else name
        delivery = 'policyCustomDelivery' if service == 'custom-tailoring' else 'policyTransport'
        if department.get('policyService') != service or department.get('deliveryTextKey') != delivery:
            raise ValueError('Service-option timing and transport must retain their department scope')
        _text(department.get('onSiteDescription'))
        for ident, route in department.get('links', {}).items():
            if ident not in OPTION_IDS:
                raise ValueError('Unknown service-option link override')
            _route(route)
    return data


def _first_sentence(value):
    # A public projection is applied before extracting the concise delivery
    # summary, so hidden standalone tariffs cannot leak through this component.
    _text(value)
    return re.split(r'(?<=[.!?])\s+', value.strip(), maxsplit=1)[0]


def _percentage(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
        raise ValueError('Invalid approved surcharge percentage')
    return str(value).removesuffix('.0') + '%'


def render(department):
    """Return one complete accessible section; never mutate source policy data."""
    config = configuration()
    if department not in config['departments']:
        raise ValueError('Unknown service-options department')
    scope = config['departments'][department]
    policy = facts()
    # Resolve the public rule projection once for every consumer of this section.
    texts = public_texts(policy['texts'])
    service = policy['services'][scope['policyService']]
    charges = policy['charges']
    rates_visible = public_policy()['serviceSurchargeRatesVisible']
    cards = []
    for item in config['options']:
        ident = item['id']
        description = scope['onSiteDescription'] if ident == 'on-site' else item.get('description')
        if ident == 'collection-delivery':
            description = _first_sentence(texts[scope['deliveryTextKey']])
        extra = ''
        if ident == 'standard':
            extra = 'Assessment estimate: ' + service['standardTurnaround'] + '. The confirmed date and official start requirements still apply.'
        elif ident == 'express':
            extra = 'Assessment estimate: ' + service['expressTurnaround'] + '.'
            if rates_visible:
                extra += (' Eligible Express work adds ' + _percentage(charges['expressPercent'])
                          + ' to the agreed base service; it is not automatically selected.')
        elif ident == 'after-hours':
            extra = ('Necessary, agreed work from ' + charges['afterHoursStart'] + ' to ' + charges['afterHoursEnd']
                     + ' Kigali time' + (' adds ' + _percentage(charges['afterHoursPercent'])
                     + ' to the eligible base service.' if rates_visible else ' requires an agreed quotation.'))
        target = _route(scope.get('links', {}).get(ident, item['href']))
        cards.append('<article class="service-option"><h3>' + _text(item['title']) + '</h3><p>'
                     + _text(description) + '</p>' + ('<p class="service-option-condition">' + _text(extra) + '</p>' if extra else '')
                     + '<a href="' + _text(target) + '">' + _text(item['action']) + '<span aria-hidden="true"> →</span></a></article>')
    note = (('When eligible Express and agreed after-hours work both apply, the additive surcharge is '
             + _percentage(charges['combinedPercent']) + ', not compounded. ') if rates_visible else '')
    note += ('Express and after-hours arrangements for VIP assistance are addressed within its individually agreed quotation. '
             'Collection and return arrangements are confirmed separately; included transport is not charged again.')
    ident = 'service-options-' + department
    return ('<section class="service-options" aria-labelledby="' + ident + '"><h2 id="' + ident + '">'
            + _text(config['title']) + '</h2><p class="service-options-intro">' + _text(config['description'])
            + '</p><div class="service-options-grid">' + ''.join(cards) + '</div><p class="service-options-note">'
            + _text(note) + '</p></section>')


def related_cards(items, heading, ident):
    """Render local service summaries from existing shared destination records.

    items: [{"destinationId": "suits", "description": "..."}, ...]
    The caller owns its short contextual descriptions, not duplicate route/name
    records. Empty collections render no placeholder.
    """
    if not isinstance(items, (list, tuple)):
        raise ValueError('Related services must be a sequence')
    if not items:
        return ''
    if not isinstance(ident, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', ident):
        raise ValueError('Related-service section requires a safe unique identifier')
    cards = []
    seen = set()
    for item in items:
        key = item.get('destinationId') if isinstance(item, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', key) or key in seen:
            raise ValueError('Related-service destination IDs must be valid and unique')
        seen.add(key)
        record = destination(key, ROOT)
        route = _route(record['href'])
        cards.append('<article class="related-service"><h3>' + _text(record['label']) + '</h3><p>'
                     + _text(item.get('description')) + '</p><a href="' + _text(route) + '">Explore '
                     + _text(record['label']) + '<span aria-hidden="true"> →</span></a></article>')
    return ('<section class="related-services" aria-labelledby="' + ident + '"><h2 id="' + ident + '">'
            + _text(heading) + '</h2><div class="related-services-grid">' + ''.join(cards) + '</div></section>')


def styletext():
    """Raw scoped CSS for the existing page frame's style injection."""
    return (ROOT / '_templates/service-options.css').read_text()
