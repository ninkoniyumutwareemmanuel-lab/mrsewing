"""S01 editorial projection; business rules, media and form contracts stay shared.

Custom clothing owns this page. Suits information belongs to the independent
I01 hub; old heading anchors remain compatible with shared links.
"""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def content_data(root=ROOT):
    data = json.loads((Path(root) / '_data/custom-tailoring-content.json').read_text())
    if data.get('schemaVersion') != 1 or data.get('pageId') != 'S01':
        raise ValueError('Unsupported Custom Tailoring content')
    return data


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Custom Tailoring copy must be non-empty text')
    return escape(value, quote=True)


def page_link(url, label, css='home-text-link'):
    # Editorial data cannot introduce an external host, script or private URL.
    if not isinstance(url, str) or not url.startswith('/') or url.startswith('//') or '\\' in url or any(ord(c) < 32 for c in url):
        raise ValueError('Custom Tailoring destinations must be local routes')
    return '<a class="' + text(css) + '" href="' + text(url) + '">' + text(label) + '</a>'


def paragraph(value):
    return '<p>' + text(value) + '</p>'


def section(ident, record, body):
    aliases = {
        'fabric-and-fitting': ['tailoring-hub-fabric-title'],
        'tailoring-process': ['tailoring-hub-intro'],
        'tailoring-conditions': ['tailoring-hub-essentials-title'],
        'tailoring-guidance': ['tailoring-hub-faq-title'],
        'tailoring-enquiry': ['tailoring-hub-final-title', 'tailoring-hub-additional'],
    }
    anchors = ''.join('<span class="s01-legacy-anchor" id="' + old + '" aria-hidden="true"></span>' for old in aliases.get(ident, []))
    return '<section class="release-section s01-section" aria-labelledby="' + ident + '">' + anchors + '<h2 id="' + ident + '">' + text(record['title']) + '</h2>' + (paragraph(record['description']) if record.get('description') else '') + body + '</section>'


def actions():
    return __import__('service_homepages').actions('custom-tailoring')


def render(service, hero):
    from customer_policies import facts
    from public_content import public_texts
    from service_homepages import hero as service_hero, faq_section
    from service_information import tailoring_payment_notice
    from service_experience import service_tools, onsite, pricing
    from phase_one_presentation import section as approved_section, clothing_cards, latest_designs, service_cards, our_work, outfit_inspiration

    data = content_data()
    policy = facts()
    texts = public_texts(policy['texts'])
    intro = dict(data['hero'])
    intro['title'] = 'Tailored to Your Style'
    cover = service_hero('custom-tailoring', intro).replace('<section class="service-hero"', '<section data-phase-section="hero" class="service-hero"', 1)
    cover = cover.replace('<p class="home-eyebrow">Our Service</p>', '<p class="home-eyebrow">Custom Tailoring · Kigali, Rwanda</p>', 1)

    scope = '<div class="p1-options-grid">' + ''.join('<article><h3>' + text(item['title']) + '</h3>' + paragraph(item['description']) + '</article>' for item in data['scope']['items']) + '</div>'
    combinations = '<ul class="p1-combinations">' + ''.join('<li data-tailoring-combination="' + text(item['id']) + '"><strong>' + text(item['fabric']) + '</strong><span>' + text(item['design']) + '</span></li>' for item in data['combinations']['items']) + '</ul>'
    fabric = '<span id="tailoring-hub-fabric-title" class="service-anchor" aria-hidden="true"></span><span id="custom-clothing" class="service-anchor" aria-hidden="true"></span><span id="tailoring-fabric-design-options" class="service-anchor" aria-hidden="true"></span><span id="fabric-and-fitting" class="service-anchor" aria-hidden="true"></span>' + scope + combinations
    from fabric_classifications import public_summary
    fabric += '<div class="p1-options-grid"><article><h3>Elegra Fabrics</h3>' + paragraph(public_summary('elegra')) + paragraph(public_summary('pricing')) + page_link('/guides/fabrics/#elegra-fabrics', 'Explore Elegra Fabrics') + '</article><article><h3>Patterned &amp; Special Fabrics</h3>' + paragraph(public_summary('patterned-special')) + paragraph(public_summary('availability')) + page_link('/guides/fabrics/#patterned-special-fabrics', 'Explore Patterned & Special Fabrics') + '</article></div>'
    fabric += '<details class="s01-detail"><summary>' + text(data['preparation']['ownFabricSummary']) + '</summary>' + paragraph(texts[data['preparation']['ownFabricPolicyKey']]) + '</details>'
    fabric += '<details class="p1-inline-faq"><summary>Fabric, design and measurement questions</summary>' + faq_section(data['faqIds'], 'Custom Tailoring FAQs', 'custom-tailoring-faqs') + '</details>'

    order = '<span class="service-anchor" id="tailoring-process" aria-hidden="true"></span><span class="service-anchor" id="tailoring-hub-intro" aria-hidden="true"></span><ol class="p1-process">' + ''.join('<li><h3>' + text(step['title']) + '</h3>' + paragraph(step['description']) + '</li>' for step in data['process']['steps']) + '</ol>'
    order += '<p>' + page_link('/measurements/', 'Read the Measurement Guide') + ' · ' + page_link('/delivery-and-collection/', 'Shipping & Delivery') + '</p>'
    tailoring = policy['services']['custom-tailoring']
    timing = '<span class="service-anchor" id="tailoring-hub-essentials-title" aria-hidden="true"></span><span class="service-anchor" id="service-info-timing" aria-hidden="true"></span><span class="service-anchor" id="tailoring-conditions" aria-hidden="true"></span><div class="p1-timing"><article><h3>Standard tailoring estimate</h3><strong>' + text(tailoring['standardTurnaround']) + '</strong></article><article><h3>Express tailoring estimate</h3><strong>' + text(tailoring['expressTurnaround']) + '</strong></article></div>'
    timing += paragraph(data['conditions']['description']) + paragraph(texts['policyProductionStart'])
    timing += tailoring_payment_notice(policy)
    timing += paragraph('Full payment must be verified before garment release.')
    timing += '<p>' + page_link('/payments/', 'Read Payments & Express Service') + '</p>'
    # Preserve the old useful signposts without copying complete shared policies.
    timing += ''.join('<span class="service-anchor" id="' + text(item['id']) + '" aria-hidden="true"></span>' for item in data['conditions']['details'] if item['id'] != 'service-info-timing')

    body = '<div class="phase-one-page p1-principal-service" data-principal-service="custom-tailoring">' + cover
    body += '<span id="tailoring-hub-categories" class="service-anchor" aria-hidden="true"></span>' + clothing_cards() + __import__('phase_two_pages').category_links() + latest_designs()
    body += approved_section('fabric-design', 'Fabric & Design Options', fabric, data['scope']['description'])
    body += approved_section('order-process', 'How to Place an Order', order)
    body += approved_section('standard-express', 'Standard & Express', timing)
    body += '<span id="service-options-custom-tailoring" class="service-anchor" aria-hidden="true"></span><span id="tailoring-pricing" class="service-anchor" aria-hidden="true"></span>' + pricing('custom-tailoring') + onsite('custom-tailoring')
    body += '<span id="tailoring-hub-additional" class="service-anchor" aria-hidden="true"></span><span id="tailoring-hub-final-title" class="service-anchor" aria-hidden="true"></span>' + service_cards(exclude='custom-tailoring', ident='other-services', title='Our Other Services') + our_work() + outfit_inspiration()
    body += '</div>' + service_tools('custom-tailoring')
    return body
