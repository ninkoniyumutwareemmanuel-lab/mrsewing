"""Approved tailoring-reference projections remain distinct from sale merchandise."""
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_collections import load as collection_load, design_route
from build_commerce import outputs, shop, draft_page
from public_enquiries import approved, design_references
from shop_catalog import load, ordered, route, category_route
import suit_references

BASELINE = '5a65372c4fbe485fbf6ff35b1dbaba83f9ab4b28'
WOMEN_IDS = ['MS-174', 'MS-175', 'MS-176']
from media_sorting import newest_first
_reference_source=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']
IDS=[record['id'] for record in newest_first(_reference_source) if record.get('published') is True and record.get('shopEnquiry',{}).get('enabled') is True]
OUT = Path(os.environ.get('SHOP_REFERENCE_ARTIFACTS', str(Path(tempfile.gettempdir()) / 'mrsewing-shop-references')))


class ShopReferenceProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.designs = collection_load()[0]
        cls.records = json.loads((ROOT / '_data/collection-designs.json').read_text())['designs']
        cls.by_id = {record['id']: record for record in cls.records}
        cls.references = design_references()
        cls.generated = outputs()

    def test_approved_references_have_no_merchandise_fields(self):
        self.assertEqual([p['id'] for p in self.references], IDS)
        self.assertEqual(len(approved()), 26)
        self.assertEqual(load(), [])
        forbidden = {'sku', 'priceRwf', 'priceApproved', 'stockQuantity', 'variations', 'specifications', 'approval', 'shopEnquiry', 'provenanceEvidence'}
        for projected in self.references:
            source = self.by_id[projected['id']]
            self.assertFalse(forbidden.intersection(projected))
            self.assertEqual(projected['referenceDesignId'], source['id'])
            self.assertEqual(projected['availability'], 'Available on Backorder')
            self.assertEqual(projected['category'], "Women's Suits" if source['gender']=='women' else "Men's Suits")
            for field in ('id', 'slug', 'name', 'description'):
                self.assertEqual(projected[field], source[field])
            self.assertEqual(projected['designUrl'], design_route(source))
            for projected_image, original in zip(projected['images'], source['images']):
                for field in ('src', 'alt', 'width', 'height', 'position', 'fit'):
                    if field in original:
                        self.assertEqual(projected_image[field], original[field])
                current = (ROOT / original['src'].lstrip('/')).read_bytes()
                if source['id'] in WOMEN_IDS:
                    preserved = subprocess.check_output(['git', 'show', BASELINE + ':' + original['src'].lstrip('/')], cwd=ROOT)
                    self.assertEqual(hashlib.sha256(current).digest(), hashlib.sha256(preserved).digest())

    def test_explicit_permission_is_typed_dated_and_quotation_only(self):
        original = self.by_id['MS-174']
        changes = [
            {'approval': {'approved': False, 'source': 'Synthetic', 'date': '2026-12-02'}},
            {'approval': {'approved': 'true', 'source': 'Synthetic', 'date': '2026-12-02'}},
            {'approval': {'approved': True, 'source': '', 'date': '2026-12-02'}},
            {'approval': {'approved': True, 'source': True, 'date': '2026-12-02'}},
            {'approval': {'approved': True, 'source': 'Synthetic', 'date': 'not-a-date'}},
            {'approval': {'approved': True, 'source': 'Synthetic', 'date': '2026-02-31'}},
            {'approval': {'approved': True, 'source': 'Synthetic', 'date': '2026-2-2'}},
            {'availability': 'Available in Stock'},
            {'availability': 'Available on Orders'},
            {'availability': 'Out of Stock'},
        ]
        design = next(d for d in self.designs if d['id'] == original['id'])
        for change in changes:
            with self.subTest(change=change):
                record = copy.deepcopy(original)
                record['shopEnquiry'].update(change)
                with self.assertRaises(AssertionError):
                    design_references([design], [record])
        for marker in (False, 'true', None):
            record = copy.deepcopy(original)
            record['shopEnquiry']['enabled'] = marker
            self.assertEqual(design_references([design], [record]), [])
        record = copy.deepcopy(original)
        record.pop('shopEnquiry')
        self.assertEqual(design_references([design], [record]), [])

    def test_held_unapproved_and_unclassified_images_cannot_be_projected(self):
        original = self.by_id['MS-174']
        design = next(d for d in self.designs if d['id'] == original['id'])
        for change in ({'published': False}, {'rightsStatus': 'restricted'}, {'rightsStatus': 'review_required'}, {'provenance': 'unverified'}, {'publicationBlockers': ['Unresolved permission']}):
            record = copy.deepcopy(original)
            record.update(change)
            with self.subTest(change=change), self.assertRaises(AssertionError):
                design_references([design], [record])
        # Normal loader withdrawal is authoritative even if an old approval remains.
        self.assertEqual(design_references([], [original]), [])
        # A reference in the raw source alone does not make it an eligible design.
        raw_only = copy.deepcopy(original)
        raw_only.update(id='MS-999', slug='raw-upload-only')
        self.assertEqual(design_references(self.designs, [raw_only]), [])

    def test_listing_categories_and_related_designs_use_shared_order(self):
        display = ordered(approved() + self.references)
        self.assertEqual([p['id'] for p in display[:len(IDS)]], IDS)
        for path in ('shop/index.html', 'shop/category/womens-suits/index.html'):
            source = self.generated[ROOT / path]
            # Category pages intentionally retain hidden other-category cards
            # for the existing client-side filter. Assert the visible result.
            tags=[tag for tag in re.findall(r'<a class="product-card[^>]+>',source)
                  if not re.search(r'\shidden(?:\s|=|>)',tag)]
            cards=[re.search(r'href="([^"]+)"',tag)[1] for tag in tags]
            expected=ordered([p for p in self.references if path=='shop/index.html' or p['category']=="Women's Suits"])
            self.assertEqual(cards[:len(expected)], [route(p) for p in expected])
            self.assertEqual(sum('data-reference-design-id=' in tag for tag in tags),len(expected))
            self.assertIn('content="noindex', source)
            self.assertEqual(json.loads(re.search(r'<script type="application/json" id="shopData">(.*?)</script>', source, re.S)[1]), {'products': []})
        self.assertEqual(self.generated[ROOT / 'shop/index.html'].count('data-product-card'), len(display))
        for p in self.references:
            source = self.generated[ROOT / route(p).strip('/') / 'index.html']
            self.assertIn('data-reference-availability>Available on Backorder', source)
            self.assertIn('data-reference-design-link href="' + p['designUrl'] + '"', source)
            self.assertIn('data-quotation-design="' + p['referenceDesignId'] + '"', source)
            self.assertIn('type="button"', source)
            self.assertIn('Request This Design', source)
            self.assertNotIn('data-enquiry-kind="tailoring-reference"', source)
            self.assertNotIn('data-shop-whatsapp-form', source)
            if p['provenance']=='made_by_mr_sewing':
                self.assertTrue('not for sale or ready-made stock' in source,'Completed customer garment is not stock or for sale')
                self.assertTrue('View Completed Project' in source,'Keep the source completed-project relationship')
            else:
                self.assertTrue('not ready-made stock' in source,'Design inspiration remains quotation-only')
            self.assertIn('object-fit:contain;background:#000', source)
            self.assertNotRegex(source, r'id="productSelection"|data-commerce-form|Product ID:|"@type"\s*:\s*"(?:Product|Offer)"')
            self.assertNotRegex(source, r'[\"\']shopEnquiry[\"\']\s*:', 'Approval metadata must not be in public catalogue JSON')
            self.assertNotIn('approvalSource', source)
            self.assertIn(category_route(p['category']), source)
            expected = [route(x) for x in display if x['category'] == p['category'] and x['id'] != p['id']][:4]
            self.assertEqual(re.findall(r'<a class="product-card[^>]+href="([^"]+)"', source), expected)

    def test_future_explicit_approved_design_projects_without_a_shop_copy(self):
        source = copy.deepcopy(self.by_id['MS-174'])
        source.update(id='MS-999', slug='synthetic-future-reference', name='Synthetic future reference',
                      published_at='2099-12-02T00:00:00Z', published_at_evidence='Synthetic fixture only')
        design = copy.deepcopy(next(d for d in self.designs if d['id'] == 'MS-174'))
        design.update(id=source['id'], slug=source['slug'], name=source['name'])
        ordinary_assignment = suit_references.assignment
        category = ordinary_assignment('MS-174')
        with patch('suit_references.assignment', side_effect=lambda ident: category if ident == source['id'] else ordinary_assignment(ident)):
            projected = design_references([design] + self.designs, [source] + self.records)
        self.assertEqual(projected[0]['id'], source['id'])
        # The Shop reads the matching authoritative source for date evidence;
        # this private fixture never changes the working catalogue or image files.
        with tempfile.TemporaryDirectory(prefix='shop-reference-source-') as folder:
            temp = Path(folder)
            (temp / '_data').mkdir()
            (temp / '_data/shop-products.json').write_bytes((ROOT / '_data/shop-products.json').read_bytes())
            (temp / '_data/collection-designs.json').write_text(json.dumps({'designs': [source] + self.records}))
            with patch('shop_catalog.ROOT', temp):
                combined = ordered(approved() + projected)
                self.assertEqual(combined[0]['id'], source['id'])
                source['description'] = 'Synthetic caption edit only'
                source['shopEnquiry']['approval']['date'] = '2030-01-01'
                (temp / '_data/collection-designs.json').write_text(json.dumps({'designs': [source] + self.records}))
                self.assertEqual([p['id'] for p in ordered(approved() + projected)], [p['id'] for p in combined])
                rendered = shop([], drafts=projected)
                self.assertIn(route(projected[0]), rendered)
                self.assertEqual(re.findall(r'<a class="product-card[^>]+href="([^"]+)"', rendered)[0], route(projected[0]))
        source['shopEnquiry']['enabled'] = False
        with patch('suit_references.assignment', side_effect=lambda ident: category if ident == source['id'] else ordinary_assignment(ident)):
            self.assertNotIn(source['id'], [p['id'] for p in design_references([design] + self.designs, [source] + self.records)])

    def test_merchandise_sources_and_api_catalogue_are_unchanged(self):
        for name in ('_data/shop-products.json', '_data/shop-public-enquiries.json', '_data/shop-release.json', 'functions/_lib/shop-runtime.js', 'functions/_lib/shop-handler.js', 'functions/api/shop-request.js'):
            self.assertEqual((ROOT / name).read_bytes(), subprocess.check_output(['git', 'show', BASELINE + ':' + name], cwd=ROOT), name)
        runtime = self.generated[ROOT / 'functions/_lib/shop-runtime.js']
        self.assertIn('export const products=[];', runtime)
        self.assertFalse(any(ident in runtime for ident in IDS))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ShopReferenceProjection)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    (OUT / 'results.json').write_text(json.dumps({'status': 'PASS' if result.wasSuccessful() else 'FAIL', 'tests': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors), 'approvedReferenceIds': IDS, 'legacyEnquiryCount': 26, 'publishedSaleProducts': 0, 'realRequestsOrMessages': False}, indent=2) + '\n')
    raise SystemExit(not result.wasSuccessful())
