"""Isolated, original illustration fixtures for protected visual review.

These are not commercial designs, approved capabilities, photographs, stock or
prices. The ordinary catalogue and server allowlist never contain their IDs.
Approved garment/style records automatically take over a matching visual slot.
"""
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
NOTICE = 'Original illustration for owner review; not a photograph, completed work, available stock or confirmed capability.'

EXAMPLES = {
    'mens-trousers': [('Classic', 'Straight leg, waist position and finished length.'), ('Pleated', 'Front pleats, rise and ease through the seat.'), ('Slim-fit', 'Leg shape and movement allowance for assessment.'), ('Wide-leg', 'Leg width, drape and hem proportions.'), ('Linen', 'Light-cloth appearance example; actual fibre and suitability require verification.'), ('Tuxedo', 'Evening-trouser styling and side-detail preferences.'), ('Casual', 'Relaxed fit, pockets and everyday-use requirements.')],
    'womens-trousers': [('Classic', 'Waist position, straight-leg silhouette and length.'), ('Pleated', 'Pleat direction, waist fit and ease through the hip.'), ('Slim-fit', 'Leg shape and movement allowance for assessment.'), ('Wide-leg', 'Leg width, rise and full-length or cropped proportions.'), ('Linen', 'Light-cloth appearance example; actual fibre and suitability require verification.'), ('Casual', 'Relaxed fit, pockets and everyday-use requirements.')],
    'mens-shirts': [('Formal', 'Discuss collar shape, long sleeves, cuff fastening and fit.'), ('Business', 'Discuss collar height, cuff shape, sleeve length and ease.'), ('Casual', 'Discuss open collar, short or long sleeves, pockets and relaxed fit.')],
    'womens-shirts-blouses': [('Formal', 'Discuss collar or neckline, cuff shape, sleeve length and silhouette.'), ('Business', 'Discuss neckline, sleeve and cuff details, length and movement.'), ('Casual', 'Discuss relaxed fit, neckline, short or long sleeves and hem shape.')],
    'complete-outfits': [('Coordinated outfits', 'Specify every required piece, its design, fabric and colour relationship.'), ('Wedding outfits', 'List each wearer and each garment, with individual sizing, fittings and occasion requirements.'), ('Umurenge outfits', 'Discuss the occasion and the exact pieces to coordinate; cultural and design requirements need individual confirmation.')],
    'jackets-separates': [('Blazers', 'Discuss front fastening, lapels, length, fit and coordinating garments.'), ('Jackets', 'Discuss garment shape, collar, pockets, lining and intended use.'), ('Bomber jackets', 'Review the proposed collar, front fastening, cuffs and hem construction.')],
    'uniforms-group-orders': [('Companies', 'Specify roles, garment types, quantities, colours, branding requirements and size range.'), ('Choirs', 'Discuss coordinated appearance, movement, wearer measurements and performance dates.'), ('Churches', 'Describe the group occasion, garment requirements, sizes and individual variations.'), ('Wedding groups', 'Identify each wearer, garment combination, colour relationship, fittings and ceremony date.')],
}


def slug(value):
    return re.sub(r'[^a-z0-9]+', '-', value.casefold()).strip('-')


def projection(categories, settings):
    result = {'enabled': settings.get('enabled') is True and settings.get('stagingOnly') is True,
              'stagingOnly': True, 'submissionEnabled': False,
              'label': settings.get('label', 'Protected staging · illustration review'),
              'notice': NOTICE, 'designs': []}
    for category in categories:
        category['reviewFixtureIds'] = []
        for style in category['styles']:
            style['reviewFixtureIds'] = []
        if not result['enabled']:
            continue
        for name, description in EXAMPLES.get(category['id'], []):
            style_id = slug(name)
            # Shared suit references in a group enquiry are not approved uniform
            # examples. They do not suppress the dedicated group review visuals.
            existing = next((s for s in category['styles'] if (s['id'] == style_id or slug(s['name']) == style_id) and s.get('designIds') and not set(s['designIds']) <= set(category.get('sharedReferenceIds', []))), None)
            if existing:
                continue
            ident = 'REVIEW-' + category['id'] + '-' + style_id
            asset = '/assets/review-fixtures/' + category['id'] + '-' + style_id + '.svg'
            record = {'id': ident, 'name': name + ' · illustration review', 'route': None,
                      'categoryIds': [category['id']], 'styles': [style_id],
                      'styleTags': [{'id': style_id, 'name': name}],
                      'description': description, 'reviewOnly': True,
                      'provenance': 'original_staging_illustration',
                      'workmanshipLabel': 'Review illustration · not a photograph',
                      'madeToOrder': False, 'availability': NOTICE, 'pricing': None,
                      'shopEligible': False, 'quantityDiscountEligible': False,
                      'gender': category['gender'], 'garment': category['garment'],
                      'images': [{'src': asset, 'width': 720, 'height': 900, 'position': 'center',
                                  'alt': 'Original ' + name.lower() + ' ' + category['name'] + ' illustration for review; not a garment photograph.'}]}
            result['designs'].append(record)
            category['reviewFixtureIds'].append(ident)
            style = next((s for s in category['styles'] if s['id'] == style_id), None)
            if style is None:
                style = {'id': style_id, 'name': name, 'status': 'illustration-review-only', 'designIds': [], 'reviewFixtureIds': []}
                category['styles'].append(style)
            style['reviewFixtureIds'].append(ident)
            category['styles'][0]['reviewFixtureIds'].append(ident)
    return result


