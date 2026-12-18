#!/usr/bin/env python3
"""Owner-approved December reference uploads: identity, gating and projections."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_collections
from homepage_galleries import collection_items
from media_sorting import verified_day, verified_publication
from selected_designs import design_media, image_url
from suit_references import assignment, references

BASELINE = '732907ff5bd15429855ec7a55bc1922012928efa'
UPLOAD = 'd0117202f27ec5fa219b05ff5a32cae6fbc968c8'
EXPECTED = {
    'MS-174': {
        'name': 'Elegant White Power Suit',
        'original': 'The Elegant White Power Suit.webp',
        'sha256': 'd6fc054f9f23a492cf777a90fb12bfb96cc23071f9fa3dde37d4b2258c6384f8',
        'dimensions': (956, 1646), 'bytes': 25486,
        'category': 'women-single-breasted',
        'description': "A sophisticated white women's pantsuit featuring a fitted, waist-defining blazer with an overlapping front and elegant wide-leg trousers. A timeless design suitable for business meetings, formal events and professional occasions.",
    },
    'MS-175': {
        'name': 'Classic Brown Executive Suit',
        'original': 'The Classic Brown Executive Suit.webp',
        'sha256': '164045f98adf3fc1e018b0ef2b87cbccb616dc19d031b0cfc137dd7de7c6ace6',
        'dimensions': (1060, 1484), 'bytes': 41344,
        'category': 'women-double-breasted',
        'description': "A stylish brown women's suit featuring a tailored double-breasted blazer, matching straight-leg trousers and a coordinating brown tie. A confident, polished look suitable for corporate wear, business meetings and formal occasions.",
    },
    'MS-176': {
        'name': 'Lavender Elegance Suit',
        'original': 'Lavender Elegance Suit.webp',
        'sha256': 'd2936a36049525a49e69b569351e353ba6f0aa99f3d0c0adf681c5a3deeb9f49',
        'dimensions': (1122, 1402), 'bytes': 47066,
        'category': 'women-double-breasted',
        'description': "A beautiful lavender women's pantsuit featuring a structured, double-breasted blazer with a fitted waist and flowing wide-leg trousers. A refined, modern look suitable for business, formal celebrations and special occasions.",
    },
}


def load_json(name):
    return json.loads((ROOT / '_data' / (name + '.json')).read_text())


def baseline_json(name):
    return json.loads(subprocess.check_output(
        ['git', 'show', BASELINE + ':_data/' + name + '.json'], cwd=ROOT, text=True))


class NewWomensReferenceRegistrationTests(unittest.TestCase):
    def test_original_uploads_names_descriptions_and_publication_scope(self):
        source = load_json('collection-designs')
        records = {d['id']: d for d in source['designs']}
        registry = load_json('collection-id-registry')
        inventory = load_json('collection-image-inventory')
        self.assertGreater(source['nextId'], max(int(ident.split('-')[1]) for ident in records))
        for ident, expected in EXPECTED.items():
            with self.subTest(ident=ident):
                record = records[ident]
                image = record['images'][0]
                path = ROOT / expected['original']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected['sha256'])
                self.assertEqual(path.stat().st_size, expected['bytes'])
                self.assertEqual(registry[ident], expected['original'])
                self.assertEqual(record['sourceAnchor'], expected['original'])
                self.assertEqual(record['name'], expected['name'])
                self.assertEqual(record['description'], expected['description'])
                self.assertEqual((image['width'], image['height']), expected['dimensions'])
                self.assertEqual(image['originalPath'], expected['original'])
                self.assertEqual(image['src'], '/' + expected['original'])
                self.assertEqual(image['fit'], 'contain')
                self.assertIn('black background', image['alt'])
                self.assertEqual(record['classification'], 'reference-design')
                self.assertEqual(record['provenance'], 'design_inspiration')
                self.assertEqual(record['gender'], 'women')
                self.assertTrue(record['published'])
                self.assertEqual(record['rightsStatus'], 'approved')
                self.assertTrue(record['publicationPermission']['approved'])
                self.assertEqual(record['publicationBlockers'], [])
                self.assertEqual(record['uploadCommit'], UPLOAD)
                self.assertEqual(record['mediaDateAdded'], '2026-12-01')
                self.assertEqual(record['mediaDateBasis'], 'verified-upload')
                self.assertIn(UPLOAD, record['mediaDateEvidence'])
                self.assertIsNotNone(verified_day(record))
                self.assertIsNone(verified_publication(record), 'Upload is not first-publication evidence')
                self.assertNotIn('published_at', record)
                self.assertNotIn('price', record)
                self.assertNotIn('stock', record)
                row = next(r for r in inventory['images'] if r['originalImagePath'] == expected['original'])
                self.assertEqual(row['designId'], ident)
                self.assertEqual(row['galleryLocation'], build_collections.design_route(record))
                self.assertEqual(inventory['sourceHashes'][expected['original']], expected['sha256'])

    def test_existing_registry_records_and_historical_metadata_are_unchanged(self):
        old = baseline_json('collection-designs')
        current = load_json('collection-designs')
        current_by_id = {record['id']: record for record in current['designs']}
        self.assertEqual([current_by_id[record['id']] for record in old['designs']], old['designs'])
        self.assertEqual(current['retiredIds'], old['retiredIds'])
        old_registry = baseline_json('collection-id-registry')
        current_registry = load_json('collection-id-registry')
        self.assertEqual({k: current_registry[k] for k in old_registry}, old_registry)
        self.assertTrue(set(EXPECTED) <= set(current_registry) - set(old_registry))

    def test_shared_gallery_home_and_selected_design_projections(self):
        public = build_collections.load()[0]
        women = [d for d in public if d['id'] in EXPECTED]
        self.assertEqual([d['id'] for d in women], list(EXPECTED))
        home = list(dict.fromkeys(d['id'] for d in collection_items('women')))
        self.assertEqual(home[:3], list(EXPECTED))
        media = design_media()
        for design in women:
            with self.subTest(ident=design['id']):
                ident = design['id']
                expected = EXPECTED[ident]
                category = assignment(ident)
                self.assertEqual(category['id'], expected['category'])
                self.assertIn(ident, [d['id'] for d in references(category, public)])
                self.assertEqual(build_collections.workmanship_label(design), 'Design Inspiration')
                self.assertEqual(design['images'][0]['fit'], 'contain')
                self.assertIn('object-fit:contain;background:#000', build_collections.picture(design['images'][0]))
                self.assertEqual(media[ident]['name'], expected['name'])
                self.assertEqual(media[ident]['images'][0]['url'], image_url('/' + expected['original']))
                self.assertEqual(media[ident]['route'], build_collections.design_route(design))

    def test_no_shop_or_completed_work_publication_was_created(self):
        for filename in ('shop-products', 'shop-public-enquiries'):
            self.assertEqual(load_json(filename), baseline_json(filename))
        old = baseline_json('customer-projects')['projects']
        current = load_json('customer-projects')['projects']
        by_slug = {project['slug']: project for project in current}
        self.assertEqual([by_slug[project['slug']] for project in old], old)
        # Later approved genuine projects do not convert these inspirations into completed work.
        self.assertFalse(set(EXPECTED) & {p.get('sourceDesignId') for p in current})


if __name__ == '__main__':
    unittest.main()
