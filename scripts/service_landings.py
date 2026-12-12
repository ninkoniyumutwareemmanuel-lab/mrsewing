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
    if ident in {'alterations', 'garment-care'}:
        return principal_content(service, hero, link)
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


def principal_content(service, hero, link):
    """Approved Phase One simple layouts; the existing request contracts stay intact."""
    from customer_policies import facts
    from public_content import public_texts
    from service_experience import service_tools, onsite, pricing
    from phase_one_presentation import section, service_cards, our_work, outfit_inspiration
    from service_homepages import faq_section, page_link

    ident = service['id']
    record = configuration()[ident]
    cover, changed = re.subn(r'(<div class="service-hero-actions">).*?(</div>)', lambda match: match[1] + _actions(ident, link) + match[2], hero(ident), count=1, flags=re.S)
    if changed != 1:
        raise ValueError('Principal service hero needs its existing action container')
    cover = cover.replace('<section class="service-hero"', '<section data-phase-section="hero" class="service-hero"', 1)
    categories = '<div class="p1-options-grid">' + ''.join('<article><h3>' + escape(row['title']) + '</h3>' + _paragraph(row['description']) + '</article>' for row in record['categories']) + '</div>'
    process = '<ol class="p1-process">' + ''.join('<li><h3>' + escape(row['title']) + '</h3>' + _paragraph(row['description']) + '</li>' for row in record['steps']) + '</ol>'
    requirements = _paragraph(record['requirementsIntro']) + '<ul class="p1-compact-list">' + ''.join('<li>' + escape(value) + '</li>' for value in record['requirements']) + '</ul>'
    receipt = '<span id="service-garment-receipt" class="service-anchor" aria-hidden="true"></span>' + _paragraph(record['receipt']) + '<div class="p1-handover"><h3>' + escape(record['handoverTitle']) + '</h3>' + _paragraph(record['handover']) + '</div><p>' + page_link('/delivery-and-collection/', 'Shipping & Delivery') + '</p>'
    policy = facts()
    timing_record = policy['services'][ident]
    timing = '<span id="service-info-timing" class="service-anchor" aria-hidden="true"></span><div class="p1-timing"><article><h3>Standard service estimate</h3><strong>' + escape(timing_record['standardTurnaround']) + '</strong></article><article><h3>Express service estimate</h3><strong>' + escape(timing_record['expressTurnaround']) + '</strong></article></div>'
    timing += _paragraph(public_texts(policy['texts'])[timing_record['timingTextKey']]) + '<p>' + page_link('/payments/', 'Payments & Express Service') + '</p>'
    combined = combined_card(ident)
    combined += '<details class="p1-inline-faq"><summary>' + escape(record['faqTitle']) + '</summary>' + faq_section(record['faqIds'], record['faqTitle'], 'service-faqs-' + ident) + '</details>'
    if ident == 'garment-care':
        combined += '<p class="service-small">For included suit-cleaning eligibility, ' + page_link('/benefits/', 'read Offers, Discounts & Benefits') + '. An included initial standard cleaning is not charged twice.</p>'

    from service_catalogue import service_catalogue
    body = '<div class="phase-one-page p1-principal-service service-overview" data-principal-service="' + ident + '">' + cover + service_catalogue(ident)
    if ident == 'alterations':
        body += section('how-it-works', 'How It Works', process + '<details class="p1-inline-faq"><summary>Alteration and repair options</summary>' + categories + '</details>', record['scopeIntro'])
        body += section('garment-assessment', 'Garment Assessment', '<span id="service-assessment" class="service-anchor" aria-hidden="true"></span>' + _paragraph(record['assessment']))
        body += section('collection-dropoff', 'Collection & Drop-off', receipt)
        fittings = '<span id="service-requirements" class="service-anchor" aria-hidden="true"></span>' + requirements + '<p>' + page_link('/measurements/', 'Measurement Guide') + ' · ' + page_link('/terms-and-conditions/current/', 'Read Terms & Conditions') + '</p>'
        body += section('measurements-fittings', 'Measurements & Fittings', fittings)
    else:
        educational = '<details class="p1-inline-faq"><summary>About dry cleaning</summary><p>Dry cleaning is a specialist process that uses a cleaning solvent rather than water as its main cleaning medium. Ask the team whether that process or another care arrangement is available and suitable for your garment. A dry-cleaning service is not confirmed by this guide.</p></details>'
        body += section('garment-care-services', 'Garment Care Services', categories + educational, record['scopeIntro'])
        body += section('how-to-request', 'How to Request', process + '<details class="p1-inline-faq"><summary>Prepare your care request</summary>' + requirements + '</details>')
        body += section('collection-dropoff', 'Collection & Drop-off', receipt)
        body += section('garment-assessment', 'Garment Assessment', '<span id="service-assessment" class="service-anchor" aria-hidden="true"></span>' + _paragraph(record['assessment']))
    body += section('standard-express', 'Standard & Express', timing)
    body += '<span id="service-quotation" class="service-anchor" aria-hidden="true"></span>' + pricing(ident)
    body += section('combined-arrangements', 'Alterations Alone or Combined Cleaning' if ident == 'alterations' else 'Cleaning Alone or Combined Alterations', combined)
    body += onsite(ident) + service_cards(exclude=ident, ident='other-services', title='Our Other Services') + our_work() + outfit_inspiration()
    body += '<span id="service-process" class="service-anchor" aria-hidden="true"></span><span id="service-handover" class="service-anchor" aria-hidden="true"></span><span id="service-enquiry" class="service-anchor" aria-hidden="true"></span>'
    from customer_policies import sections as legacy_sections
    for anchor, _title, _text in legacy_sections(ident):
        if 'id="service-info-' + anchor + '"' not in body:
            body += '<span id="service-info-' + escape(anchor, quote=True) + '" class="service-anchor" aria-hidden="true"></span>'
    body += '<span id="service-requirements" class="service-anchor" aria-hidden="true"></span>' if ident == 'garment-care' else ''
    body += '</div>' + service_tools(ident)
    return body
