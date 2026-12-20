"""Source-backed Phase Two clothing pages and the single On-site destination.

Design identity, publication, images, ordering, fabric and commercial rules are
owned by universal_quotation and its existing source loaders. This renderer
never assigns a suit photograph to a different garment or activates a policy.
"""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

# Editorial preparation guidance, not a catalogue of confirmed capabilities.
PREPARATION = {
    'mens-suits': ('Plan the whole suit', 'Tell us whether you need a jacket and trousers, a waistcoat, or another agreed combination. Bring your occasion, fit preferences and intended completion date to the discussion.'),
    'womens-suits': ('Define your suit requirements', 'Discuss the jacket and lower-garment combination, silhouette, occasion and fitting needs. A reference starts the conversation; the team confirms the actual garment specification.'),
    'mens-trousers': ('Describe your preferred trousers', 'Share the intended use, waist and leg fit, length, pocket preferences and any reference link. The team assesses construction and suitable cloth before agreeing the work.'),
    'womens-trousers': ('Plan the fit and silhouette', 'Discuss the waist position, leg shape, length, intended use and fit concerns. Bring a reference or ask for guidance so the team can assess a practical garment specification.'),
    'mens-shirts': ('Prepare a shirt enquiry', 'Explain the occasion, fit, sleeve length, collar or cuff preferences and fabric direction. Exact design details, construction and suitable material require individual assessment.'),
    'womens-shirts-blouses': ('Discuss your shirt or blouse', 'Share your intended use, preferred silhouette, sleeve and neckline details, and any reference link. The team reviews design feasibility, fabric suitability and fitting requirements.'),
    'complete-outfits': ('Plan the pieces together', 'List each garment you want to coordinate, the occasion, preferred colours and any design references. Each piece retains its own agreed scope and configuration within the quotation.'),
    'jackets-separates': ('Define the separate garment', 'Tell us the intended use, garment length, preferred fit and the clothing it should coordinate with. Construction, fabric and finishing details are assessed before a quotation is agreed.'),
    'uniforms-group-orders': ('Prepare your group requirements', 'Explain the organization or occasion, garment types, approximate quantities, size range and intended deadline. Identify shared design requirements and any individual variations for assessment.'),
}


def _text(value):
    return escape(str(value), quote=True)


def _section(ident, heading, body, introduction=''):
    from phase_one_presentation import section
    return section(ident, heading, body, introduction)


def _button(label, mode='garment', css='home-button home-button-gold'):
    return '<button type="button" class="' + css + '" data-quotation-open="' + _text(mode) + '">' + _text(label) + '</button>'


def category_links(current=None):
    from universal_quotation import configuration
    return '<nav class="p2-category-navigation" aria-label="Clothing categories"><ul>' + ''.join(
        '<li><a href="' + _text(c['route']) + '"' + (' aria-current="page"' if c['id'] == current else '') + '>' + _text(c['name']) + '</a></li>'
        for c in configuration()['categories']) + '</ul></nav>'


def service_card_styles():
    """The four Home/service cards use the same premium card architecture."""
    return '''
.p1-services-grid.p2-four-services{grid-template-columns:repeat(4,minmax(0,1fr))}
.p1-services-grid.p2-related-services{grid-template-columns:repeat(3,minmax(0,1fr))}
.p2-four-services .p1-service-primary{border-color:#4b402b;background:#161513;grid-column:auto}
.p2-four-services .p1-service-primary h3{color:#f5f0e8!important}
.p2-four-services .p1-service-primary figure{display:block}
.p2-four-services .p1-service-primary img{height:auto;aspect-ratio:4/3}
@media(max-width:1000px){.p1-services-grid.p2-four-services,.p1-services-grid.p2-related-services{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.p1-services-grid.p2-four-services,.p1-services-grid.p2-related-services{grid-template-columns:1fr}.p2-four-services .p1-service-primary figure{display:grid;grid-template-columns:36% 1fr}.p2-four-services .p1-service-primary img{height:100%;aspect-ratio:auto}}
'''


