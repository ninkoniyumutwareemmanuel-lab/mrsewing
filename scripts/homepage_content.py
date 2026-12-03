"""H01 content projection: shared destinations, approved media and editable copy.

This module renders only the homepage. Service policies, pricing, eligibility,
designs and request state remain with their existing authorities.
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def content():
    data = json.loads((ROOT / '_data/homepage-content.json').read_text())
    if data.get('schemaVersion') != 1:
        raise ValueError('Unsupported homepage content schema')
    return data


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Homepage copy must be non-empty text')
    return escape(value, quote=True)


def href(value):
    from urllib.parse import urlsplit
    if not isinstance(value, str) or '\\' in value or any(ord(c) < 32 for c in value):
        raise ValueError('Homepage destination must be a local route')
    if not value.startswith('/') or value.startswith('//'):
        business = json.loads((ROOT / '_data/business.json').read_text())
        number = re.sub(r'\D', '', business['telephone'])
        url = urlsplit(value)
        if url.scheme != 'https' or url.netloc != 'wa.me' or url.path != '/' + number:
            raise ValueError('External homepage actions must use the verified WhatsApp number')
    return text(value)


def heading(record, ident):
    description = '<p>' + text(record['description']) + '</p>' if record.get('description') else ''
    return '<div class="section-heading centered"><p class="home-eyebrow">' + text(record['eyebrow']) + '</p><h2 id="' + ident + '">' + text(record['title']) + '</h2>' + description + '</div>'


def section(ident, classes, record, body):
    # Preserve established homepage heading anchors through the source refactor.
    title_id = {
        'customer-information': 'tailor-essentials-title',
        'tailoring-process': 'tailor-process-title',
        'tailoring-benefits': 'tailor-benefits-title',
        'order-options': 'tailor-options-title',
        'customer-programs': 'tailor-programs-title',
        'tailoring-final': 'tailor-final-title',
    }.get(ident, ident + '-title')
    return '<section class="home-section ' + classes + '" id="' + ident + '" aria-labelledby="' + title_id + '"><div class="home-shell">' + heading(record, title_id) + body + '</div></section>'


def design_contact():
    from urllib.parse import urlencode
    return '/whatsapp/?' + urlencode({'text': content()['designMessage']})


def actions(items):
    from customer_interface import action
    result = []
    for index, item in enumerate(items):
        target = design_contact() if item.get('designContact') else item['href']
        label = item.get('label') or action(item['action'])
        attributes = ' data-whatsapp-modal' if item.get('designContact') else ''
        classes = 'home-button home-button-gold' if index == 0 else 'home-button tailoring-outline'
        result.append('<a class="' + classes + '"' + attributes + ' href="' + href(target) + '">' + text(label) + '</a>')
    return ''.join(result)


def feature(settings=None):
    """Resolve a deliberately featured photo through the effective public loader.

    The settings select an existing design/image; they never confer permission.
    A held/removed design cannot remain visible through this homepage module.
    """
    from build_collections import load, picture
    settings = settings or json.loads((ROOT / '_data/media-library-settings.json').read_text())
    selected = settings['homepage'].get('featuredDesign')
    if not selected:
        return ''
    design = next((d for d in load()[0] if d['id'] == selected['designId']), None)
    if not design:
        return ''
    image = next((i for i in design['images'] if i['src'] == selected['imageSrc']), None)
    if not image:
        return ''
    record = content()['feature']
    photo = re.sub(r'sizes="[^"]*"', 'sizes="(min-width: 761px) 600px, 100vw"', picture(image))
    return '<a class="tailoring-feature-photo" href="' + href(record['href']) + '">' + photo + '<span>' + text(record['title']) + ' <span aria-hidden="true">→</span></span></a>'


def business_display():
    business = json.loads((ROOT / '_data/business.json').read_text())
    information = json.loads((ROOT / '_data/customer-information.json').read_text())
    contact = json.loads((ROOT / '_data/contact-v2.json').read_text())
    number = re.sub(r'\D', '', business['telephone'])
    display = ('+' + number[:3] + ' ' + ' '.join(number[i:i+3] for i in range(3, len(number), 3))) if len(number) == 12 else business['telephone']
    workshop = contact['mainWorkshop']
    return {
        'support_phone': business['telephone'], 'support_phone_display': display,
        'support_whatsapp_number': number, 'support_email': business['email'],
        'support_workshop_address': workshop['streetAddress'] + ', ' + workshop['addressLocality'],
        'brand_intro': business['name'].upper() + ' · ' + information['location'].upper(),
    }


def support(markup):
    """Replace display/link facts only; never rebuild the protected support form."""
    for key, value in business_display().items():
        markup = markup.replace('{{' + key + '}}', text(value))
    return markup


def support_disclosure():
    """Retain the existing working support form within the approved Services section."""
    from build_homepage import Section
    parser = Section((ROOT / '_templates/homepage-sections.html').read_text(), 'section', ('id', 'customer-support'))
    parser.feed(parser.source)
    if parser.markup is None:
        raise ValueError('The existing approved support form must be preserved')
    return '<details class="p1-support-disclosure"><summary>Questions before you start? Contact our team</summary>' + support(parser.markup) + '</details>'


def render_sections():
    """Owner-approved Phase One sequence over the existing shared authorities."""
    from phase_one_presentation import clothing_cards, latest_designs, service_cards, our_work, outfit_inspiration
    from service_experience import onsite
    data = content()
    source = (ROOT / '_templates/homepage-tailoring.html').read_text()
    backdrop = re.search(r'<div class="hero-backdrop">.*?</div>', source, re.S).group()
    hero = '<section class="hero-section tailoring-first-hero" data-phase-section="hero" aria-labelledby="hero-title">' + backdrop + '<div class="home-shell hero-grid"><div class="hero-content"><p class="home-eyebrow">' + text(business_display()['brand_intro']) + '</p><h1 id="hero-title">' + text(data['hero']['title']) + '</h1><p class="hero-description">' + text(data['hero']['description']) + '</p><div class="hero-actions tailoring-hero-actions">' + actions(data['hero']['actions']) + '</div></div></div></section>'
    return {'hero':hero, 'clothing':clothing_cards(), 'latest':latest_designs(), 'services':service_cards(support=support_disclosure()), 'onsite':onsite('custom-tailoring'), 'work':our_work(), 'inspiration':outfit_inspiration()}
