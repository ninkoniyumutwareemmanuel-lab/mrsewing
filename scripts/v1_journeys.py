"""Source-driven V1 category journeys over the existing catalogue and quote engine."""
from pathlib import Path
from html import escape
import json

ROOT = Path(__file__).resolve().parents[1]


def pages():
    return json.loads((ROOT / '_data/v1-service-journeys.json').read_text())['pages']


def render(category, model):
    from phase_two_pages import _frame, _section, _card, _filters, _button, category_links
    from mensuits_pilot import cover
    from category_layout import gallery, decorate
    from service_experience import service_tools
    from commercial_policy import timing, fabrics, express_charges, texts
    row = pages()[category['id']]
    ids = set(category.get('displayDesignIds', category['designIds'])) - set(category.get('sharedReferenceIds', []))
    category = {**category, 'styles': [{**s, 'designIds': [i for i in s.get('designIds', []) if i in ids]} for s in category['styles'] if s['id'] == 'all' or any(i in ids for i in s.get('designIds', []))]}
    designs = [d for d in model['designs'] if d['id'] in ids]
    raw = {r['id']: r for r in json.loads((ROOT / '_data/collection-designs.json').read_text())['designs']}
    ordered = []
    for design in designs:
        preferred = raw[design['id']].get('catalogueMetadata', {}).get('categoryPhotoPreferences', {}).get(category['id'])
        if preferred:
            assert preferred in {i['src'] for i in design['images']}, 'Category photo must belong to its verified design/project'
            design = {**design, 'images': sorted(design['images'], key=lambda i: i['src'] != preferred)}
        ordered.append(design)
    designs = ordered
    body = cover(category) + service_tools('custom-tailoring')
    body += _section('designs', 'Explore Design References', gallery(category, designs, [], _card, _filters, 'Tap a photograph to inspect its related views. Request a design or discuss your own requirements; only an explicit Save selection adds a quotation item. Use Request a Quote to review saved choices or contact the team.'))
    body += _section('requirements', 'Plan your requirements', '<ul>' + ''.join('<li>' + escape(x) + '</li>' for x in row['requirements']) + '</ul>' + _button('Discuss My Requirements', css='home-button home-button-outline'))
    body += _section('process', 'From enquiry to agreed work', '<ol class="p1-process"><li><h3>Share the actual specification</h3><p>Choose a cleared reference or describe your own garment. List each piece, quantity and preferred date.</p></li><li><h3>Review fabric, measurements and feasibility</h3><p>The team assesses material, construction, measurement and fitting arrangements before confirming the scope and quotation.</p></li><li><h3>Agree the order</h3><p>An enquiry or saved selection is not an accepted order. Custom production starts with the official production-start notice.</p></li></ol>')
    body += _section('fabric-and-fit', 'Fabric and fittings', '<p>' + escape(fabrics()) + '</p><p>Discuss measurement and fitting arrangements with the team. You do not need completed measurements to begin an enquiry. <a href="/guides/fabrics/">Fabric Guide</a> · <a href="/measurements/">Measurements &amp; Fittings</a>.</p>')
    schedule = timing('custom-tailoring') if row['schedule'] == 'custom-tailoring' else 'The schedule for this specification or group is confirmed individually after assessment. Ordinary garment estimates do not automatically confirm a group or specialist deadline.'
    body += _section('pricing', 'Quotation and completion', '<details data-service-pricing><summary>Pricing &amp; completion</summary><p>Individual quotation required for this category. Published ordinary suit, shirt or trouser prices are not automatically assigned to these garments. Unknown charges are not zero.</p><p>' + escape(schedule) + '</p><p>' + escape(express_charges()) + '</p><p>Any discounts, inclusions, delivery and tax treatment require confirmation for the actual quotation. <a href="/payments/">Payments &amp; Express</a> · <a href="/delivery-and-collection/">Delivery &amp; Collection</a>.</p></details>')
    body += _section('service-faq', 'Questions about ' + row['name'], ''.join('<details><summary>' + escape(f['question']) + '</summary><p>' + escape(texts().get(f.get('factKey'), f['answer'])) + '</p></details>' for f in row['faqs']))
    body += _section('remote-or-onsite', 'Start in Kigali or from abroad', '<p>Contact our Kigali team before arranging travel or sending material. Discuss remote measurements, references and any necessary fittings. International shipping, its costs and timing are assessed separately; no destination or delivery guarantee is implied.</p><p><a href="/booking/">Request a consultation</a> · <a href="/services/mobile-fitting/">Discuss an on-site appointment</a>.</p>')
    body += _section('related-services', 'Related services and guidance', '<nav aria-label="Related services">' + ' · '.join('<a href="' + escape(r, quote=True) + '">' + escape({'/clothing/african-menswear/':'African & Nigerian-Style Menswear','/clothing/complete-outfits/':'Complete Outfits','/services/custom-tailoring/':'Custom Tailoring','/uniforms-group-orders/':'Uniforms & Group Orders','/services/mobile-fitting/':'On-site Service','/measurements/':'Measurements','/clothing/graduation-gowns-caps/':'Graduation Gowns & Caps','/clothing/clergy-wear/':'Clergy Wear','/clothing/childrens-occasionwear/':'Children’s Occasionwear','/clothing/mens-shirts/':'Men’s Shirts','/clothing/womens-shirts-blouses/':'Women’s Shirts & Blouses','/clothing/womens-dresses/':'Women’s Dresses','/guides/fabrics/':'Fabric Guide'}.get(r, r)) + '</a>' for r in row['related']) + '</nav>')
    body += _section('clothing-categories', 'Explore More Clothing', category_links(category['id']))
    body += '<p class="home-shell"><a href="/our-work/">Explore verified Made by Mr Sewing projects</a>. Design Inspiration is labelled separately and is not a claim of completed work.</p>'
    seo = json.loads((ROOT / '_data/public-page-seo.json').read_text())[row['route']]
    return decorate(_frame(row['route'], row['name'], seo['description'], body, category['id']), category, designs)