def onsite_styles():
    """Shared table readability inside both the panel and inline component."""
    return '''
.p2-onsite-information section{padding:22px 0;border-top:1px solid #51452f}.p2-onsite-information h3{font:500 24px/1.3 Georgia,serif;margin:5px 0 14px;color:#f1dfb5}.p2-onsite-information p,.p2-onsite-information li{font-size:14px;line-height:1.8;color:inherit}.p2-onsite-activities{display:grid;grid-template-columns:1fr 1fr;gap:8px 30px;padding-left:22px}.p2-rate-table{overflow-x:auto;max-width:100%;border:1px solid #76613a;border-radius:5px;margin:20px 0;scrollbar-width:thin}.p2-rate-table table{border-collapse:collapse;width:100%;text-align:left;min-width:430px}.p2-rate-table caption{padding:14px;text-align:left;color:inherit;font-size:12px}.p2-rate-table th,.p2-rate-table td{padding:13px 15px;border-top:1px solid #665332;font-size:13px;white-space:nowrap}.p2-rate-table thead{background:#211c13;color:#f0d497}.p2-rate-table tbody th{font-weight:500}.p2-rate-table tbody tr:nth-child(even){background:rgba(153,123,62,.07)}
@media(max-width:600px){.p2-onsite-activities{grid-template-columns:1fr;gap:5px}.p2-rate-table th,.p2-rate-table td{padding:12px}}
'''


def onsite_information():
    """The full shared customer-safe projection of the approved On-site model.

    This fragment is used by the page, service component and information panel.
    It intentionally imports configuration only, avoiding frame/catalogue cycles.
    Pending linked benefits remain a manual assessment, without calculations.
    """
    from universal_quotation import configuration
    info = configuration()['onsite']
    activities = '<ul class="p2-onsite-activities">' + ''.join('<li>' + _text(a['name']) + '</li>' for a in info['activities']) + '</ul>'
    rows = ''.join('<tr><th scope="row">' + str(h) + (' hour' if h == 1 else ' hours') + '</th><td>' + format(info['rates']['kigali'][h - 1], ',') + ' RWF</td><td>' + format(info['rates']['outside'][h - 1], ',') + ' RWF</td></tr>' for h in info['durations'])
    return ('<div class="mr-onsite-information p2-onsite-information">'
            '<p>On-site Service can be requested independently or in connection with Custom Tailoring, Alterations &amp; Repairs or Garment Care. Arrange professional assistance at an agreed home, office or other location, subject to scope, workload and availability confirmation.</p>'
            '<section><h3>One complete appointment package</h3><p>All seven activities are included within your agreed reserved time. Use the activities relevant to your requirements; the package is not charged per activity or per team member, and unused activities do not reduce its base fee.</p>' + activities
            + '<p>The team assesses participant numbers, garment quantities and workload before confirming what can reasonably be completed. Fabric purchases, garment production, actual alterations or cleaning, extra hours and repeat visits are separate agreed work.</p></section>'
            '<section><h3>Independent appointment base fees</h3><details data-service-pricing><summary>Explore Appointment Pricing</summary><div class="p2-rate-table" role="region" aria-label="On-site appointment base fees" tabindex="0"><table><caption>Base appointment fee by region and reserved duration</caption><thead><tr><th scope="col">Reserved duration</th><th scope="col">Within Kigali</th><th scope="col">Outside Kigali</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
            '<p>Region and duration alone determine this base appointment fee. The fee includes the complete seven-activity package without an activity or personnel surcharge. Older ordinary mobile consultation and assistance fees are not added to this package.</p>'
            '<p>Confirm the location, scope, tax treatment and complete payable amount before accepting or paying. Unknown tax or other unconfirmed charges are not treated as zero.</p></details></section>'
            '<section><h3>Reserved time and appointment preferences</h3><p>Standard appointments are assessed within ' + _text(info['startTime']) + '–' + _text(info['endTime']) + ' (' + _text(info['timezone']) + '), for one to six reserved hours. Travel time is excluded from reserved service time. Requests outside this window or duration need individual assessment.</p>'
            '<p>A requested date or time is a preference, not a live available slot or confirmed appointment. Agree the address, access arrangements, participants and workload with the team. The service-specific appointment window does not change workshop opening hours.</p></section>'
            '<section><h3>Confirmation and independent appointment payment</h3><p>An independent appointment requires 100% of the agreed appointment fee before attendance or dispatch, after the team confirms the scope, availability, complete charges and acceptance arrangements. This is separate from garment production payment stages.</p>'
            '<p>Submitting an enquiry does not confirm an appointment, order or final quotation. Payment instructions await a confirmed payable amount and verified approved payment details; payment is not active in this review journey. Contact the team for payment assistance.</p></section>'
            '<section><h3>Appointments connected with a garment order</h3><p>Ask for individual verification before relying on an order-linked benefit. Custom Tailoring eligibility requires the relevant confirmed order and at least 70% of its agreed amount verified paid. A payment claim or screenshot does not establish eligibility.</p>'
            '<p>Complimentary coverage, duration, extended visits, repeat appointments and mixed-service arrangements require confirmation. Proposed extended charges and Alterations or Garment Care transport arrangements remain under review and are not automatically applied. Actual garment work is assessed separately.</p></section>'
            '<section><h3>Specialist requirements and current policies</h3><p>Complex, extended, event or VIP assistance is assessed individually. Do not assume the standard package confirms every specialist task or unlimited participants.</p>'
            '<p>For changes, rescheduling or cancellation, contact the team and consult the <a href="/refund-policy/">current Refund &amp; Cancellation Policy</a> and <a href="/terms-and-conditions/current/">current Terms &amp; Conditions</a>. Any proposed appointment-specific policy revision remains separate from the effective agreement.</p></section>'
            '<p><a href="/payments/">Payment &amp; Express arrangements</a> · <a href="/delivery-and-collection/">Shipping &amp; Delivery</a> · <a href="/services/vip/">Specialist VIP assistance</a></p></div>')


