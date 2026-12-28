"""Reusable service assistance, contact, pricing and on-site presentation.

This module owns presentation only. Lazy information fragments are compiled
from the same authorities as public information pages, never a second policy
store. Opening a panel does not submit a request, accept Terms or track a lead.
"""
from __future__ import annotations

from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ('custom-tailoring', 'suits', 'alterations', 'garment-care', 'mobile-fitting', 'vip', 'curtains', 'express', 'wedding-tailoring', 'graduation-tailoring')
PRIMARY = ('custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting')
TOPICS = (
    ('payments', 'Payments & Express Service', '/payments/'),
    ('benefits', 'Offers, Discounts & Benefits', '/benefits/'),
    ('delivery', 'Shipping & Delivery', '/delivery-and-collection/'),
    ('onsite', 'On-site Service', '/services/mobile-fitting/'),
    ('fabric', 'Fabric Guide', '/guides/fabrics/'),
    ('measurements', 'Measurements & Fittings', '/measurements/'),
    ('policies', 'Policies & Conditions', '/customer-information/#cancellations'),
    ('privacy', 'Privacy Policy', '/privacy-policy/'),
    ('refund', 'Refunds & Cancellation', '/refund-policy/'),
    ('faq', 'Frequently Asked Questions', '/faq/'),
    ('support', 'Contact & Customer Support', '/customer-support/'),
)


def _service(service):
    if service not in SERVICES:
        raise ValueError('Unknown service assistance scope')
    return service


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


def _label(service):
    return {
        'custom-tailoring': 'Custom Tailoring', 'suits': 'Suits',
        'alterations': 'Alterations & Repairs', 'garment-care': 'Garment Care',
        'mobile-fitting': 'On-site Service', 'vip': 'VIP Services', 'curtains': 'Custom Curtains & Installation', 'express': 'Express Service',
        'wedding-tailoring': 'Wedding & Civil Wedding Tailoring', 'graduation-tailoring': 'Graduation Tailoring',
    }[_service(service)]


def quote_route(service):
    _service(service)
    if service == 'curtains':
        return '#curtain-enquiry'
    if service == 'express':
        return '/services/express-tailoring/#express-service-choice'
    if service in {'wedding-tailoring','graduation-tailoring'}:
        return '/services/custom-tailoring/special-order/'
    return ('/services/custom-tailoring/special-order/' if service == 'custom-tailoring'
            else '/request/custom-tailoring/?suit=1' if service == 'suits'
            else '/request/' + service + '/')


def _icon(name):
    paths = {
        'call': '<path d="M5 3h4l2 5-3 2a15 15 0 0 0 6 6l2-3 5 2v4a2 2 0 0 1-2 2A18 18 0 0 1 3 5a2 2 0 0 1 2-2Z"/>',
        'whatsapp': '<path d="m3 21 1.5-5A9 9 0 1 1 8 20Z"/><path d="M8 7c0 5 4 9 9 9l1-3-3-1-1 1-3-3 1-1-1-3Z"/>',
        'quote': '<path d="M4 3h16v18l-4-2-4 2-4-2-4 2ZM8 7h8M8 11h8M8 15h4"/>',
        'information': '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7v1"/>',
    }
    return '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + paths[name] + '</svg>'


def contact_actions(service, css='mr-service-contact-bar', inner=False):
    """Use verified contacts and existing journeys; links remain native fallbacks."""
    _service(service)
    business = json.loads((ROOT / '_data/business.json').read_text())
    number = business['telephone']
    if not re.fullmatch(r'\+[0-9]{7,15}', number):
        raise ValueError('A verified business telephone is required')
    if service == 'custom-tailoring':
        message = json.loads((ROOT / '_data/homepage-content.json').read_text())['designMessage']
    else:
        message = json.loads((ROOT / '_data/service-contact-actions.json').read_text())['messages'][service]
    chat = '/whatsapp/?' + urlencode({'text': message})
    rows = [
        ('call', 'Call', 'tel:' + number),
        ('whatsapp', 'WhatsApp', chat),
        ('quote', 'Request a Quote', quote_route(service)),
    ]
    return ('<nav class="' + escape(css, quote=True) + '" data-service-contact-bar'
            + (' data-service-panel-contact' if inner else '')
            + ' aria-label="' + escape(_label(service), quote=True) + ' contact actions">'
            + ''.join('<a data-service-contact="' + key + '" href="' + escape(url, quote=True)
                      + '">' + _icon(key) + '<span>' + label + '</span></a>' for key, label, url in rows)
            + '</nav>')


