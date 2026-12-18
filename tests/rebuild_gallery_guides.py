#!/usr/bin/env python3
"""Private rebuild source contracts; render in memory without generating pages."""
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_collections
import build_journey
import customer_guides
import fabric_collections
import suit_references
from build_about import leadership_section


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.links = []
        self.cards = []
        self.h1 = 0
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'h1':
            self.h1 += 1
        if tag == 'a':
            self.links.append(attrs.get('href', ''))
        if tag == 'article' and attrs.get('class') == 'show-card':
            self.cards.append(attrs['data-id'])


class GalleryGuideContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.designs = build_collections.load()[0]

    def test_static_showroom_has_all_ordered_designs_and_direct_actions(self):
        document = Document(build_collections.render('collections.html', 'all', 'Showroom', self.designs))
        self.assertEqual(document.h1, 1)
        self.assertEqual(document.cards, [d['id'] for d in self.designs])
        self.assertEqual(len(set(document.cards)), len(self.designs))
        self.assertTrue({'MS-174','MS-175','MS-176'} <= set(document.cards))
        for design in self.designs:
            self.assertIn(build_collections.design_route(design), document.links)
        self.assertIn('/request/custom-tailoring/?suit=1', document.links)
        self.assertIn('/our-work/', document.links)

    def test_design_fallback_keeps_exact_photo_and_category(self):
        from selected_designs import image_url
        for design in self.designs:
            with self.subTest(design=design['id']):
                document = Document(build_collections.render_design(design, self.designs))
                self.assertEqual(document.h1, 1)
                action = next(url for url in document.links if url.startswith('/services/custom-tailoring/fabric/?'))
                query = parse_qs(urlsplit(action).query)
                self.assertEqual(query['design'], [design['id']])
                self.assertEqual(query['photo'], [image_url(design['images'][0]['src'])])
                category = suit_references.assignment(design['id'])
                if category:
                    self.assertEqual(query['category'], [category['gender']])
                    self.assertEqual(query['suitCategory'], [category['id']])
                for image in design['images']:
                    self.assertIn(image['src'], document.links)

    def test_category_and_style_can_start_direct_or_own_design_requests(self):
        # The new canonical audience pages configure in place; legacy style
        # detail destinations retain their existing URL fallback journey.
        from universal_quotation import catalogue
        aliases = catalogue()['designAliases']
        self.assertEqual(aliases, {'MS-006': 'MS-005', 'MS-007': 'MS-005'})
        for gender in ('men', 'women'):
            source = suit_references.landing(gender, self.designs)
            document = Document(source)
            self.assertEqual(document.h1, 1)
            self.assertIn('data-quotation-open="garment"', source)
            self.assertIn('Use My Own Design or Request Advice', source)
            for route in ('/guides/fabrics/', '/measurements/', '/services/mobile-fitting/', '/payments/'):
                self.assertIn(route, document.links)
            for design in suit_references.audience_designs(gender, self.designs):
                if design['id'] in aliases:
                    self.assertIn('data-quotation-design="' + aliases[design['id']] + '"', source)
                    continue  # Every exact legacy detail URL is checked above.
                self.assertIn('data-quotation-design="' + design['id'] + '"', source)
                self.assertIn(build_collections.design_route(design), document.links)
        for source in [suit_references.gallery(c, self.designs) for c in suit_references.categories()]:
            document = Document(source)
            self.assertEqual(document.h1, 1)
            self.assertIn('/request/custom-tailoring/?suit=1', document.links)
            self.assertTrue(any('/special-order/?category=' in url for url in document.links))
            for route in ('/guides/fabrics/', '/measurements/', '/customer-information/'):
                self.assertIn(route, document.links)
            # Phase One upgrades the shared panel to in-page topic navigation.
            # Its real dedicated-URL fallbacks remain, as do style signposts.
            shared_routes = (('/services/mobile-fitting/', '/payments/')
                             if 'data-service-experience=' in source
                             else ('/customer-information/#on-site', '/customer-information/#payments'))
            for route in shared_routes:
                self.assertIn(route, document.links)

    def test_guides_preserve_catalogue_and_shared_information(self):
        catalogue = fabric_collections.catalogue()
        self.assertEqual(len(catalogue['collections']), 7)
        self.assertEqual(sum(len(c['styles']) for c in catalogue['collections']), 26)
        self.assertEqual(len(catalogue['patterns']), 17)
        colours = json.loads((ROOT / '_data/fabric-colours.json').read_text())['colours']
        self.assertEqual(len(colours), 50)
        guide = customer_guides.fabric_guide()
        from fabric_classifications import catalogue as evaluation_catalogue, START, END
        from prepare_release_candidate import without_fabric_evaluation
        self.assertEqual(guide.count(START), 1)
        self.assertEqual(guide.count(END), 1)
        self.assertNotIn('<img ', without_fabric_evaluation(guide),
                         'Ordinary collection cards must not imply verified fabric stock photos')
        illustrations = evaluation_catalogue()['illustrations']
        self.assertEqual(guide.count('<img '), len(illustrations))
        for image in illustrations:
            self.assertIn('src="' + image['src'] + '"', guide)
            self.assertIn('illustration', image['alt'])
            self.assertIn('not a verified supplier sample', image['caption'])
            self.assertEqual(hashlib.sha256((ROOT / image['src'].lstrip('/')).read_bytes()).hexdigest(), image['sha256'])
        for source in [guide] + [fabric_collections.detail_template(c['id']) for c in catalogue['collections']]:
            self.assertIn('/customer-information/#payments', Document(source).links)
            if source != guide:
                self.assertNotIn('<img ', source, 'No verified representative collection photograph has been recorded')
        illustrations = customer_guides.measurements()
        self.assertEqual(illustrations.count('class="measurement-photo"'), 11)
        self.assertIn('/customer-information/#on-site', Document(illustrations).links)

    def test_only_existing_projects_and_inactive_leadership(self):
        projects = build_journey.projects()
        self.assertEqual(len({p['slug'] for p in projects}), len(projects))
        self.assertTrue({'off-white-graduation-suit','light-grey-and-navy','soft-ivory-tailoring','cobalt-blue-suit','blue-jacket-black-trousers'} <= {p['slug'] for p in projects})
        self.assertEqual(leadership_section(), '')
        for project in projects:
            document = Document(build_journey.project_page(project))
            self.assertEqual(document.h1, 1)
            for image in project['images']:
                self.assertIn(image['src'], document.links)
            self.assertIn('/customer-information/', document.links)

    def test_express_routes_to_shared_conditions_and_four_services(self):
        service = next(s for s in build_journey.services() if s['id'] == 'express')
        document = Document(build_journey.service_page(service))
        self.assertEqual(document.h1, 1)
        for route in ('/customer-information/#express', '/customer-information/#after-hours',
                      '/services/custom-tailoring/', '/suits/', '/services/alterations/', '/services/garment-care/'):
            self.assertIn(route, document.links)


if __name__ == '__main__':
    unittest.main()
