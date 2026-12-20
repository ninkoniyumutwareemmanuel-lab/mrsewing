"""Shared approved Phase One photography, never a second design catalogue.

All design/work projections use the existing publication-gated ordered loaders.
The small editorial configuration owns category actions and one labelled shirt
illustration only. It grants no merchandise or completed-work classification.
"""
from html import escape
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ('custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting')


def configuration():
    data = json.loads((ROOT / '_data/phase-one-presentation.json').read_text())
    if data.get('schemaVersion') != 1 or [c['id'] for c in data['categories']] != ['mensuits', 'womensuits', 'shirts', 'complete-outfits']:
        raise ValueError('Unsupported approved Phase One clothing presentation')
    return data


def link(route, label, css='home-text-link'):
    if not isinstance(route, str) or not route.startswith('/') or route.startswith('//') or '\\' in route or any(ord(c) < 32 for c in route):
        raise ValueError('Phase One links must use existing local destinations')
    return '<a class="' + escape(css, quote=True) + '" href="' + escape(route, quote=True) + '">' + escape(label) + '</a>'


def section(ident, title, body, introduction='', eyebrow=None):
    if not re.fullmatch('[a-z][a-z0-9-]*', ident):
        raise ValueError('Unsafe Phase One section identifier')
    return ('<section class="p1-section" id="' + ident + '" data-phase-section="' + ident + '" aria-labelledby="' + ident + '-title">'
            + ('<p class="home-eyebrow">' + escape(eyebrow) + '</p>' if eyebrow else '')
            + '<div class="p1-section-heading"><h2 id="' + ident + '-title">' + escape(title) + '</h2>'
            + ('<p>' + escape(introduction) + '</p>' if introduction else '') + '</div>' + body + '</section>')


def _picture(photo, eager=False, sizes='(min-width: 1000px) 280px, (min-width: 600px) 45vw, 46vw'):
    from build_collections import picture
    markup = picture(photo, eager=eager)
    markup = re.sub(r'sizes="[^"]*"', 'sizes="' + sizes + '"', markup)
    # A caller may promote a genuinely visible photograph; heroes remain highest priority.
    if eager:
        markup = markup.replace('fetchpriority="high"', 'fetchpriority="auto"')
    return markup


def clothing_cards():
    from build_collections import load
    from suit_references import audience_designs
    designs = load()[0]
    cards = []
    used_designs = set()
    for original in configuration()['categories']:
        entry = dict(original)
        if entry['id'] == 'shirts':
            entry.update(name='Men’s Shirts', href='/clothing/mens-shirts/', action='Explore Men’s Shirts')
        elif entry['id'] == 'complete-outfits':
            entry.update(href='/clothing/complete-outfits/', action='Explore Complete Outfits')
        image = entry.get('illustration')
        if image:
            path = ROOT / image['src'].lstrip('/')
            if hashlib.sha256(path.read_bytes()).hexdigest() != image['sha256']:
                raise ValueError('Review the approved illustration replacement before publication')
            from phase_one_image_delivery import attributes
            responsive = attributes(image, '(min-width: 1000px) 280px, (min-width: 600px) 45vw, 46vw')
            photo = '<img src="' + escape(image['src'], quote=True) + '" width="' + str(image['width']) + '" height="' + str(image['height']) + '" alt="' + escape(image['alt'], quote=True) + '"' + responsive + ' loading="lazy" decoding="async">'
            kind = 'Illustrative shirt reference'
        else:
            candidates = designs if entry['id'] == 'complete-outfits' else audience_designs(entry['audience'], designs)
            candidates = [design for design in candidates if design['id'] not in used_designs] or candidates
            if not candidates:
                continue  # Never publish an empty category or an invented photo.
            photo = _picture(candidates[0]['images'][0])
            used_designs.add(candidates[0]['id'])
            kind = 'Clothing design reference'
        cards.append('<a class="p1-clothing-card" data-clothing-card="' + entry['id'] + '" href="' + escape(entry['href'], quote=True) + '"><figure>' + photo + '<figcaption><span class="p1-photo-kind">' + kind + '</span><h3>' + escape(entry['name']) + '</h3><p>' + escape(entry['description']) + '</p><span class="p1-card-action">' + escape(entry['action']) + ' <span aria-hidden="true">→</span></span></figcaption></figure></a>')
    return section('clothing', 'Explore Our Clothing', '<div class="p1-clothing-grid">' + ''.join(cards) + '</div>', 'Choose a clothing direction, then discuss the design, fabric and fit that suit you.')


def latest_designs(limit=12):
    from build_collections import load, design_name, design_route, workmanship_label
    designs = load()[0][:limit]  # Shared sorting happens before the preview limit.
    if not designs:
        return ''
    cards = []
    for index, design in enumerate(designs):
        # This preview follows the service hero and clothing section (observed
        # y=2501 at the measured mobile viewport). Reveal the complete moving
        # row near the viewport rather than competing with its service hero.
        cards.append('<a class="p1-latest-card" data-design-id="' + design['id'] + '" href="' + escape(design_route(design), quote=True) + '"><figure>' + _picture(design['images'][0]) + '<figcaption><strong>' + escape(design_name(design)) + '</strong><span>' + escape(workmanship_label(design)) + '</span></figcaption></figure></a>')
    controls = '<div class="p1-gallery-controls"><button type="button" data-phase-gallery-prev aria-label="Previous design photographs">←</button><button type="button" data-phase-gallery-pause aria-pressed="false">Pause movement</button><button type="button" data-phase-gallery-next aria-label="Next design photographs">→</button></div>'
    gallery = '<div class="p1-gallery" data-phase-gallery role="region" aria-label="Latest approved clothing designs"><p class="p1-gallery-hint">Swipe in either direction or use the arrow controls to browse.</p>' + controls + '<div class="p1-gallery-track" data-phase-gallery-track tabindex="0" aria-label="Design photographs; use the left and right arrow keys">' + ''.join(cards) + '</div></div>'
    return section('latest-designs', 'Latest Designs', gallery + '<div class="p1-section-action">' + link('/collections/', 'Explore Outfits', 'home-button home-button-outline') + '</div>', 'Newly added eligible references come first. Every design is discussed and quoted individually.')