def illustration(category, name, index):
    """Original garment silhouettes, deliberately drawn rather than photo-like."""
    colours = ['#d5c8ad', '#aa9680', '#6d7e85', '#d8c39a', '#b8ada0', '#4f555e', '#9f8d72']
    fill = colours[index % len(colours)]
    stroke = '#e6d3a3'
    label = name.upper()
    garment = 'trousers' if 'trousers' in category else 'shirt' if 'shirts' in category else 'group' if category == 'uniforms-group-orders' else 'outfit' if category == 'complete-outfits' else 'jacket'
    trouser = '<path d="M252 266 L468 266 L481 711 L389 711 L360 422 L331 711 L239 711 Z"/><path d="M252 291 H468 M360 291 V422" fill="none"/>'
    if name == 'Wide-leg':
        trouser = '<path d="M260 266 H460 L520 711 H380 L360 430 L340 711 H200 Z"/><path d="M260 291 H460 M360 291 V430" fill="none"/>'
    elif name == 'Slim-fit':
        trouser = '<path d="M266 266 H454 L439 711 H382 L360 430 L338 711 H281 Z"/><path d="M266 291 H454 M360 291 V430" fill="none"/>'
    elif name == 'Pleated':
        trouser += '<path d="M300 292 L287 398 M420 292 L433 398 M316 292 L311 384 M404 292 L409 384" fill="none"/>'
    elif name == 'Tuxedo':
        trouser += '<path d="M263 305 L250 695 M457 305 L470 695" fill="none" stroke-width="10"/>'
    shirt = '<path d="M286 255 L326 229 L394 229 L434 255 L512 354 L463 394 L434 355 L442 665 L278 665 L286 355 L257 394 L208 354 Z"/><path d="M326 229 L360 271 L394 229 M360 271 V665 M326 229 L315 287 L360 271 L405 287 L394 229 M290 352 L431 352" fill="none"/><path d="M224 368 L263 335 M457 335 L496 368" fill="none"/>'
    if category == 'mens-shirts' and name == 'Formal':
        shirt = '<path d="M286 255 L326 229 H394 L434 255 L510 567 L464 586 L434 390 L442 665 H278 L286 390 L256 586 L210 567 Z"/><path d="M326 229 L360 271 L394 229 M360 271 V665 M326 229 L315 287 L360 271 L405 287 L394 229 M215 545 L260 563 M460 563 L505 545" fill="none"/><rect x="379" y="337" width="41" height="45" rx="3" fill="none"/>'
    elif name == 'Casual':
        shirt = '<path d="M286 255 L326 229 H394 L434 255 L503 339 L462 375 L433 346 L442 655 H278 L287 346 L258 375 L217 339 Z"/><path d="M326 229 L360 277 L394 229 M360 277 V655 M326 229 L311 283 L345 267 M394 229 L409 283 L375 267" fill="none"/>'
    jacket = '<path d="M286 251 L327 226 H393 L434 251 L505 493 L455 511 L422 365 L444 665 H276 L298 365 L265 511 L215 493 Z"/><path d="M327 226 L360 343 L393 226 M327 226 L303 301 L339 328 L315 356 L360 406 L405 356 L381 328 L417 301 L393 226 M360 343 V665 M300 486 H338 M382 486 H420" fill="none"/><circle cx="369" cy="456" r="5"/><circle cx="369" cy="493" r="5"/>'
    if name == 'Bomber jackets':
        jacket = '<path d="M284 264 L328 237 H392 L436 264 L505 494 L456 510 L426 370 L435 610 H285 L294 370 L264 510 L215 494 Z"/><path d="M328 237 Q360 286 392 237 M360 264 V610 M288 583 H432 M230 481 L268 469 M452 469 L490 481 M304 465 L332 430 M388 430 L416 465" fill="none"/>'
    if garment == 'trousers':
        artwork = trouser
    elif garment == 'shirt':
        artwork = shirt
    elif garment == 'jacket':
        artwork = jacket
    elif garment == 'outfit':
        artwork = '<g transform="translate(-61 -15) scale(.76)">' + jacket + '</g><g transform="translate(301 200) scale(.58)">' + trouser + '</g>'
    else:
        artwork = ''.join('<g transform="translate(' + str(x) + ' 149) scale(.52)">' + ('<circle cx="360" cy="145" r="49"/>' + (shirt if name == 'Choirs' else jacket)) + '</g>' for x in (-70, 175, 420))
    detail = 'Formal men’s shirt with long sleeves and defined cuffs. ' if category == 'mens-shirts' and name == 'Formal' else ''
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="720" height="900" viewBox="0 0 720 900" role="img" aria-labelledby="title desc">'
            '<title id="title">' + escape(name) + ' original review illustration</title><desc id="desc">' + detail + 'Original drawn garment styling example. Not a photograph, completed work, available stock or confirmed capability.</desc>'
            '<rect width="720" height="900" fill="#161715"/><path d="M40 77 H680 M40 799 H680" stroke="#806c42"/><text x="360" y="58" text-anchor="middle" fill="#ddc992" font-family="sans-serif" font-size="16" letter-spacing="3">ORIGINAL ILLUSTRATION · REVIEW ONLY</text>'
            '<circle cx="360" cy="443" r="275" fill="#20231e"/><g fill="' + fill + '" stroke="' + stroke + '" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">' + artwork + '</g>'
            '<text x="360" y="758" text-anchor="middle" fill="#f0e6d2" font-family="serif" font-size="30">' + escape(label) + '</text>'
            '<text x="360" y="838" text-anchor="middle" fill="#c5b99e" font-family="sans-serif" font-size="16">DESIGN DISCUSSION · NO COMMERCIAL APPROVAL</text></svg>\n')


def assets():
    return {ROOT / 'assets/review-fixtures' / (category + '-' + slug(name) + '.svg'): illustration(category, name, index)
            for category, examples in EXAMPLES.items() for index, (name, _) in enumerate(examples)}