def _frame(route, title, description, body, category=None):
    from customer_site import frame
    from site_shell import minimal_footer
    source = frame(route, title, description, body)
    # The older common frame consults this authority only for its original hub
    # routes. Keep new standalone outputs aligned before the final SEO pass too.
    seo = json.loads((ROOT / '_data/public-page-seo.json').read_text()).get(route)
    if seo:
        source = re.sub(r'<title>[\s\S]*?</title>', lambda _: '<title>' + escape(seo['title']) + '</title>', source, count=1)
        for key, value in [('description', seo['description']), ('og:title', seo['title']), ('og:description', seo['description']), ('twitter:title', seo['title']), ('twitter:description', seo['description'])]:
            source = re.sub(r'(<meta\b[^>]*(?:name|property)="' + re.escape(key) + r'"[^>]*content=")[^"]*', lambda m: m[1] + _text(value), source)
        def schema_title(match):
            graph = json.loads(match[1])
            for row in graph.get('@graph', []):
                if row.get('@id') == 'https://mrsewingfashion.com' + route + '#page':
                    row.update(name=seo['title'], description=seo['description'])
            return '<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
        source = re.sub(r'<script type="application/ld\+json">([\s\S]*?)</script>', schema_title, source)
    source = re.sub(r'<footer\b[\s\S]*?</footer>', lambda _: minimal_footer(), source, count=1)
    source = source.replace('class="tailoring-page customer-site"', 'class="tailoring-page customer-site phase-one-page phase-two-page"', 1)
    scope = ' data-universal-quotation' + (' data-quotation-category="' + _text(category) + '"' if category else '')
    source = source.replace('<main id="main-content"', '<main' + scope + ' id="main-content"', 1)
    assets = '<link rel="stylesheet" href="/assets/phase-one-pages.css?v=20261203"><link rel="stylesheet" href="/assets/phase-two-pages.css?v=20261203"><script src="/assets/phase-one-pages.js?v=20261202" defer></script>'
    source = source.replace('</head>', assets + '</head>', 1)
    return source


