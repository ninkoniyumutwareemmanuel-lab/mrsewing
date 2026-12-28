"""Shared presentation for service homepages; no second policy/form authority."""
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Service content must be non-empty text')
    return escape(value, quote=True)


def page_link(route, label, css='home-text-link'):
    from service_options import _route
    return '<a class="' + text(css) + '" href="' + text(_route(route)) + '">' + text(label) + '</a>'


def actions(department):
    from customer_interface import action
    from service_landings import whatsapp_url
    suit = department == 'suits'
    quote_route = '/request/custom-tailoring/?suit=1' if suit else '/services/custom-tailoring/special-order/'
    label = action('requestSuitQuote') if suit else action('requestQuote')
    return page_link(quote_route, label, 'home-button home-button-gold') + '<a class="home-button service-chat-button" href="' + text(whatsapp_url('suits' if suit else 'special-order')) + '">' + text(action('whatsapp')) + '</a>'


def hero(department, record):
    from customer_site import hero as existing_hero, service_map
    service = service_map()['custom-tailoring']
    cover = existing_hero('custom-tailoring')
    cover = cover.replace('<h1>' + escape(service['title']) + '</h1>', '<h1>' + text(record['title']) + '</h1>', 1)
    cover = cover.replace(escape(service['intro']), text(record['description']), 1)
    return re.sub(r'(<div class="service-hero-actions">).*?(</div>)', lambda m: m[1] + actions(department) + m[2], cover, count=1, flags=re.S)


def section(ident, record, body):
    return '<section class="service-information" aria-labelledby="' + text(ident) + '"><h2 id="' + text(ident) + '">' + text(record['title']) + '</h2>' + ('<p>' + text(record['description']) + '</p>' if record.get('description') else '') + body + '</section>'


class Plain(HTMLParser):
    def __init__(self, value):
        super().__init__(); self.parts = []; self.feed(value)
    def handle_data(self, value):
        self.parts.append(value)


def faq_section(ids, title, ident):
    """Reuse published FAQ identities and expanded answers, never new copies."""
    from customer_information import expand
    from service_information import configuration, destination
    source = json.loads((ROOT / '_data/customer-faqs.json').read_text())
    rows = []
    for key in ids:
        row = source['questions'][key]
        topic = next((t for t in source['topics'] if t.get('published', True) and key in t['questions']), None)
        if not row.get('published', True) or not topic:
            continue
        # A service FAQ can signpost shared commercial rules without appending
        # another full copy of the benefits/payment/delivery document.
        shared = []
        for section_row in configuration()['sections']:
            target = destination(section_row['id'])
            if target.split('#', 1)[0] not in {'/payments/', '/benefits/', '/delivery-and-collection/'}:
                continue
            keys = section_row['policyKeys'] + [source for detail in section_row.get('details', []) for source in detail['policyKeys']]
            if any('{{' + source + '}}' in row['answer'] for source in keys):
                shared.append((target, section_row['title']))
        if shared and key not in {'express-request','express-delivery','tailoring-timing','alter-timing','care-timing'}:
            answer_markup = '<p>' + ' · '.join(page_link(route, label) for route, label in dict(shared).items()) + '</p>'
        else:
            answer = ' '.join(' '.join(Plain(expand(row['answer'])).parts).split())
            answer_markup = '<p>' + text(answer) + '</p>'
        rows.append('<details class="service-information-detail"><summary>' + text(row['question']) + '</summary>' + answer_markup + page_link('/faq/' + topic['slug'] + '/#' + key, 'Read the full answer') + '</details>')
    return section(ident, {'title': title}, ''.join(rows)) if rows else ''


