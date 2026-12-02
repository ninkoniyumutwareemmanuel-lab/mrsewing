"""Compact service information, using existing approved facts and request routes.

This is a presentation layer, not a new price, policy, form or contact database.
"""
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]


def contact_actions():
    result = json.loads((ROOT / '_data/service-contact-actions.json').read_text())
    result['label'] = __import__('customer_interface').action('whatsapp')
    return result


def whatsapp_url(service):
    phone = json.loads((ROOT / '_data/business.json').read_text())['telephone']
    digits = ''.join(character for character in phone if character.isdigit())
    assert digits and len(digits) <= 15
    return 'https://wa.me/' + digits + '?' + urlencode({'text': contact_actions()['messages'][service]})


def contact_link(service, css='home-button home-button-gold'):
    return '<a class="' + escape(css, quote=True) + '" href="' + escape(whatsapp_url(service), quote=True) + '">' + escape(contact_actions()['label']) + '</a>'


def combined_card(service='alterations'):
    """One coordinated request, retaining the department used to enter it."""
    if service not in {'alterations', 'garment-care'}:
        raise ValueError('Combined Repair & Care belongs to Alterations or Care')
    from customer_interface import action
    return '''<aside class="service-combined" aria-labelledby="combined-service-title">
      <h2 id="combined-service-title">Combined Repair &amp; Care</h2>
      <p>Arrange clothing alterations or repairs and professional garment cleaning through one coordinated enquiry.</p>
      <p class="service-small">Each service is assessed separately and included in an itemized quotation. There is no automatic combined-service discount. Additional paid work needs your approval, and the same applicable transport service is not charged twice.</p>
      <div class="service-contact-actions">''' + '<a class="home-button home-button-gold" href="/request/' + service + '/?combined=1">' + escape(action('requestQuote')) + '</a>' + contact_link('combined', 'home-button service-chat-button') + '</div></aside>'


def _section(title, content, ident=None, css=''):
    heading = escape(ident + '-heading', quote=True) if ident else None
    return '<section class="service-section ' + css + '"' + (' id="' + escape(ident, quote=True) + '" aria-labelledby="' + heading + '"' if ident else '') + '><h2' + (' id="' + heading + '"' if heading else '') + '>' + escape(title) + '</h2>' + content + '</section>'


def _paragraph(text):
    return '<p>' + escape(text) + '</p>'


def _list(items):
    return '<ul class="service-scope">' + ''.join('<li>' + escape(item) + '</li>' for item in items) + '</ul>'


def configuration():
    data = json.loads((ROOT / '_data/service-landings-content.json').read_text())
    if data.get('schemaVersion') != 1 or set(data.get('pages', {})) != {'alterations', 'garment-care', 'mobile-fitting', 'vip'}:
        raise ValueError('Unsupported service landing content')
    return data['pages']


def _actions(ident, link):
    from customer_interface import action
    return link('/request/' + ident + '/', action('requestQuote'), 'home-button home-button-gold') + contact_link(ident, 'home-button service-chat-button')


def _hub(topics):
    """Short links to dedicated destinations from the shared directory model."""
    from service_homepages import page_link
    from service_information import destination
    return '<div class="service-information-links">' + ''.join(page_link(destination(anchor), label, 'home-button service-information-button') for anchor, label in topics) + '</div>'


def _legacy(ident):
    return '<span class="service-anchor" id="service-info-' + ident + '" aria-hidden="true"></span>'