def _photo(design, eager=False):
    from build_collections import picture
    image = design['images'][0]
    if 'srcset' in image:
        return picture(image, eager)
    return '<img src="' + _text(image['src']) + '" width="' + str(image['width']) + '" height="' + str(image['height']) + '" alt="' + _text(image['alt']) + '" loading="' + ('eager" fetchpriority="high' if eager else 'lazy') + '" decoding="async">'


def _starting_price(design):
    price = design.get('pricing')
    if price and price.get('approvalStatus') == 'approved' and price.get('approvalReference') and isinstance(price.get('startingPrice'), (int, float)) and not isinstance(price['startingPrice'], bool) and price['startingPrice'] > 0 and price.get('currency') == 'RWF':
        return 'From ' + format(price['startingPrice'], ',') + ' RWF · final quotation required'
    return 'Individual quotation required'


def _card(design, style_ids):
    review = design.get('reviewOnly') is True
    ident = _text(design['id'])
    view = ('<button type="button" class="p2-design-photo" data-quotation-view="' + ident + '" aria-label="View ' + _text(design['name']) + '">' + _photo(design) + '</button>') if review else ('<a class="p2-design-photo" href="' + _text(design['route']) + '" data-quotation-view="' + ident + '" aria-label="View ' + _text(design['name']) + '">' + _photo(design) + '</a>')
    return ('<article class="p2-design-card' + (' p2-review-card' if review else '') + '" data-design-id="' + ident + '"' + (' data-review-fixture="true"' if review else '') + ' data-styles="' + _text(' '.join(style_ids)) + '">'
            + view + '<div class="p2-design-caption"><span class="p1-photo-kind">' + _text(design['workmanshipLabel']) + '</span><h3>' + _text(design['name']) + '</h3><p>' + _text(design['description']) + '</p><p class="p2-design-condition">' + _text(design['availability']) + '</p><p class="p2-design-price">' + ('Review sample · no commercial price' if review else _text(_starting_price(design))) + '</p>'
            + ('' if review else '<p class="p2-made-to-order">Made to order · specification and fabric subject to confirmation</p>')
            + '<button type="button" class="home-button home-button-gold" data-quotation-design="' + ident + '">Request This Design</button>'
            + ('<p class="p2-review-control">Preview the configurator only. This illustration cannot be added to a real quotation or submitted.</p>' if review else '<a class="p2-design-fallback" href="' + _text(design['route']) + '">Design details</a>') + '</div></article>')


def _review_block(content):
    return '<!-- staging-catalogue-review:start -->' + content + '<!-- staging-catalogue-review:end -->'


def _filters(category):
    tabs = []
    for style in category['styles']:
        if style['id'] != 'all' and not style.get('designIds') and not style.get('reviewFixtureIds'):
            continue
        review = not style.get('designIds') and bool(style.get('reviewFixtureIds'))
        tab = '<button type="button" data-quotation-filter="' + _text(style['id']) + '" aria-pressed="' + ('true' if style['id'] == 'all' else 'false') + '">' + _text(style['name']) + (' · review' if review else '') + '</button>'
        tabs.append(_review_block(tab) if review and style['id'] != 'all' else tab)
    return '<div class="p2-style-navigation"><button type="button" class="p2-style-scroll" data-quotation-style-prev aria-label="Scroll styles left" aria-controls="quotation-styles">←</button><div id="quotation-styles" class="p2-style-filters" role="group" aria-label="Filter design references and review illustrations by style">' + ''.join(tabs) + '</div><button type="button" class="p2-style-scroll" data-quotation-style-next aria-label="Scroll styles right" aria-controls="quotation-styles">→</button></div>'


