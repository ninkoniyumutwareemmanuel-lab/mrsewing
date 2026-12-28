#!/usr/bin/env python3
"""Owner-supplied Home illustration, safe delivery and retained destinations.

Tests use committed local assets and in-memory invalid metadata. They never
modify source records, contact a provider or transmit advertising events.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_collections import load
from build_homepage import render
from homepage_content import render_sections
from homepage_resources import hero_media, hero_preloads

BASE = '237499e706fc7f01fd12dac3a5ac39e0068d990a'
SOURCE_SHA = '5a4b02961a4ef4449b37b038a542d9a00b1bdb96443ffd3dc7861e6f51f2632d'
ORIGINAL_HASHES = {
    SOURCE_SHA,
    '1ed0bff3b9cc4f020274545106879556e3db4120bb125ce29f09b4dc094c7a02',
    '2fe226a38a33e4a9cdff9216762a9c2bdb44ed275740518257d9981292791705',
}


def old(path):
    return subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)


class Elements(HTMLParser):
    def __init__(self, markup):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class OwnerHeroReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata = json.loads((ROOT / '_data/homepage-hero-delivery.json').read_text())
        cls.sections = render_sections()

    def test_derivatives_decode_with_correct_integrity_dimensions_and_full_aspect(self):
        data = self.metadata
        self.assertEqual(data['sourceSha256'], SOURCE_SHA)
        self.assertEqual((data['sourceWidth'], data['sourceHeight']), (1672, 941))
        self.assertEqual(data['kind'], 'illustration')
        self.assertEqual([v['width'] for v in data['variants']], [480, 768, 1024, 1440, 1600])
        for variant in data['variants']:
            path = ROOT / variant['src']
            with self.subTest(path=variant['src']):
                self.assertEqual(sha256(path.read_bytes()).hexdigest(), variant['sha256'])
                self.assertEqual(path.stat().st_size, variant['bytes'])
                with Image.open(path) as image:
                    self.assertEqual(image.format, 'WEBP')
                    self.assertEqual(image.size, (variant['width'], variant['height']))
                    self.assertLessEqual(abs(image.height - image.width * 941 / 1672), 0.5)
                    image.verify()

    def test_matched_preload_eager_image_and_truthful_illustration_alt(self):
        hero = self.sections['hero']
        image = next(a for tag, a in Elements(hero).tags if tag == 'img' and a.get('class') == 'hero-lcp')
        preload = next(a for tag, a in Elements(hero_preloads(hero)).tags if tag == 'link')
        self.assertEqual(image['loading'], 'eager')
        self.assertEqual(image['fetchpriority'], 'high')
        self.assertEqual(image['decoding'], 'async')
        self.assertEqual(preload['imagesrcset'], image['srcset'])
        self.assertEqual(preload['imagesizes'], image['sizes'])
        self.assertIn('illustration', image['alt'].lower())
        self.assertNotIn('hero-image-note', hero)
        self.assertEqual(sum(tag == 'img' and a.get('class') == 'hero-lcp' for tag, a in Elements(render()).tags), 1)
        self.assertNotIn('{{', hero)

    def test_supporting_inventory_keeps_old_records_and_does_not_publish_a_garment(self):
        current = json.loads((ROOT / '_data/collection-image-inventory.json').read_text())['images']
        previous = json.loads(old('_data/collection-image-inventory.json'))['images']
        self.assertEqual(current[:len(previous)], previous)
        added = current[len(previous):]
        expected = {v['src'] for v in self.metadata['variants']}
        self.assertEqual({r['originalImagePath'] for r in added}, expected)
        for row in added:
            self.assertIsNone(row['designId'])
            self.assertIsNone(row['galleryLocation'])
            self.assertEqual(row['rightsStatus'], 'approved')
            self.assertEqual(row['provenance'], 'not_a_design_record')
        designs, _ = load()  # Also exercises the unchanged strict all-image inventory.
        public_design_paths = {p['src'].lstrip('/') for d in designs for p in d['images']}
        self.assertTrue(expected.isdisjoint(public_design_paths))
        for path in ('_data/collection-designs.json', '_data/customer-projects.json'):
            self.assertEqual(sha256((ROOT / path).read_bytes()).digest(), sha256(old(path)).digest())

    def test_original_reference_files_and_private_paths_are_not_in_public_assets(self):
        metadata_text = json.dumps(self.metadata)
        for marker in ('/workspace/', 'references-originals/', 'Combined-Homepage-Mockup.jpg', '.zip'):
            self.assertNotIn(marker, metadata_text)
        forbidden = {'Mr-Sewing-Combined-Homepage-Mockup.jpg', 'Mr-Sewing-Tailor-Hero-Concept.webp', 'Mr-Sewing-Homepage-Originals.zip'}
        self.assertFalse(any(p.name in forbidden for p in ROOT.rglob('*') if p.is_file()))
        for variant in self.metadata['variants']:
            self.assertNotIn(variant['sha256'], ORIGINAL_HASHES)

    def test_invalid_or_outside_asset_metadata_fails_closed_without_source_mutation(self):
        fixtures = []
        for key, value in [('kind', 'completed_customer_work'), ('schemaVersion', 99), ('alt', ''), ('variants', [])]:
            fixture = deepcopy(self.metadata)
            fixture[key] = value
            fixtures.append(fixture)
        for value in ('assets/homepage-photo-first/nonexistent.webp', '../private.webp',
                      'assets/homepage-photo-first/../private.webp', '/workspace/private.webp',
                      'https://example.invalid/image.webp', 'assets/homepage-photo-first/unsafe\\image.webp'):
            fixture = deepcopy(self.metadata)
            fixture['variants'][0]['src'] = value
            fixtures.append(fixture)
        fixture = deepcopy(self.metadata)
        fixture['variants'][0]['width'] = 0
        fixtures.append(fixture)
        original = (ROOT / '_data/homepage-hero-delivery.json').read_bytes()
        for index, fixture in enumerate(fixtures):
            with self.subTest(fixture=index), patch('homepage_resources.json.loads', return_value=fixture):
                with self.assertRaises(ValueError):
                    hero_media()
        self.assertEqual((ROOT / '_data/homepage-hero-delivery.json').read_bytes(), original)

    def test_compact_services_have_existing_routes_and_preserve_full_explanations(self):
        markup = self.sections['services']
        routes = [a['href'] for tag, a in Elements(markup).tags if 'data-home-service-choice' in a]
        self.assertEqual(routes, ['/services/custom-tailoring/', '/uniforms-group-orders/',
                                  '/services/alterations/', '/services/garment-care/',
                                  '/services/wedding-tailoring/', '/services/mobile-fitting/'])
        for route in routes:
            self.assertTrue((ROOT / route.lstrip('/') / 'index.html').is_file())
        self.assertNotIn('curtain', markup.lower())
        previous = json.loads(old('_data/homepage-content.json'))
        for card in previous['services']['cards']:
            self.assertIn(card['description'], unescape(markup))
        self.assertLess(markup.index('home-service-choice-grid'), markup.index('home-journey-preview'))
        self.assertLess(markup.index('home-journey-preview'), markup.index('home-original-service-content'))
        self.assertEqual(len([a for _, a in Elements(markup).tags if 'data-service-card' in a]), 4)

    def test_owner_review_promotes_existing_browsing_action_without_changing_service_routes(self):
        previous = json.loads(old('_data/homepage-content.json'))['hero']['actions']
        current = json.loads((ROOT / '_data/homepage-content.json').read_text())['hero']['actions']
        self.assertEqual(current,[next(item for item in previous if item.get('href')=='/collections/')])
        for route in ('/measurements/', '/faq/', '/contact/#locations-heading'):
            self.assertIn('href="' + route + '"', self.sections['services'])


if __name__ == '__main__':
    unittest.main()
