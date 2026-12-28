"""Men's Suits review pilot; all records, facts and quote controls stay shared."""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FAQ_IDS = ('tailoring-timing', 'locations', 'online-measurements')
PHOTO_SIZES = '(min-width: 1300px) 390px, (min-width: 1001px) 30vw, (min-width: 601px) 45vw, calc(100vw - 48px)'


def cover(category):
    """Keep existing category facts and direct journeys; do not repeat a photo."""
    from customer_navigation import breadcrumb
    return (breadcrumb([('Home', '/'), ('Custom Tailoring', '/services/custom-tailoring/'), (category['name'], None)])
            + '<section class="p2-category-hero mensuits-pilot-intro" aria-labelledby="mensuits-title">'
            '<h1 id="mensuits-title">' + escape(category['name']) + '</h1><p>'
            + escape(category['description']) + '</p></section>')



def gallery(category, designs, card, filters, instructions):
    """Same eligible designs/styles/photos, grouped by verified provenance."""
    completed = [d for d in designs if d['provenance'] == 'made_by_mr_sewing']
    examples = [d for d in designs if d['provenance'] != 'made_by_mr_sewing']
    groups = [('completed', 'Made by Mr Sewing', completed),
              ('examples', 'Design Examples', examples)]
    result = '<div class="mensuits-gallery-tools"><div data-quotation-context class="mr-quotation-context"></div><details class="mensuits-browse-help"><summary>How to use these designs</summary><p>' + escape(instructions) + '</p></details></div>' + filters(category)
    first = True
    for ident, title, records in groups:
        if not records:
            continue
        result += '<section class="mensuits-design-group" data-mensuits-design-group="' + ident + '" aria-labelledby="mensuits-' + ident + '-title"><h3 id="mensuits-' + ident + '-title">' + title + '</h3><div class="p2-design-grid">'
        for design in records:
            style_ids = [s['id'] for s in category['styles'] if design['id'] in s.get('designIds', [])]
            markup = card(design, style_ids, eager=first)
            # Preserve all original variants and quality while describing the
            # actual existing 3/2/1-column layout rather than the old hero size.
            markup = re.sub(r'\bsizes="[^"]*"', 'sizes="' + PHOTO_SIZES + '"', markup)
            result += markup
            first = False
        result += '</div></section>'
    return result


def fabric_choices():
    """Expand current Fabric Guide definitions and existing suit-design facts."""
    from fabric_classifications import definitions, public_summary
    data = json.loads((ROOT / '_data/suits-homepage.json').read_text())
    return ('<details class="mensuits-fabric-choices"><summary>Fabric choices for your suit</summary><p>'
            + escape(data['design']['description']) + '</p>' + definitions(compact=True)
            + '<p>' + escape(public_summary('pricing')) + '</p>'
            '<p><a href="/guides/fabrics/" data-service-topic="fabric">Explore the Fabric Guide</a></p></details>')


def faq(ids=FAQ_IDS):
    """Use published questions and the same expanded authoritative answers."""
    from faq_help import catalogue
    from customer_information import expand
    from phase_one_presentation import section
    _, topics, questions, owners = catalogue()
    rows = []
    for ident in ids:
        row = questions[ident]
        if not row.get('published', True) or ident not in owners:
            continue
        rows.append('<details class="service-information-detail" data-mensuits-faq="' + ident + '"><summary>'
                    + escape(row['question']) + '</summary><div class="mensuits-faq-answer">'
                    + expand(row['answer']) + '</div><a class="home-text-link" href="/faq/'
                    + owners[ident] + '/#' + ident + '">Read the full answer</a></details>')
    return section('mensuits-faq', 'Questions before you start', ''.join(rows))


def decorate(source):
    marker = 'class="tailoring-page customer-site phase-one-page phase-two-page"'
    if source.count(marker) != 1:
        raise ValueError('Expected the existing Phase Two page shell')
    source = source.replace(marker, marker[:-1] + ' mensuits-pilot" data-service-launcher-anchor="mensuits-title"', 1)
    from site_seo import _replace_meta
    image = '/assets/images/legacy-graduation-03-full-suit.webp'
    source = _replace_meta(source,'twitter:card','summary_large_image')
    for key in ['og:image','twitter:image']:
        source = _replace_meta(source,key,'https://mrsewingfashion.com'+image,property=key.startswith('og:'))
    source = _replace_meta(source,'og:image:width','1121',property=True)
    source = _replace_meta(source,'og:image:height','1403',property=True)
    for key in ['og:image:alt','twitter:image:alt']:
        source = _replace_meta(source,key,'Legacy Navy Graduation Suit — completed Mr Sewing customer project',property=key.startswith('og:'))
    return source.replace('</head>', '<link rel="stylesheet" href="/assets/mensuits-pilot.css"></head>', 1)


def outputs():
    return {ROOT / 'assets/mensuits-pilot.css': (ROOT / '_templates/mensuits-pilot.css').read_text()}