def _process(category):
    suit = category['garment'] == 'suit'
    steps = [('Define your garment', 'Choose a reference, share your own design or request advice. Explain the intended use, fit preferences and quantity.'),
             ('Discuss fabric and requirements', 'Choose a fabric direction, request guidance or ask the team to assess your own fabric. Availability and suitability require confirmation.'),
             ('Review the quotation', 'Agree the garment specification, price, payment stages, measurements, fittings and feasible completion date before accepting the order.'),
             ('Measurements, making and fitting', 'The team confirms measurements and fitting arrangements for the agreed garment. Completion and handover follow the confirmed order conditions.')]
    body = '<ol class="p1-process">' + ''.join('<li><h3>' + _text(t) + '</h3><p>' + _text(d) + '</p></li>' for t, d in steps) + '</ol>'
    result = _section('order-process', 'From your idea to an agreed order', body)
    timing = '<p>Completion depends on garment type, complexity, fabric availability, measurements, fittings and capacity. Share your preferred date for assessment; a requested deadline is not accepted automatically.</p>'
    if suit:
        from customer_policies import facts
        service = facts()['services']['custom-tailoring']
        timing = '<dl class="p2-timing"><div><dt>Standard suit estimate</dt><dd>' + _text(service['standardTurnaround']) + '</dd></div><div><dt>Express suit estimate</dt><dd>' + _text(service['expressTurnaround']) + '</dd></div></dl>' + timing
    timing += '<p>Other garment types and group orders need their own completion assessment. <a href="/payments/" data-service-topic="payments">Read Payments &amp; Express Service</a>.</p>'
    return result + _section('completion-estimates', 'Timing and completion', timing)


