"""Main homepage composition: shared destinations, approved media and editable copy.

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
        if item.get('quotationOpen'):
            if item['quotationOpen'] not in ('garment', 'basket', 'onsite'):
                raise ValueError('Unknown homepage quotation action')
            attributes += ' data-quotation-open="' + item['quotationOpen'] + '"'
        if item.get('navOpen'):
            if item['navOpen'] != 'what-we-make':
                raise ValueError('Unknown garment navigation group')
            attributes += ' data-nav-open="what-we-make"'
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


def contact_section():
    """Keep the protected support form in its original final-page position."""
    from build_homepage import Section
    source = (ROOT / '_templates/homepage-sections.html').read_text()
    parser = Section(source, 'section', ('id', 'customer-support'))
    parser.feed(source)
    if parser.markup is None:
        raise ValueError('The approved homepage support section is required')
    return support(parser.markup)


def _text_link(route, label):
    return '<div class="section-action"><a class="tailor-text-link" href="' + href(route) + '">' + text(label) + ' <span aria-hidden="true">→</span></a></div>'


def clothing_destinations():
    """Extend the suit galleries with the complete authoritative category registry.

    These are editorial destinations, not a second catalogue or guessed photo
    assignments. The original men's/women's moving galleries remain intact.
    """
    from universal_quotation import configuration
    categories = configuration()['categories']
    return ('<div class="home-clothing-destinations" id="clothing"><h3>Explore More Custom-Made Clothing</h3>'
            '<p>Choose the garments you want to discuss. Designs, fabric, fit and feasibility are confirmed with our team.</p>'
            '<nav aria-label="Clothing categories"><ul>' + ''.join(
                '<li><a data-home-clothing-category="' + text(item['id']) + '" href="' + href(item['route']) + '">' + text(item['name']) + '</a></li>'
                for item in categories) + '</ul></nav></div>')


def photo_highlights():
    """Home choices project existing garment/service authorities, never another catalogue."""
    from shared_review_ui import outputs as shared_outputs
    from universal_quotation import configuration
    groups=json.loads(shared_outputs()[ROOT/'assets/shared-photo-groups.json'])['groups']
    groups.sort(key=lambda g:g.get('galleryRank',1000000))
    heroes=json.loads((ROOT/'_data/service-hero-images.json').read_text())['images']
    choices=[]
    choices += [(c['name'],c['route'],'category',c['id'])for c in configuration()['categories']]
    choices += [('Custom Tailoring','/services/custom-tailoring/','service','custom-tailoring'),('Alterations & Repairs','/services/alterations/','service','alterations'),('Garment Care','/services/garment-care/','service','garment-care'),('On-site Service','/services/mobile-fitting/','service','mobile-fitting'),('Express Tailoring','/services/express-tailoring/','service','express'),('VIP Guidance','/services/vip/','service','vip'),('Wedding & Ceremony','/services/wedding-tailoring/','service','wedding'),('Graduation Tailoring','/services/graduation-tailoring/','service','graduation'),('Custom Curtains & Installation','/services/curtains/','service','curtains')]
    used=set();cards=[]
    for label,route,kind,key in choices:
        group=None;photo=None;scope=''
        if kind=='category' and key=='uniforms-group-orders':
            group=next((g for g in groups if g['id']=='royal-blue-crimson-family-ceremony-2026-12-27'),None)
        elif kind in {'gallery','category'}:
            group=next((g for g in groups if g['id']not in used and (kind=='gallery'or key in g.get('categoryIds',[]))),None)
        elif key=='curtains':group=next((g for g in groups if g['id']=='stock-curtain-modern-living-room-sheer'),None)
        elif key in heroes:
            photo=heroes[key];scope='Illustrative service presentation'
        elif key=='express':group=next((g for g in groups if g['id']not in used and 'mens-suits'in g.get('categoryIds',[])),None)
        elif key=='wedding':group=next((g for g in groups if g['id']=='royal-blue-crimson-family-ceremony-2026-12-27'),None)
        elif key=='graduation':group=next((g for g in groups if g['id']=='graduation-ceremony-coordinated-couple-2026-12-27'),None)
        if group:used.add(group['id']);photo=group['images'][0];scope='Stock illustration — not completed Mr Sewing work'if group.get('stockIllustration')else'Made by Mr Sewing'if group['kind']=='project'else'Design inspiration'
        visual=''
        if photo:
            from urllib.parse import quote
            path=photo['src'].lstrip('/');source=photo.get('thumb')or photo['src'];srcset=photo.get('srcset','')
            if not srcset:
                delivery=json.loads((ROOT/'_data/image-delivery.json').read_text()).get(path,{})
                variants=delivery.get('variants',[]);srcset=', '.join('/'+quote(v['src'],safe='/')+' '+str(v['width'])+'w'for v in variants if v['src'].endswith('.webp'))
                if srcset:srcset+=', '
                srcset+=photo['src']+' '+str(photo['width'])+'w'
                if variants:source='/'+quote(variants[0]['src'],safe='/')
            visual='<img src="'+text(source)+'" srcset="'+text(srcset)+'" sizes="(max-width:760px) 44vw, (max-width:1100px) 30vw, 240px" data-no-photo-viewer width="'+str(photo['width'])+'" height="'+str(photo['height'])+'" loading="lazy" decoding="async" alt="'+text(scope+': '+photo['alt'])+'">'
        if not photo:visual='<span class="home-highlight-blank" aria-hidden="true"></span>'
        cards.append('<li><a data-home-service-choice href="'+href(route)+'">'+visual+'<strong>'+text(label)+'</strong>'+('<span class="home-highlight-kind">'+text(scope)+'</span>'if scope else'')+'</a></li>')
    return ''.join(cards)


def _services(record):
    from customer_site import service_map
    from homepage_video_cards import render as video_cards
    services = service_map()
    cards = []
    for index, item in enumerate(record['cards']):
        destination = services[item['destinationId']]
        # Retain the original Main editorial card composition and its visual
        # hierarchy while exposing the four independently approved services.
        cards.append('<a class="tailoring-primary-card p1-service-card' + (' tailoring-main-card' if index == 0 else ' tailoring-vip-card')
                     + '" data-service-card="' + text(item['destinationId']) + '" href="' + href(destination['route']) + '">'
                     '<span class="tailoring-card-kicker">' + text(item['kicker']) + '</span><h3>' + text(item['title']) + '</h3><p>'
                     + text(item['description']) + '</p><span class="tailoring-card-link">' + text(item['action']) + ' <span aria-hidden="true">→</span></span></a>')
    # The compact mockup opening uses existing destinations only. Original
    # service explanations and approved films continue below, unabridged.
    choices = [
        ('Custom Tailoring', 'Suits, shirts & outfits', services['custom-tailoring']['route']),
        ('Uniforms', 'Uniforms & group orders', '/uniforms-group-orders/'),
        ('Alterations & Repairs', 'Repairs & better fit', services['alterations']['route']),
        ('Garment Care', 'Care for your garments', services['garment-care']['route']),
        ('Wedding Tailoring', 'Discuss your wedding suit', '/services/wedding-tailoring/'),
        ('On-site Service', 'Measurements & fittings', services['mobile-fitting']['route']),
        ('Custom Curtains & Installation', 'Amarido · made to measure', '/services/curtains/'),
    ]
    quick = ('<div class="home-shell home-service-choices"><p class="home-eyebrow">Tailoring and care</p><h2>What can we help with?</h2>'
             '<nav aria-label="Choose a tailoring or garment service"><ul class="home-service-choice-grid">'
             + photo_highlights()
             + '</ul></nav><a class="home-all-services" href="/services/">See all tailoring services <span aria-hidden="true">→</span></a></div>')
    journey = ('<div class="home-journey-preview"><div class="home-shell"><p class="home-eyebrow">Your tailoring journey</p><h2>From idea to fitting</h2>'
               '<ol><li><span>01</span> Share a design</li><li><span>02</span> Get a quote</li><li><span>03</span> Fittings</li></ol>'
               '<nav aria-label="Plan your tailoring visit"><a href="/measurements/">Measurements</a><a href="/faq/">FAQs</a><a href="/contact/#locations-heading">Visit the workshop</a></nav></div></div>')
    return ('<section class="home-services home-section tailoring-first-showcase" id="services" aria-labelledby="services-title">'
            + quick + '<div class="home-shell home-original-service-content">'
            + heading(record, 'services-title')
            + '<p class="home-wedding-link"><a href="/services/wedding-tailoring/">Explore wedding suits in Kigali <span aria-hidden="true">→</span></a></p>'
            + '<div class="tailoring-primary-grid">' + ''.join(cards) + '</div>'
            + '<div class="tailoring-photo-duo" role="group" aria-label="Suit design reference videos">' + video_cards() + '</div>'
            + feature() + '</div></section>')


def _information(record):
    from service_pricing import pricing_model
    cards = '<div class="tailor-info-grid">' + ''.join(
        '<a href="' + href(item['href']) + '"><strong>' + text(item['title']) + '</strong><span>'
        + text(item['description']) + '</span><small>' + text(item['action']) + ' <span aria-hidden="true">→</span></small></a>'
        for item in record['cards']) + '</div>'
    from commercial_policy import chooser
    pricing = chooser()
    information = ('<p class="home-information-action"><button type="button" class="home-button home-button-outline" '
                   'data-service-information-open>Service Information &amp; Options</button></p>')
    return section('customer-information', 'tailor-essentials', record, cards + pricing + information)


def render_sections():
    """Restore Main's acquisition sequence through current shared authorities.

    The 4 December owner instruction restores Main's visual composition. It
    does not roll back policy, publication, enquiry, consent or SEO sources.
    """
    from homepage_galleries import suit_section, completed_work_rail
    from payment_methods import payment_methods
    from service_experience import service_tools
    data = content()
    from homepage_resources import hero_media
    source = (ROOT / '_templates/homepage-tailoring.html').read_text().replace('{{homepage_hero_media}}',hero_media())
    backdrop = re.search(r'<div class="hero-backdrop">.*?</div>', source, re.S).group()
    emphasis = ' <em>' + text(data['hero']['emphasis']) + '</em>' if data['hero'].get('emphasis') else ''
    tagline = '<p class="hero-tagline">' + text(data['hero']['tagline']) + '</p>' if data['hero'].get('tagline') else ''
    hero = '<section class="hero-section tailoring-first-hero" data-phase-section="hero" aria-labelledby="hero-title">' + backdrop + '<div class="home-shell hero-grid"><div class="hero-content"><p class="home-eyebrow">' + text(business_display()['brand_intro']) + '</p><h1 id="hero-title">' + text(data['hero']['title']) + emphasis + '</h1>' + tagline + '<p class="hero-description">' + text(data['hero']['description']) + '</p><div class="hero-actions tailoring-hero-actions">' + actions(data['hero']['actions']) + '</div></div></div></section>'
    process = '<ol class="tailor-process-grid">' + ''.join('<li><span>' + f'{index:02d}' + '</span><strong>' + text(item['title']) + '</strong><p>' + text(item['description']) + '</p></li>' for index, item in enumerate(data['process']['steps'], 1)) + '</ol>'
    benefits = '<div class="tailor-benefit-grid">' + ''.join('<article><strong>' + text(item['title']) + '</strong><p>' + text(item['description']) + '</p></article>' for item in data['benefits']['cards']) + '</div>'
    options = '<div class="tailor-options-grid">' + ''.join('<a href="' + href(item['href']) + '"><span class="tailor-option-label">' + f'{index:02d}' + ' · ' + text(item['kicker']) + '</span><h3>' + text(item['title']) + '</h3><p>' + text(item['description']) + '</p><span>' + text(item['action']) + ' <span aria-hidden="true">→</span></span></a>' for index, item in enumerate(data['options']['cards'], 1)) + '</div>'
    programs = '<div class="tailor-programs-grid">' + ''.join('<a href="' + href(item['href']) + '"><strong>' + text(item['title']) + '</strong><span>' + text(item['description']) + '</span></a>' for item in data['programs']['cards']) + '</div>'
    final = ('<section class="home-section tailor-final" id="tailoring-final" aria-labelledby="tailor-final-title"><div class="home-shell"><p class="home-eyebrow">'
             + text(data['final']['eyebrow']) + '</p><h2 id="tailor-final-title">' + text(data['final']['title']) + '</h2><p>' + text(data['final']['description'])
             + '</p></div></section>')
    suits = suit_section()
    if not suits.endswith('</div></section>'):
        raise ValueError('Suit collection shell changed; review the homepage category placement')
    suits = suits[:-len('</div></section>')] + clothing_destinations() + '</div></section>'
    # Contact labels and the edge control have one shared service authority.
    tools = service_tools('custom-tailoring')
    return {
        'hero': hero,
        'made_by_mr_sewing': completed_work_rail(),
        'service_tools': tools,
        'services': _services(data['services']),
        'information': _information(data['information']),
        'process': section('tailoring-process', 'tailor-process', data['process'], process + _text_link(data['process']['href'], data['process']['action'])),
        'suit_collections': suits,
        'benefits': section('tailoring-benefits', 'tailor-benefits', data['benefits'], benefits + _text_link(data['benefits']['href'], data['benefits']['action'])),
        'options': section('order-options', 'tailor-options', data['options'], options),
        'programs': section('customer-programs', 'tailor-programs', data['programs'], programs),
        'final': final,
        'payment_methods': '<section id="payment-methods" class="home-section home-payments"><div class="home-shell"><div class="section-heading centered"><p class="home-eyebrow">Pay with confidence</p><h2>Payment Methods</h2><p>Before paying, contact our team to confirm the amount due, available payment arrangement and verified instructions.</p></div>' + payment_methods() + '</div></section>',
        'contact': contact_section(),
    }