def topic_model(service):
    _service(service)
    if service == 'curtains':
        return [{'id': 'curtains', 'label': 'Curtain Consultation & Quotation', 'route': '/services/curtains/#curtain-process', 'asset': '/assets/service-information/curtains.json', 'secondary': False}] + [
            {'id': key, 'label': label, 'route': route, 'asset': '/assets/service-information/' + key + '.json', 'secondary': False}
            for key, label, route in TOPICS if key in {'privacy', 'refund', 'support'}]
    result = []
    for key, label, route in TOPICS:
        if key == 'fabric' and service not in {'custom-tailoring', 'suits', 'wedding-tailoring', 'graduation-tailoring'}:
            continue
        # Policy subdocuments are reached inside Policies & Conditions rather
        # than repeated in the first-level topic navigation.
        result.append({'id': key, 'label': label, 'route': route,
                       'asset': '/assets/service-information/' + key + '.json',
                       'secondary': key in {'privacy', 'refund'}})
    return result


def _topic_links(rows, css=''):
    return '<nav class="' + escape(css, quote=True) + '" aria-label="Service information topics"><ul>' + ''.join(
        '<li><a href="' + escape(row['route'], quote=True) + '" data-service-topic="' + row['id'] + '">'
        + escape(row['label']) + '<span aria-hidden="true">→</span></a></li>'
        for row in rows if not row.get('secondary')) + '</ul></nav>'


def service_tools(service, contacts=True):
    """One scoped persistent helper, with usable dedicated-URL no-JS fallback."""
    _service(service)
    rows = topic_model(service)
    heading = 'Service Information &amp; Options'
    return ('<aside class="mr-service-tools" data-service-experience="' + service + '">'
            '<details class="mr-service-assistance"><summary data-service-information-open aria-label="Info Service Information &amp; Options Everything you need to know before ordering." aria-haspopup="dialog" aria-controls="mrServiceInformation" aria-expanded="false">'
            + _icon('information') + '<span class="mr-service-trigger-short" aria-hidden="true">Info</span><span><strong>' + heading + '</strong>'
            ' <small>Everything you need to know before ordering.</small></span></summary>'
            + _topic_links(rows, 'mr-service-fallback-topics') + '</details></aside>'
            + (contact_actions(service) if contacts else '')
            + '<dialog id="mrServiceInformation" class="mr-service-information" aria-labelledby="mrServiceInfoTitle">'
            '<header class="mr-service-info-header"><button type="button" data-service-info-back hidden aria-label="Back to information topics">← Back</button>'
            '<div><h2 id="mrServiceInfoTitle">' + heading + '</h2><p>Everything you need to know before ordering.</p></div>'
            '<button type="button" data-service-info-size aria-expanded="false" aria-label="Expand information panel to full screen">Expand</button>'
            '<button type="button" data-service-info-close aria-label="Close Service Information & Options">×</button></header>'
            '<div class="mr-service-info-scroll" data-service-info-content tabindex="-1">'
            '<div data-service-info-home>' + _topic_links(rows, 'mr-service-topic-menu') + '</div>'
            '<div data-service-info-view hidden><p data-service-info-status role="status" aria-live="polite"></p><article data-service-info-article></article></div></div>'
            + contact_actions(service, 'mr-service-panel-contact', inner=True)
            + '</dialog><script type="application/json" data-service-experience-config>'
            + _json({'service': service, 'topics': rows}) + '</script>')


def onsite_information():
    """One shared full projection for page, component and information panel."""
    from phase_two_pages import onsite_information as information
    return information()