def render_category(category, model=None):
    from universal_quotation import catalogue
    from customer_navigation import breadcrumb
    from phase_one_presentation import service_cards, our_work, outfit_inspiration
    from service_experience import service_tools, onsite
    model = model or catalogue()
    if isinstance(category, str):
        category = next(c for c in model['categories'] if c['id'] == category)
    ident, route = category['id'], category['route']
    title, guidance = PREPARATION[ident]
    ids = set(category['designIds'])
    designs = [d for d in model['designs'] if d['id'] in ids]
    fixture_ids = set(category.get('reviewFixtureIds', []))
    fixtures = [d for d in model.get('reviewFixtures', {}).get('designs', []) if d['id'] in fixture_ids]
    hero_design = (fixtures[0] if ident == 'uniforms-group-orders' and fixtures else designs[0] if designs else fixtures[0] if fixtures else None)
    hero_visual = '<figure class="p2-category-visual">' + _photo(hero_design, True) + '<figcaption>' + _text(hero_design['workmanshipLabel']) + '</figcaption></figure>' if hero_design else ''
    if hero_design and hero_design.get('reviewOnly'):
        hero_visual = _review_block(hero_visual)
    cover = (breadcrumb([('Home', '/'), ('Custom Tailoring', '/services/custom-tailoring/'), (category['name'], None)])
             + '<section class="p2-category-hero p2-visual-hero"><div><p class="home-eyebrow">Custom Tailoring · Kigali, Rwanda</p><h1>' + _text(category['name']) + '</h1><p>' + _text(category['description']) + '</p><p class="p2-hero-guidance">' + _text(guidance) + '</p>'
             + (_review_block('<p class="p2-review-notice">Protected staging illustration review. Original drawings show the proposed browsing experience; actual garment photographs and capability approval are still required.</p>') if hero_design and hero_design.get('reviewOnly') else '')
             + '<div class="p2-hero-actions">' + _button('Request a Quotation') + '<a class="home-button home-button-outline" href="#designs">Explore Designs</a></div></div>' + hero_visual + '</section>')
    gallery = _filters(category)
    if fixtures:
        gallery += _review_block('<aside class="p2-review-notice" data-review-fixture-notice><strong>Protected staging · original illustration review</strong><p>These are examples prepared for owner evaluation, not confirmed service capabilities, available designs or fabric stock. The drawings are not photographs or completed Mr Sewing work. View and preview a configuration here; review samples cannot be added to a real quotation or submitted. Approved photographs and style metadata replace the corresponding review examples automatically.</p></aside>'
                    + '<div class="p2-design-grid p2-review-grid">' + ''.join(_card(d, [s['id'] for s in category['styles'] if d['id'] in s.get('reviewFixtureIds', [])]) for d in fixtures) + '</div>')
    if designs:
        if ident == 'uniforms-group-orders':
            gallery += '<div class="p2-group-shared-heading" data-styles="all"><h3>Shared tailoring references for group assessment</h3><p>These approved tailoring references can be discussed for an individual or a group. They do not establish a uniform design or confirmed uniform-manufacturing capability. Keep each garment’s original identity and confirm the actual organization requirements.</p></div>'
        gallery += '<div class="p2-design-grid">' + ''.join(_card(d, [s['id'] for s in category['styles'] if d['id'] in s.get('designIds', [])]) for d in designs) + '</div>'
    gallery_intro = 'View an image to explore its details. Request This Design opens the configurator here; only Add to My Quotation saves an approved catalogue selection. Actual references are made to order, subject to assessment and quotation.'
    if not designs and not fixtures:
        gallery += '<div class="p2-own-design"><h3>' + _text(title) + '</h3><p>' + _text(guidance) + '</p>' + _button('Configure Your Garment') + '</div>'
    if not designs:
        gallery += '<div class="p2-own-design"><h3>Bring your own design or request advice</h3><p>The team assesses suitability, construction, fabric and the complete garment specification before confirming a quotation.</p>' + _button('Configure Your Garment') + '</div>'
    elif not fixtures:
        gallery += '<p class="p2-source-note">Style filters use approved catalogue metadata. Other examples prepared for owner evaluation, not confirmed service capabilities, require individual assessment.</p>'
    body = cover + service_tools('custom-tailoring') + _section('designs', 'Explore Designs', gallery, gallery_intro)
    from service_information import tailoring_payment_notice
    body += tailoring_payment_notice()
    if designs:
        body += _section('garment-preparation', title, '<p>' + _text(guidance) + '</p>' + _button('Use My Own Design or Request Advice', css='home-button home-button-outline'))
    body += _section('fabric-and-fit', 'Fabric, colour and fit', '<div class="p2-guidance-grid"><article><h3>Choose a fabric direction</h3><p>Explore fabric references, request guidance, or ask for an assessment of your own fabric. Material, appearance, availability and commercial tier are confirmed separately.</p><a href="/guides/fabrics/" data-service-topic="fabric">Explore the Fabric Guide</a></article><article><h3>Plan measurements and fittings</h3><p>You do not need completed measurements to begin your quotation. Discuss measurement and fitting arrangements with the team before the order is agreed.</p><a href="/measurements/" data-service-topic="measurements">Read Measurements &amp; Fittings</a></article></div>')
    if ident == 'complete-outfits':
        body += _section('outfit-components', 'Specify every piece', '<p>List the jacket, trousers, shirt, blouse, waistcoat or other pieces you require, with a reference and requirements for each. A coordinated outfit is an enquiry about its components; it does not establish a fixed package, included garment or automatic outfit discount. Each piece retains its agreed scope, fabric and fitting requirements.</p>')
    body += _process(category)
    body += _section('pricing', 'Pricing', '<p>Explore our prices and quotation options.</p><details data-service-pricing><summary>Explore Pricing</summary><p>Request a Quotation for ' + _text(category['name']) + ', the selected design, fabric, quantity and agreed requirements. Unconfirmed prices or charges need individual assessment; any known subtotal is not a final payable quotation.</p><p>Payment, delivery and applicable benefits are confirmed for the relevant service and order. <a href="/payments/" data-service-topic="payments">Payments &amp; Express Service</a> · <a href="/delivery-and-collection/" data-service-topic="delivery">Shipping &amp; Delivery</a>.</p>' + _button('Prepare My Quotation') + '</details>')
    if ident == 'uniforms-group-orders':
        body += _section('group-assessment', 'One group enquiry, individual requirements', '<p>Organization and group requirements receive a special assessment, including quantities, designs, sizing, fabric, fittings and the proposed schedule. Keep each garment and configuration in My Quotation so the team can review the complete request.</p><p>More than five newly manufactured garments routes to group assessment. Organization requirements may need this assessment at smaller quantities; ordinary quantity discounts are not automatically applied to a group quotation.</p>')
    body += onsite('custom-tailoring') + _section('clothing-categories', 'Explore More Clothing', category_links(ident))
    body += service_cards(exclude='custom-tailoring', ident='other-services', title='Other Services') + our_work() + outfit_inspiration()
    body += '<noscript><p class="p2-noscript">Enable JavaScript to configure garments and use My Quotation. You can still view the individual design pages and contact the team through the permanent contact actions.</p></noscript>'
    seo = json.loads((ROOT / '_data/public-page-seo.json').read_text())[route]
    return _frame(route, seo['title'].split(' | ')[0], seo['description'], body, ident)