def suit_order_information(audience=None, *, quotation_action=True):
    """Suit-specific guidance shared by the hub and independent collections.

    This is one editorial/policy projection, not a second commercial schedule.
    Audience changes the introductory heading only; the same order, fabric and
    confirmed service rules apply to the corresponding men's/women's entry.
    """
    if audience not in {None, 'men', 'women'}:
        raise ValueError('Unsupported suit information audience')
    from customer_policies import facts
    from public_content import public_texts
    from service_information import destination, tailoring_payment_notice
    data = json.loads((ROOT / '_data/suits-homepage.json').read_text())
    current = facts()
    rules = public_texts(current['texts'])
    policy = lambda keys: ''.join('<p>' + text(rules[key]) + '</p>' for key in keys)
    design = dict(data['design'])
    if audience:
        design['title'] = "Planning Your Men's Suit" if audience == 'men' else "Planning Your Women's Suit"
    design_links = page_link('/collections/' + ('?gender=' + audience if audience else ''), 'Browse Designs')
    if quotation_action:
        design_links += ' · ' + page_link('/request/custom-tailoring/?suit=1', 'Request a Quotation', 'home-button home-button-gold')
    parts = [section('suit-design-options', design, '<p>' + design_links + '</p>')]
    prep = data['preparation']
    parts.append(section('suit-fabrics', prep, page_link('/guides/fabrics/', 'Explore Fabrics & Customisation') + '<details class="service-information-detail"><summary>Customer-supplied fabric conditions</summary>' + policy(['policyOwnFabric']) + '</details>'))
    parts.append(section('suit-measurements', {'title': prep['measurementsTitle']}, policy([prep['measurementsPolicyKey'], prep['onlinePolicyKey']]) + page_link('/measurements/', 'Read Measurements & Fittings')))
    parts.append(section('suit-pricing', data['pricing'], page_link(destination('benefits'), data['pricing']['benefitsLabel'])))
    order = data['order']
    steps = '<ol class="suit-order-steps">' + ''.join('<li><h3>' + text(row['title']) + '</h3><p>' + text(row['description']) + '</p></li>' for row in order['steps']) + '</ol>'
    parts.append(section('suit-order-process', order, steps))
    service = current['services']['custom-tailoring']
    timing = '<dl class="suit-completion-estimates"><div><dt>Standard suit estimate</dt><dd>' + text(service['standardTurnaround']) + '</dd></div><div><dt>Express suit estimate</dt><dd>' + text(service['expressTurnaround']) + '</dd></div></dl>'
    timing += '<p>Feasibility, capacity, fabric and material availability, measurements and fittings may affect completion. The actual date is agreed before order acceptance; a requested deadline is not automatically accepted.</p>'
    timing += policy(['policyProductionStart'])
    parts.append(section('suit-production', data['production'], timing + page_link(destination('express'), 'Read Payments & Express Service')))
    pay = current['payments']
    summary = tailoring_payment_notice(current)
    summary += '<p>International custom orders require ' + str(pay['internationalCustomAdvancePercent']) + '% before production. Confirm shipping and order arrangements separately.</p>'
    summary += '<p>' + page_link(destination('payments'), 'Payments & Express Service') + ' · ' + page_link(destination('delivery'), 'Shipping & Delivery') + '</p>'
    parts.append(section('suit-payment', data['payment'], summary))
    return '<div class="suit-order-information" data-suit-information="' + (audience or 'all') + '">' + ''.join(parts) + '</div>'


def suits_content():
    from service_options import related_cards
    from service_experience import service_tools
    from build_collections import load
    from clothing_categories import active
    data = json.loads((ROOT / '_data/suits-homepage.json').read_text())
    if data.get('schemaVersion') != 1 or data.get('pageId') != 'I01':
        raise ValueError('Unsupported Suits homepage content')
    cover = hero('suits', data['hero'])
    categories = [category for category in active(load()[0]) if category['filterField'] == 'gender' and category['filterValue'] in {'men', 'women'}]
    # The complete wedding explanation moves into its browse card. Retain it
    # here when publication gating leaves no browse cards, never lose the facts.
    scope_items = [item for index, item in enumerate(data['scope']['items']) if not categories or index != 1]
    parts = [section('suit-tailoring', data['scope'], '<div class="service-editorial-grid">' + ''.join('<article><h3>' + text(item['title']) + '</h3><p>' + text(item['description']) + '</p></article>' for item in scope_items) + '</div>')]
    parts.append(section('suit-types', data['types'], ''))
    parts.append(suit_order_information(quotation_action=False))
    # Old service-option section URLs remain valid signposts to the top panel.
    parts.append('<span id="service-options-suits" class="service-anchor" aria-hidden="true"></span>')
    cards = []
    for category in categories:
        label = "Explore Men's Suits" if category['filterValue'] == 'men' else "Explore Women's Suits"
        cards.append('<a class="suit-browse-card" href="' + text(category['landingRoute']) + '"><h3>' + text(category['name']) + '</h3><p>' + text(category['description']) + '</p><span>' + text(label) + ' <span aria-hidden="true">→</span></span></a>')
    if cards:
        wedding = data['scope']['items'][1]
        cards.append('<a class="suit-browse-card" href="/services/wedding-tailoring/"><h3>' + text(wedding['title']) + '</h3><p>' + text(wedding['description']) + '</p><span>' + text(wedding['title']) + ' <span aria-hidden="true">→</span></span></a>')
        parts.insert(0, section('suit-categories', data['categories'], '<div class="suit-browse-grid">' + ''.join(cards) + '</div>'))
    parts.append(related_cards(data['related'], 'Suit-Related Services', 'suit-related-services'))
    parts.append(faq_section(data['faqIds'], 'Suit Tailoring FAQs', 'suit-faqs'))
    parts.append(section('suit-enquiry', data['final'], ''))
    tools = service_tools('suits')
    hook = '<span class="mr-service-trigger-short" aria-hidden="true">Info</span>'
    if tools.count(hook) != 1:
        raise ValueError('Review the Suits edge tab after shared trigger changes')
    tools = tools.replace(hook, hook + '<span class="service-edge-label" aria-hidden="true">Service Information &amp; Options</span>')
    return ('<div class="service-homepage suits-homepage">' + cover
            + '<div class="service-information-layout mr-service-information-layout">' + tools
            + '<div class="service-information-main">' + ''.join(parts) + '</div></div></div>')


def styletext():
    return (ROOT / '_templates/service-homepages.css').read_text()
