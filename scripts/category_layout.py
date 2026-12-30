"""Reusable clean category layout, using the reviewed Men's Suits primitives.

The historic pilot CSS/DOM classes are intentionally reused. This leaves the
accepted Men's output byte-identical and avoids a second styling system.
Catalogue eligibility, review fixtures and quotations keep their existing owners.
"""
import json
from pathlib import Path

import mensuits_pilot as shared

ROOT = Path(__file__).resolve().parents[1]


def gallery(category, designs, fixtures, card, filters, instructions):
    from phase_two_pages import _review_block
    # Actual eligible photos always precede noncommercial review illustrations.
    result = shared.gallery(category, designs, card, filters, instructions)
    if category['id'] == 'uniforms-group-orders' and designs:
        introduction = ('<p class="p2-group-shared-heading">These approved tailoring references can be discussed for an individual or a group. '
                        'They do not establish a uniform design or confirmed uniform-manufacturing capability. '
                        'Keep each garment’s original identity and confirm the actual organization requirements.</p>')
        # Keep the qualification discoverable without delaying the photo grid.
        result = result.replace('</details>', introduction + '</details>', 1)
    if not designs:
        result += '<div class="p2-empty-photo-area" aria-hidden="true"></div>'
    if fixtures and designs and category.get('showReviewFixtures')is True:
        result += _review_block('<details class="p2-review-notice" data-review-fixture-notice><summary>Protected staging · original illustration review</summary>'
                               '<p>These are examples prepared for owner evaluation, not confirmed service capabilities, available designs or fabric stock. '
                               'The drawings are not photographs or completed Mr Sewing work. View and preview a configuration here; review samples cannot '
                               'be added to a real quotation or submitted. Approved photographs and style metadata replace the corresponding review examples automatically.</p></details>'
                               + '<div class="p2-design-grid p2-review-grid">' + ''.join(
                                   card(d, [s['id'] for s in category['styles'] if d['id'] in s.get('reviewFixtureIds', [])], eager=not designs and i == 0)
                                   for i, d in enumerate(fixtures)) + '</div>')
    return result


def decorate(source, category, designs):
    marker = 'class="tailoring-page customer-site phase-one-page phase-two-page"'
    if source.count(marker) != 1:
        raise ValueError('Expected existing category page shell')
    source = source.replace(marker, marker[:-1] + ' mensuits-pilot garment-category-layout" data-service-launcher-anchor="mensuits-title"', 1)
    source = source.replace('</head>', '<link rel="stylesheet" href="/assets/mensuits-pilot.css"></head>', 1)
    from site_seo import _replace_meta
    previews = json.loads((ROOT / '_data/category-social-previews.json').read_text())
    record = previews.get(category['id'])
    if not record:
        # No approved representative photo: keep the existing truthful fallback.
        return source
    design = next(d for d in designs if d['id'] == record['designId'] and not d.get('reviewOnly'))
    image = design['images'][0]
    for key in ['og:image', 'og:image:secure_url', 'twitter:image']:
        source = _replace_meta(source, key, 'https://mrsewingfashion.com' + image['src'], property=key.startswith('og:'))
    for key in ['og:image:alt', 'twitter:image:alt']:
        source = _replace_meta(source, key, record.get('alt', image['alt']), property=key.startswith('og:'))
    for key, value in [('og:image:width', image['width']), ('og:image:height', image['height'])]:
        source = _replace_meta(source, key, str(value), property=True)
    suffix=Path(image['src']).suffix.lower();mime={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.png':'image/png','.avif':'image/avif'}.get(suffix)
    if mime:source=_replace_meta(source,'og:image:type',mime,property=True)
    return _replace_meta(source, 'twitter:card', 'summary_large_image')