def render_onsite():
    from universal_quotation import configuration
    from customer_navigation import breadcrumb
    from service_experience import service_tools
    from phase_one_presentation import service_cards, our_work, outfit_inspiration
    info = configuration()['onsite']
    image = json.loads((ROOT / '_data/service-hero-images.json').read_text())['images']['mobile-fitting']
    cover = (breadcrumb([('Home', '/'), ('Services', '/services/'), ('On-site Service', None)])
             + '<section class="p2-onsite-hero"><div><p class="home-eyebrow">Independent service · Kigali &amp; assessed locations</p><h1>On-site Service</h1><p>Professional assistance at your agreed location. One complete appointment package brings measurements, fabric guidance, fitting and garment planning together within your reserved time.</p><div class="p2-hero-actions">' + _button('Configure an On-site Appointment', 'onsite') + '<a class="home-button home-button-outline" href="#service-info-mobile">Explore the Package &amp; Fees</a></div></div><img src="' + _text(image['src']) + '" width="' + str(image['width']) + '" height="' + str(image['height']) + '" alt="' + _text(image['alt']) + '" loading="eager" fetchpriority="high" decoding="async"></section>')
    from service_catalogue import onsite_activity_grid
    body = cover + service_tools('mobile-fitting') + onsite_activity_grid() + _section('service-info-mobile', 'Your On-site appointment', onsite_information())
    body += _section('onsite-process', 'How to arrange your appointment', '<ol class="p1-process"><li><h3>Share your requirements</h3><p>Choose the region and preferred duration, explain your location, participants and workload, and request a date and time.</p></li><li><h3>Review the assessment</h3><p>The team confirms feasibility, availability, the reserved scope, any linked-order eligibility and the complete quotation.</p></li><li><h3>Agree and arrange payment</h3><p>Accept the confirmed arrangement and follow verified payment instructions. Independent appointments require the agreed appointment fee before dispatch or attendance.</p></li><li><h3>Prepare for the visit</h3><p>Have relevant garments, references and access arrangements ready. Your reserved appointment time excludes travel.</p></li></ol>' + _button('Prepare My On-site Request', 'onsite'))
    body += service_cards(exclude='mobile-fitting', ident='other-services', title='Other Services') + our_work() + outfit_inspiration()
    seo = json.loads((ROOT / '_data/public-page-seo.json').read_text())[info['route']]
    return _frame(info['route'], 'On-site Service', seo['description'], body)


def render_services():
    from phase_one_presentation import service_cards
    from service_experience import service_tools
    body = ('<section class="p2-category-hero"><p class="home-eyebrow">Mr Sewing Fashion · Kigali, Rwanda</p><h1>Our Services</h1><p>Custom clothing, care for garments you already own, and professional appointments at an agreed location. Choose the service that fits your requirements and discuss the scope with our team.</p></section>'
            + service_tools('custom-tailoring') + service_cards()
            + _section('clothing-categories', 'Explore Clothing Categories', category_links())
            + '<p>For individually assessed specialist requirements, <a href="/services/vip/">explore VIP assistance</a>.</p>')
    return _frame('/services/', 'Tailoring & Garment Services', 'Explore Custom Tailoring, Alterations & Repairs, Garment Care and independent On-site appointments with Mr Sewing Fashion in Kigali, Rwanda.', body)


def outputs():
    from universal_quotation import catalogue
    model = catalogue()
    result = {ROOT / c['route'].strip('/') / 'index.html': render_category(c, model) for c in model['categories']}
    result[ROOT / 'services/mobile-fitting/index.html'] = render_onsite()
    result[ROOT / 'services/index.html'] = render_services()
    result[ROOT / 'assets/phase-two-pages.css'] = (ROOT / '_templates/phase-two-pages.css').read_text() + service_card_styles() + onsite_styles()
    return result