def onsite(service='custom-tailoring'):
    _service(service)
    image = json.loads((ROOT / '_data/service-hero-images.json').read_text())['images']['mobile-fitting']
    return ('<section class="mr-onsite-component" data-onsite-component data-phase-section="onsite" aria-labelledby="onsite-heading">'
            '<img src="' + escape(image['src'], quote=True) + '" width="' + str(image['width']) + '" height="' + str(image['height'])
            + '" alt="' + escape(image['alt'], quote=True) + '" loading="lazy" decoding="async">'
            '<div><p class="home-eyebrow">Independent or order-linked appointment</p><h2 id="onsite-heading">On-site Service</h2>'
            '<p>One complete professional appointment package at your agreed location, including seven activities within the reserved time. Scope, workload, availability and complete charges require confirmation.</p>'
            '<details data-service-onsite><summary>Explore On-site Service</summary>' + onsite_information()
            + '</details></div></section>')


def pricing(service):
    _service(service)
    from service_pricing import pricing_model
    model = pricing_model(service)
    rows = model.get('rows', [])
    if not isinstance(rows, list) or not rows:
        raise ValueError('An approved price or quotation inventory is required')
    body = '<dl class="mr-service-price-list">'
    for row in rows:
        label, display = row.get('label'), row.get('display')
        if not isinstance(label, str) or not label or not isinstance(display, str) or not display:
            raise ValueError('Pricing needs source-qualified labels and displays')
        body += '<div><dt>' + escape(label) + '</dt><dd>' + escape(display) + '</dd></div>'
    body += '</dl>'
    for note in model.get('notes', []):
        body += '<p>' + escape(note) + '</p>'
    body += ('<p><a class="home-button home-button-gold" href="' + escape(quote_route(service), quote=True)
             + '">Request a Quotation</a></p><p><a href="/payments/" data-service-topic="payments">Payment &amp; Express arrangements</a></p>')
    return ('<section class="mr-pricing-component" data-pricing-component data-phase-section="pricing" aria-labelledby="pricing-heading"><h2 id="pricing-heading">Pricing</h2>'
            '<p>Explore our prices and quotation options.</p><details data-service-pricing><summary>Explore Pricing</summary>' + body + '</details></section>')


class _Fragment(HTMLParser):
    """Extract informational page content while excluding executable/form chrome."""
    def __init__(self, source, clauses_only=False):
        super().__init__(convert_charrefs=False)
        self.parts = []
        self.main = False
        self.clauses_only = clauses_only
        self.depth = 0
        self.skip = 0
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == 'main':
            self.main = True
            return
        if not self.main:
            return
        if self.skip:
            if tag not in {'img', 'input', 'hr', 'br', 'meta', 'link', 'source', 'wbr'}:
                self.skip += 1
            return
        if tag in {'script', 'form', 'noscript'} or d.get('id') in {'refund-request', 'requestReview', 'requestSuccess'}:
            self.skip = 1
            return
        if self.clauses_only and not self.depth:
            if tag != 'section' or not re.fullmatch(r'[1-9][0-9]*', d.get('id', '')):
                return
        if tag not in {'img', 'input', 'hr', 'br', 'meta', 'link', 'source', 'wbr'}:
            self.depth += 1
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if tag == 'main':
            self.main = False
            return
        if not self.main:
            return
        if self.skip:
            self.skip -= 1
            return
        if self.depth:
            self.parts.append('</' + tag + '>')
            self.depth -= 1

    def handle_data(self, data):
        if self.main and self.depth and not self.skip:
            self.parts.append(data)

    def handle_entityref(self, name):
        if self.main and self.depth and not self.skip:
            self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        if self.main and self.depth and not self.skip:
            self.parts.append('&#' + name + ';')


