"""Focused source checks for the authorized Phase Two page architecture."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from phase_two_pages import outputs, onsite_information, render_category, category_links
from universal_quotation import catalogue, configuration


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        self.tags.append((tag, dict(attributes)))


def run():
    model = catalogue()
    seo = json.loads((ROOT / '_data/public-page-seo.json').read_text())
    result = outputs()
    expected = {'/mensuits/', '/womensuits/', '/clothing/mens-trousers/',
                '/clothing/womens-trousers/', '/clothing/mens-shirts/',
                '/clothing/womens-shirts-blouses/', '/clothing/complete-outfits/',
                '/clothing/jackets-separates/', '/uniforms-group-orders/'}
    assert {c['route'] for c in model['categories']} == expected
    assert len(result) == 12, 'Nine categories, existing On-site, Services, CSS'
    for c in model['categories']:
        source = result[ROOT / c['route'].strip('/') / 'index.html']
        tags = Tags(source).tags
        mains = [a for t, a in tags if t == 'main']
        assert len(mains) == 1 and 'data-universal-quotation' in mains[0]
        assert mains[0]['data-quotation-category'] == c['id']
        assert len(re.findall(r'<h1\b', source)) == 1
        assert '<link rel="canonical" href="https://mrsewingfashion.com' + c['route'] + '"' in source
        from html import escape
        assert '<title>' + escape(seo[c['route']]['title']) + '</title>' in source
        assert 'data-service-minimal-footer' in source
        assert 'data-service-experience="custom-tailoring"' in source
        cards = [a for t, a in tags if t == 'article' and a.get('class') == 'p2-design-card']
        assert [a['data-design-id'] for a in cards] == [d['id'] for d in model['designs'] if d['id'] in c['designIds']]
        for style in c['styles']:
            if style['id'] == 'all' or not style.get('designIds'):
                continue
            assert 'data-quotation-filter="' + style['id'] + '"' in source
            assert {a['data-design-id'] for a in cards if style['id'] in a['data-styles'].split()} == set(style['designIds'])
        for tag, a in tags:
            if 'data-quotation-view' in a:
                if a['data-quotation-view'].startswith('REVIEW-'):
                    d = next(d for d in model['reviewFixtures']['designs'] if d['id'] == a['data-quotation-view'])
                    assert tag == 'button' and d['reviewOnly'] and d['route'] is None
                else:
                    d = next(d for d in model['designs'] if d['id'] == a['data-quotation-view'])
                    assert tag == 'a' and a['href'] == d['route'], 'View keeps existing SEO detail fallback'
            if 'data-quotation-design' in a:
                assert tag == 'button' and a.get('type') == 'button'
        if not c['designIds']:
            assert 'Configure Your Garment' in source and 'assesses suitability' in source
            assert 'data-review-fixture="true"' in source, 'Missing photos have a labelled original visual review layout'
        assert 'owner evaluation, not confirmed service capabilities' in source
        assert not re.search(r'data-quotation-design[^>]+(?:wa.me|whatsapp)', source)
    # No wrong-garment image association is invented for the new categories.
    for c in model['categories']:
        if c['garment'] not in {'suit', 'group'}:
            assert not c['designIds'], 'New associations require reviewed source data'
    group = render_category('uniforms-group-orders', model)
    assert 'Shared tailoring references for group assessment' in group
    assert 'do not establish a uniform design or confirmed uniform-manufacturing capability' in group
    for c in model['categories']:
        assert 'href="' + c['route'] + '"' in category_links()
    info = onsite_information()
    from service_experience import onsite_information as panel_information, topic_content
    assert panel_information() == info and topic_content('onsite') == info
    for a in configuration()['onsite']['activities']:
        assert a['name'] in info
    rates = configuration()['onsite']['rates']
    parsed = Tags(info).tags
    assert sum(t == 'tr' for t, _ in parsed) == 7
    assert sum(t == 'td' for t, _ in parsed) == 12
    for amount in rates['kigali'] + rates['outside']:
        assert format(amount, ',') + ' RWF' in info
    assert '10:00–16:00' in info and 'Africa/Kigali' in info
    assert '100% of the agreed appointment fee' in info
    assert 'at least 70%' in info and 'verified paid' in info
    assert 'tax treatment' in info and 'not treated as zero' in info
    assert 'payment is not active' in info
    assert 'not automatically applied' in info and 'under review' in info
    assert not re.search(r'(?<!\d)(?:35,000|50,000)\b|optional add-on to an applicable principal service|unlimited entitlement', info)
    services = result[ROOT / 'services/index.html']
    for ident in ('custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting'):
        assert 'data-service-card="' + ident + '"' in services
    shell = json.loads((ROOT / '_data/site-shell.json').read_text())
    assert shell['serviceNavigation'] == ['custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting']
    assert shell['destinations']['mobile-fitting']['href'] == '/services/mobile-fitting/'
    assert shell['destinations']['mobile-fitting']['navLabel'] == 'On-site Service'
    faq = json.loads((ROOT / '_data/customer-faqs.json').read_text())['questions']
    assert '35,000' not in faq['mobile-fees']['question']
    assert faq['mobile-fees']['approvalDate'] == '2026-12-02'
    assert '100%' in faq['onsite-payment']['answer']
    print('PASS Phase Two pages: nine categories, authoritative cards/style filters, four services, shared On-site scope/12 base fees and pending safeguards')


if __name__ == '__main__':
    run()