def service_cards(exclude=None, ident='services', title='Our Services', support=''):
    from customer_site import service_map
    images = json.loads((ROOT / '_data/service-hero-images.json').read_text())['images']
    descriptions = {
        'custom-tailoring': 'Clothing made around your design, fabric preferences and measurements, with a personalised quotation.',
        'alterations': 'Fit adjustments, resizing and repairs for the garments you already own, assessed before work is agreed.',
        'garment-care': 'Suitable cleaning, pressing and garment-care arrangements, confirmed after garment assessment.',
        'mobile-fitting': 'One professional appointment at an agreed location for measurements, fabric guidance, fittings and garment planning.',
    }
    labels = {'custom-tailoring': 'Custom Tailoring', 'alterations': 'Alterations & Repairs', 'garment-care': 'Garment Care', 'mobile-fitting': 'On-site Service'}
    cards = []
    for service in SERVICES:
        if service == exclude:
            continue
        image = images[service]
        from phase_one_image_delivery import attributes
        # Actual card proportions differ from full-width service heroes. Keep
        # native lazy loading and all gallery eager priorities unchanged.
        responsive = attributes(image, '(min-width: 1000px) ' + ('31vw' if exclude else '23vw') + ', (min-width: 600px) 45vw, 34vw')
        photo = '<img src="' + escape(image['src'], quote=True) + '" alt="' + escape(image['alt'], quote=True) + '" width="' + str(image['width']) + '" height="' + str(image['height']) + '"' + responsive + ' loading="lazy" decoding="async">'
        cards.append('<a class="p1-service-card' + (' p1-service-primary' if service == 'custom-tailoring' else '') + '" data-service-card="' + service + '" href="' + service_map()[service]['route'] + '"><figure>' + photo + '<figcaption><h3>' + labels[service] + '</h3><p>' + escape(descriptions[service]) + '</p><span class="p1-card-action">Explore Service <span aria-hidden="true">→</span></span></figcaption></figure></a>')
    return section(ident, title, '<div class="p1-services-grid p2-four-services' + (' p2-related-services' if exclude else '') + '">' + ''.join(cards) + '</div>' + support, 'Four independent services, tailored to your clothing and appointment requirements.' if not exclude else '')


def our_work():
    from build_journey import projects, project_picture
    from media_sorting import newest_first
    items = newest_first(projects())[:3]
    if not items:
        return ''
    cards = []
    for project in items:
        photo = project_picture(project['images'][0], sizes='(min-width: 1000px) 350px, (min-width: 600px) 45vw, 80vw')
        cards.append('<a class="p1-work-card" data-project-id="' + escape(project['slug'], quote=True) + '" href="/our-work/' + escape(project['slug'], quote=True) + '/"><figure>' + photo + '<figcaption><span class="p1-photo-kind">Made by Mr Sewing</span><strong>' + escape(project['title']) + '</strong></figcaption></figure></a>')
    return section('our-work', 'Our Work', '<div class="p1-work-grid">' + ''.join(cards) + '</div><div class="p1-section-action">' + link('/our-work/', 'Explore Our Work', 'home-button home-button-outline') + '</div>', 'Explore verified completed Mr Sewing garments and their original photographs.')


def outfit_inspiration():
    from build_collections import load, design_name, design_route, workmanship_label
    designs = [d for d in load()[0] if workmanship_label(d) == 'Design Inspiration'][:3]
    if not designs:
        return ''
    cards = ''.join('<a class="p1-inspiration-card" data-design-id="' + d['id'] + '" href="' + design_route(d) + '"><figure>' + _picture(d['images'][0]) + '<figcaption><strong>' + escape(design_name(d)) + '</strong><span>Design Inspiration</span></figcaption></figure></a>' for d in designs)
    from clothing_categories import reference_enquiry_prompt
    return section('outfit-inspiration', 'Outfit Inspiration', '<div class="p1-inspiration-grid">' + cards + '</div><p class="p1-reference-prompt">' + escape(reference_enquiry_prompt()) + '</p><div class="p1-section-action">' + link('/collections/', 'Explore Outfits', 'home-button home-button-gold') + '</div>', 'Design references to discuss, not claims of ready-made stock or previous Mr Sewing production.')


def styletext():
    from phase_two_pages import service_card_styles
    return (ROOT / '_templates/phase-one-pages.css').read_text() + service_card_styles()


def outputs():
    return {ROOT / 'assets/phase-one-pages.css': styletext(), ROOT / 'assets/phase-one-pages.js': (ROOT / '_templates/phase-one-pages.js').read_text()}