def content(service, hero, link):
    """Render scoped service information without duplicating forms or shared rules."""
    from customer_policies import facts
    from public_content import public_texts
    from service_homepages import faq_section, page_link
    from service_options import related_cards
    from service_information import destination, service_layout

    ident = service['id']
    record = configuration()[ident]
    cover, updated = re.subn(r'(<div class="service-hero-actions">).*?(</div>)', lambda match: match[1] + _actions(ident, link) + match[2], hero(ident), count=1, flags=re.S)
    if updated != 1:
        raise ValueError('Service hero must retain its shared action container')
    body = ''
    policy = facts()
    texts = public_texts(policy['texts'])
    scope_id = 'service-info-mobile' if ident == 'mobile-fitting' else 'service-categories'
    categories = '<div class="service-comparison service-category-grid">' + ''.join('<article><h3>' + escape(item['title']) + '</h3>' + _paragraph(texts[item['policyKey']] if item.get('policyKey') else item['description']) + '</article>' for item in record['categories']) + '</div>'
    body += _section(record['scopeTitle'], _paragraph(record['scopeIntro']) + categories, scope_id)
    if record.get('receipt'):
        body += _section(record['receiptTitle'], _paragraph(record['receipt']) + page_link(destination('delivery'), 'Shipping & Delivery'), 'service-garment-receipt')
    body += _section(record['assessmentTitle'], _paragraph(record['assessment']), 'service-assessment')
    requirements = _paragraph(record['requirementsIntro']) + _list(record['requirements'])
    if ident == 'alterations':
        requirements += _legacy('corrections') + '<p class="service-small">For fit or workmanship concerns, contact the team promptly for assessment. ' + page_link('/measurements/', 'Read Measurements & Fittings') + ' and ' + page_link('/terms-and-conditions/current/', 'the current Terms & Conditions') + '.</p>'
    body += _section(record['requirementsTitle'], requirements, 'service-requirements')
    body += _section(record['pricingTitle'], _legacy('payment') + _paragraph(record['pricing']) + _hub([('payments', 'Payments & Express Service')]), 'service-quotation')
    if ident in {'alterations', 'garment-care'}:
        timing = texts[policy['services'][ident]['timingTextKey']]
        body += _section('Service Turnaround', _paragraph(timing) + _paragraph('Tell us your preferred completion date before handover. An enquiry does not reserve capacity or confirm that date.'), 'service-info-timing')
    else:
        body += _section(record['timingTitle'], _paragraph(record['timing']), 'service-info-timing')
    process = '<ol class="service-steps">' + ''.join('<li><strong>' + escape(item['title']) + '</strong><span>' + escape(item['description']) + '</span></li>' for item in record['steps']) + '</ol>'
    body += _section('How to Arrange Your Service', process, 'service-process')
    body += _section(record['handoverTitle'], _paragraph(record['handover']), 'service-handover')
    if ident in {'alterations', 'garment-care'}:
        # Preserve old anchors without another set of universal policy cards.
        body += _legacy('charges') + _legacy('transport') + '<span class="service-anchor" id="service-options-' + ident + '" aria-hidden="true"></span>'
        body += combined_card(ident)
        if ident == 'garment-care':
            body += '<p class="service-small">For included suit-cleaning eligibility, ' + page_link(destination('benefits'), 'read Offers, Discounts & Benefits') + '. An included initial standard cleaning is not charged twice.</p>'
    else:
        body += _legacy('vip') + '<span class="service-anchor" id="service-options-' + ident + '" aria-hidden="true"></span>'
    body += related_cards(record['related'], 'Related Services', 'related-services-' + ident)
    body += faq_section(record['faqIds'], record['faqTitle'], 'service-faqs-' + ident)
    body += _section('Discuss Your Request', _paragraph('Share your requirements with our team or open the service request form for review.') + '<div class="service-contact-actions">' + _actions(ident, link) + '</div>' + '<p class="service-small">Opening WhatsApp lets you review and send a message. An enquiry does not confirm an accepted order or appointment.</p>' + '<p class="service-policy-links"><a href="/faq/">FAQs</a><a href="/terms-and-conditions/current/">Current Terms &amp; Conditions</a><a href="/refund-policy/">Refunds &amp; Cancellations</a><a href="/privacy-policy/">Privacy Policy</a></p>', 'service-enquiry')
    return '<div class="service-overview service-homepage">' + cover + service_layout(ident, body) + '</div>'
