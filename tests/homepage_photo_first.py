#!/usr/bin/env python3
"""Home-only preservation/publication regression for the approved photo-first pass.

All fixtures are in memory or isolated temporary directories. These tests never
write commercial catalogue data or send enquiries, calls or advertising events.
Browser geometry, swiping and actual hosted access require separate evidence.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_homepage import render, Section
from homepage_content import render_sections
from homepage_galleries import project_items, completed_work_rail
from build_journey import projects
from site_seo import finalize

LIVE = '8fc27b0cf36ccd3dfddd9f3697502c31383b730e'
LEGACY = 'legacy-navy-graduation-suit'


def previous(path):
    return subprocess.check_output(['git', 'show', LIVE + ':' + path], cwd=ROOT)


class Page(HTMLParser):
    def __init__(self, markup):
        super().__init__(convert_charrefs=True)
        self.elements, self.text = [], []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def handle_data(self, text):
        self.text.append(text)


def extract(markup, tag, identifier=None):
    parser = Section(markup, tag, identifier)
    parser.feed(markup)
    if parser.markup is None:
        raise AssertionError('Required preserved element is absent: ' + str((tag, identifier)))
    return parser.markup


def tiles(markup):
    return [attrs for tag, attrs in Page(markup).elements if tag == 'li' and 'data-project' in attrs]


class HomepagePhotoFirstTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sections = render_sections()
        cls.source = render()
        cls.output = finalize(cls.source, ROOT / 'index.html')
        cls.old = previous('index.html').decode()

    def test_home_header_footer_support_and_every_existing_destination_survive(self):
        for tag, identifier in [('header', None), ('footer', None), ('form', ('id', 'supportForm'))]:
            with self.subTest(element=tag):
                # Compare digests to avoid dumping form/provider values on failure.
                self.assertEqual(sha256(extract(self.output, tag, identifier).encode()).hexdigest(),
                                 sha256(extract(self.old, tag, identifier).encode()).hexdigest())
        old_links = Counter(attrs['href'] for tag, attrs in Page(self.old).elements if tag == 'a' and 'href' in attrs)
        new_links = Counter(attrs['href'] for tag, attrs in Page(self.output).elements if tag == 'a' and 'href' in attrs)
        # The latest review explicitly removes duplicate button instances.
        # Preserve distinct useful destinations, rather than their old counts.
        from service_landings import whatsapp_url
        from urllib.parse import urlsplit
        expected_removed = '/whatsapp/?' + urlsplit(whatsapp_url('suits')).query
        self.assertEqual(old_links.keys() - new_links.keys(), {expected_removed},
                         'Only the redundant women-gallery WhatsApp prompt is removed')
        self.assertEqual(len(re.findall(r'<form\b', self.output)), len(re.findall(r'<form\b', self.old)))

    def test_business_policies_routes_tracking_and_backend_sources_stay_unchanged(self):
        paths = [
            '_data/business.json', '_data/customer-policy-facts.json', '_data/public-page-seo.json',
            '_data/seo-search-intent.json', '_data/site-shell.json', '_data/rebuild-preview.json',
            '_data/collection-designs.json', '_data/customer-projects.json',
            '_templates/shared/navigation.css', 'scripts/site_shell.py',
            '_templates/whatsapp-consent.js', '_templates/meta-event-adapter.js',
            '_templates/homepage-corrective.js', '_templates/homepage-sections.html',
            '_templates/homepage-footer.html', 'functions/_lib/shop-runtime.js',
            'functions/api/[[path]].js', 'sitemap.xml', 'robots.txt', '_headers',
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), sha256(previous(path)).hexdigest())

    def test_seo_identity_and_structured_business_data_remain_live_values(self):
        def seo(markup):
            return [(tag, attrs) for tag, attrs in Page(markup).elements
                    if tag == 'meta' and (attrs.get('name') in ('description', 'robots') or attrs.get('property', '').startswith('og:'))
                    or tag == 'link' and attrs.get('rel') == 'canonical']
        self.assertEqual(seo(self.output), seo(self.old))
        self.assertEqual(re.findall(r'<title>.*?</title>', self.output), re.findall(r'<title>.*?</title>', self.old))
        scripts = lambda markup: re.findall(r'<script type="application/ld\+json">(.*?)</script>', markup, re.S)
        self.assertEqual([json.loads(item) for item in scripts(self.output)], [json.loads(item) for item in scripts(self.old)])
        h1 = extract(self.output, 'h1')
        self.assertEqual(' '.join(''.join(Page(h1).text).split()), 'Your tailor in Kigali')
        self.assertIn('Custom suits and clothing, made to suit your design, style and measurements.', ''.join(Page(self.output).text))

    def test_work_tiles_project_the_complete_authoritative_photo_sequence(self):
        rail = self.sections['made_by_mr_sewing']
        expected = project_items()
        actual = tiles(rail)
        self.assertEqual([(p['data-project'], p['data-photo-source'], int(p['data-public-photo-index'])) for p in actual],
                         [(p['id'], p['photo']['src'], p['photoIndex']) for p in expected])
        # This explicit owner-approved family is one project, eight views. Its
        # catalogue remains authoritative rather than a new homepage file list.
        legacy = [p for p in actual if p['data-project'] == LEGACY]
        self.assertEqual(len(legacy), 8)
        self.assertEqual(legacy[0]['data-photo-source'], '/assets/images/legacy-graduation-03-full-suit.webp')
        self.assertEqual([int(p['data-public-photo-index']) for p in legacy], list(range(8)))
        self.assertEqual(actual[:8], legacy)
        links = [a['href'] for tag, a in Page(rail).elements if tag == 'a' and a.get('href', '').startswith('/our-work/')]
        self.assertTrue(all(link == '/our-work/' or link in {'/our-work/' + p['slug'] + '/' for p in projects()} for link in links))
        self.assertFalse(any('data-quotation-design' in a or 'data-quotation-open' in a for _, a in Page(rail).elements))
        self.assertNotIn('RWF', rail)  # Historical customer prices are not portfolio evidence.

    def test_future_approved_project_flows_through_the_existing_loader(self):
        fixture = deepcopy(projects()[0])
        fixture.update(slug='fixture-approved-future-project', title='Isolated future project fixture',
                       published_at='2099-01-01T00:00:00Z', published_at_evidence='Isolated test fixture, never published')
        fixture['images'] = fixture['images'][:2]
        with patch('build_journey.projects', return_value=projects() + [fixture]):
            actual = tiles(render_sections()['made_by_mr_sewing'])
        self.assertEqual([p['data-project'] for p in actual[:2]], [fixture['slug']] * 2)
        self.assertEqual([p['data-photo-source'] for p in actual[:2]], [p['src'] for p in fixture['images']])
        self.assertEqual([int(p['data-public-photo-index']) for p in actual[:2]], [0, 1])

    def test_unpublished_project_does_not_enter_completed_work_rail(self):
        # Exercise the real publication loader without modifying repository data.
        with TemporaryDirectory(prefix='mr-home-publication-fixture-') as directory:
            source = Path(directory)
            (source / '_data').mkdir()
            (source / '_data/customer-projects.json').write_text(json.dumps({'projects': [
                {'slug': 'fixture-unapproved-project', 'published': False, 'title': 'Must remain hidden'}
            ]}))
            with patch('project_catalog.ROOT', source):
                rail = completed_work_rail()
        self.assertNotIn('fixture-unapproved-project', rail)
        self.assertNotIn('Must remain hidden', rail)
        self.assertFalse(tiles(rail))

    def test_work_images_have_original_alts_dimensions_and_responsive_sources(self):
        rail = self.sections['made_by_mr_sewing']
        images = [attrs for tag, attrs in Page(rail).elements if tag == 'img']
        self.assertEqual(len(images), len(project_items()))
        for attrs in images:
            with self.subTest(src=attrs.get('src')):
                self.assertTrue(attrs.get('alt', '').strip())
                self.assertGreater(int(attrs['width']), 0)
                self.assertGreater(int(attrs['height']), 0)
                self.assertIn('srcset', attrs)
                self.assertIn('sizes', attrs)
                self.assertTrue((ROOT / attrs['src'].lstrip('/')).is_file())
        self.assertIn('blazer styled with cream trousers', ' '.join(p['photo']['alt'] for p in project_items()))

    def test_wedding_path_and_all_four_independent_services_remain_available(self):
        service = self.sections['services']
        self.assertTrue((ROOT / 'services/wedding-tailoring/index.html').is_file())
        self.assertIn('/services/wedding-tailoring/', service)
        cards = [attrs['data-service-card'] for tag, attrs in Page(service).elements if 'data-service-card' in attrs]
        self.assertEqual(cards, ['custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting'])
        self.assertLess(service.index('tailoring-primary-grid'), service.index('tailoring-photo-duo'))


if __name__ == '__main__':
    unittest.main()