def _clean_fragment(source):
    # Builders own this source; remove active handlers/embedded assets even if a
    # future informational renderer accidentally includes them. Unsafe schemes
    # fail the build instead of becoming panel markup.
    source = re.sub(r'<script\b[^>]*>[\s\S]*?</script>', '', source, flags=re.I)
    source = re.sub(r'\s+on[a-z]+\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)', '', source, flags=re.I)
    if re.search(r'<(?:iframe|object|embed|form|style|link)\b|(?:href|src)\s*=\s*["\']\s*(?:javascript|data|vbscript):', source, re.I):
        raise ValueError('Information fragments must contain safe informational markup only')
    source = re.sub(r'<h1\b', '<h2', source, flags=re.I)
    source = re.sub(r'</h1>', '</h2>', source, flags=re.I)
    return source


def topic_content(key):
    """Compile one body from existing page/fact authorities, never live fetches."""
    from service_information import render_destination
    if key in {'payments', 'benefits', 'delivery'}:
        route = next(row[2] for row in TOPICS if row[0] == key)
        return _clean_fragment(render_destination(route))
    if key == 'onsite':
        return onsite_information()
    if key == 'fabric':
        from fabric_classifications import information_fragment
        return _clean_fragment(information_fragment())
    if key == 'policies':
        return ('<p>Read the current agreement and the policies relevant to your request. Reading a document does not accept it or confirm a service.</p>'
                '<ul><li><a href="/terms-and-conditions/current/">Read Terms &amp; Conditions</a></li>'
                '<li><a href="/refund-policy/" data-service-topic="refund">Refunds &amp; Cancellation</a></li>'
                '<li><a href="/privacy-policy/" data-service-topic="privacy">Privacy Policy</a></li></ul>')
    if key == 'faq':
        from faq_help import catalogue
        from customer_information import expand
        _, topics, questions, _ = catalogue()
        content = '<p>Find answers by topic. Shared commercial answers are generated from the same approved sources as the FAQ information centre.</p>'
        for topic in topics:
            content += '<section><h2>' + escape(topic['title']) + '</h2>'
            for ident in topic['questions']:
                row = questions[ident]
                content += '<details><summary>' + escape(row['question']) + '</summary><div>' + expand(row['answer']) + '</div></details>'
            content += '</section>'
        return _clean_fragment(content)
    if key in {'privacy', 'refund', 'measurements', 'support'}:
        from customer_site import information
        route = next(row[2] for row in TOPICS if row[0] == key)
        source = information(route)
        return _clean_fragment(''.join(_Fragment(source, clauses_only=key in {'privacy', 'refund'}).parts))
    raise ValueError('Unknown service information topic')


def outputs():
    from phase_two_pages import onsite_styles
    result = {ROOT / 'assets/service-experience.js': (ROOT / '_templates/service-experience.js').read_text(),
              ROOT / 'assets/service-experience.css': (ROOT / '_templates/service-experience.css').read_text() + onsite_styles()}
    for key, label, route in TOPICS:
        result[ROOT / 'assets/service-information' / (key + '.json')] = _json({
            'schemaVersion': 1, 'id': key, 'title': label, 'route': route, 'html': topic_content(key)}) + '\n'
    result.update(__import__('shared_service_controls').outputs())
    return result


def decorate(source, path=None):
    source = __import__('shared_service_controls').decorate(source, path)
    if not any(marker in source for marker in ('data-service-experience', 'data-onsite-component', 'data-pricing-component')):
        return source
    # Finalization regenerates metadata and shared controllers before this
    # decorator. Reinsert our assets at the same final cascade/execution slot
    # on every pass so repeated build/check never reorder committed output.
    source = re.sub(r'<link\b[^>]*href=["\']/assets/service-experience[.]css(?:\?[^"\']*)?["\'][^>]*>', '', source)
    source = re.sub(r'<script\b[^>]*src=["\']/assets/service-experience[.]js(?:\?[^"\']*)?["\'][^>]*>\s*</script>', '', source)
    css = '<link rel="stylesheet" href="/assets/service-experience.css?v=20261202">'
    js = '<script src="/assets/service-experience.js?v=20261202" defer></script>'
    source = source.replace('</head>', css + '</head>', 1)
    return source.replace('</body>', js + '</body>', 1)
