#!/usr/bin/env python3
"""Newest-first covers and responsive delivery without publishing fixture media.

The approved source relationships below exist only in memory. Existing image
bytes exercise the formatter, not new garment, customer or publication claims.
"""
from contextlib import contextmanager
from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_collections
import build_commerce
import homepage_galleries
import public_enquiries


@contextmanager
def authority_fixtures(documents):
    original = Path.read_text
    mapping = {ROOT / '_data' / name: value for name, value in documents.items()}

    def read(path, *args, **kwargs):
        return json.dumps(mapping[path]) if path in mapping else original(path, *args, **kwargs)

    with patch.object(Path, 'read_text', read):
        yield


class Images(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.images = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self.images.append(dict(attrs))


class PhotoPublicationDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads((ROOT / '_data/collection-designs.json').read_text())['designs']
        cls.original = next(record for record in cls.records if record['id'] == 'MS-174')
        cls.design = next(record for record in build_collections.load()[0] if record['id'] == 'MS-174')
        cls.delivery = json.loads((ROOT / '_data/image-delivery.json').read_text())

    def angle_fixture(self):
        record = deepcopy(self.original)
        record['images'] = []
        for index, source in enumerate(['h1.jpeg', 'h2.jpeg', 'h3.jpeg']):
            image = self.delivery[source]
            record['images'].append(dict(src='/' + source, originalPath=source,
                width=image['width'], height=image['height'], position='center',
                fit='contain', alt='Isolated formatter angle ' + str(index + 1)))
        return record

    def test_newest_published_category_cover_uses_shared_date_order(self):
        products = []
        for category, suffix in [("Men's Suits", 'men'), ("Women's Suits", 'women')]:
            for age in ['old', 'new']:
                products.append(dict(id=age + '-' + suffix, category=category,
                    images=[dict(src='/' + age + '-' + suffix + '.webp',
                        alt=age + ' fixture', width=500, height=750)]))
        # Deliberately misleading names/edited dates do not change first publication.
        authority = []
        for product in products:
            old = product['id'].startswith('old-')
            authority.append(dict(id=product['id'],
                published_at='2026-01-01T10:00:00Z' if old else '2026-02-01T10:00:00Z',
                published_at_evidence='Isolated first-publication fixture',
                updated_at='2099-01-01T10:00:00Z' if old else '2026-02-01T10:00:00Z'))
        with authority_fixtures({'shop-products.json': {'products': authority}}), \
                patch('public_enquiries.approved', return_value=products), \
                patch('public_enquiries.design_references', return_value=[]), \
                patch('shop_release_hold.settings', return_value={'publicNavigation': True}):
            actual = Images(homepage_galleries.shop_category_section()).images
        self.assertEqual([image['src'] for image in actual], ['/new-men.webp', '/new-women.webp'])

    def test_shop_navigation_hold_still_hides_category_presentation(self):
        with patch('shop_release_hold.settings', return_value={'publicNavigation': False}), \
                patch('public_enquiries.approved', side_effect=AssertionError('Held catalogue must not load')):
            self.assertEqual(homepage_galleries.shop_category_section(), '')

    def test_published_canonical_reference_supplies_future_shop_category_cover(self):
        original = next(record for record in self.records if record['id'] == 'MS-177')
        with patch('shop_release_hold.settings', return_value={'publicNavigation': True}):
            images = Images(homepage_galleries.shop_category_section()).images
        self.assertEqual(images[0]['src'], original['images'][0]['src'])

    def test_every_angle_retains_original_and_authoritative_webp_candidates(self):
        record = self.angle_fixture()
        before = deepcopy(record)
        projected = public_enquiries.design_references([self.design], [record])
        self.assertEqual(len(projected), 1)
        product = projected[0]
        self.assertEqual(product['id'], record['id'])
        self.assertEqual(product['availability'], 'Available on Backorder')
        self.assertEqual(len(product['images']), 3)
        self.assertFalse({'priceRwf', 'stockQuantity', 'variations', 'sku'}.intersection(product))
        for original, image in zip(record['images'], product['images']):
            self.assertEqual({key: image[key] for key in original if key != 'originalPath'},
                             {key: value for key, value in original.items() if key != 'originalPath'})
            variant = self.delivery[original['originalPath']]['variants'][0]
            self.assertEqual(image['responsiveSources'], [
                {'src': '/' + variant['src'], 'width': variant['width']},
                {'src': original['src'], 'width': original['width']}])
        self.assertEqual(record, before, 'Rendering must not edit the authoritative record')

        card_images = Images(build_commerce.draft_card(product)).images
        self.assertEqual(len(card_images), 1)
        self.assertIn('/assets/images/h1-480.webp 480w', card_images[0]['srcset'])
        # Actual detail-page rendering retains all angles and responsive delivery.
        detail = build_commerce.draft_page(product, [product])
        all_detail_images = [image for image in Images(detail).images if image.get('class') == 'product-photo']
        # Finalization preserves native originals in noscript while scheduling
        # below-fold images. Those placeholders are not extra garment angles.
        scheduled = [image for image in all_detail_images if 'data-image-pending' in image]
        detail_images = [image for image in all_detail_images if 'data-image-pending' not in image]
        self.assertEqual(len(scheduled), 2)
        for image in scheduled:
            self.assertIn('.webp 480w', image['data-image-srcset'])
        self.assertEqual(len(detail_images), 3)
        for image, original in zip(detail_images, record['images']):
            self.assertEqual(image['src'], original['src'])
            self.assertEqual(image['alt'], original['alt'])
            self.assertEqual((int(image['width']), int(image['height'])),
                             (original['width'], original['height']))
            self.assertIn('sizes', image)
            self.assertIn('.webp 480w', image['srcset'])
            self.assertIn('object-fit:contain', image['style'])

    def test_missing_delivery_record_keeps_original_without_invented_candidates(self):
        with authority_fixtures({'image-delivery.json': {}}):
            image = public_enquiries.design_references([self.design], [self.original])[0]['images'][0]
        self.assertNotIn('responsiveSources', image)
        self.assertEqual(image['src'], self.original['images'][0]['src'])
        self.assertNotIn('srcset', Images(build_commerce.photo(image)).images[0])

    def test_invalid_or_missing_derivative_fails_closed(self):
        record = self.angle_fixture()
        for variant in [
            {'src': 'assets/images/not-published.webp', 'width': 480},
            {'src': '//outside.example/garment.webp', 'width': 480},
            {'src': 'assets/images/h1-480.webp', 'width': True},
            {'src': 'assets/images/h1-480.webp', 'width': 9000},
        ]:
            with self.subTest(variant=variant), authority_fixtures({'image-delivery.json': {
                    'h1.jpeg': {'variants': [variant]}}}):
                with self.assertRaises(AssertionError):
                    public_enquiries.design_references([self.design], [record])

    def test_delivery_metadata_never_grants_publication_or_stock(self):
        record = self.angle_fixture()
        record['shopEnquiry']['approval']['approved'] = False
        with self.assertRaisesRegex(AssertionError, 'approval required'):
            public_enquiries.design_references([self.design], [record])
        record = self.angle_fixture()
        record['shopEnquiry']['enabled'] = False
        self.assertEqual(public_enquiries.design_references([self.design], [record]), [])

    def test_completed_customer_project_is_one_eight_photo_quotation_reference(self):
        original = next(record for record in self.records if record['id'] == 'MS-177')
        product = next(record for record in public_enquiries.design_references() if record['id'] == 'MS-177')
        self.assertEqual(product['provenance'], 'made_by_mr_sewing')
        self.assertEqual(product['name'], 'Legacy Navy Graduation Suit')
        self.assertEqual(product['description'], original['description'])
        self.assertEqual(product['photographNote'], original['photographNote'])
        self.assertEqual(product['completedProjectUrl'], '/our-work/legacy-navy-graduation-suit/')
        self.assertEqual(product['availability'], 'Available on Backorder')
        self.assertEqual(len(product['images']), 8)
        self.assertEqual([image['src'] for image in product['images']],
                         [image['src'] for image in original['images']])
        self.assertTrue(all(image.get('responsiveSources') for image in product['images']))
        self.assertFalse({'sku', 'priceRwf', 'priceApproved', 'stockQuantity', 'variations'}.intersection(product))
        card = build_commerce.draft_card(product)
        self.assertIn('Made by Mr Sewing', card)
        self.assertNotIn('Design Inspiration', card)
        detail = build_commerce.draft_page(product, [product])
        self.assertIn('A verified completed Mr Sewing customer project', detail)
        self.assertIn('The original customer’s garment is not for sale or ready-made stock.', detail)
        self.assertIn(product['photographNote'], detail)
        self.assertIn('data-completed-project-link href="/our-work/legacy-navy-graduation-suit/"', detail)
        self.assertIn('data-quotation-design="MS-177"', detail)
        self.assertNotIn('not ready-made stock or a claim of previous Mr Sewing production', detail)
        images = [image for image in Images(detail).images
                  if image.get('class') == 'product-photo' and 'data-image-pending' not in image]
        self.assertEqual(len(images), 8)
        for image, source in zip(images, product['images']):
            self.assertEqual(image['src'], source['src'])
            self.assertEqual(image['alt'], source['alt'])
            self.assertIn('.webp ', image['srcset'])

    def test_womens_inspiration_references_keep_original_nonproduction_notice(self):
        references = {record['id']: record for record in public_enquiries.design_references()}
        for ident in ['MS-174', 'MS-175', 'MS-176']:
            with self.subTest(design=ident):
                product = references[ident]
                original = next(record for record in self.records if record['id'] == ident)
                self.assertEqual(product['provenance'], 'design_inspiration')
                self.assertEqual(product['name'], original['name'])
                self.assertEqual(product['description'], original['description'])
                self.assertNotIn('completedProjectUrl', product)
                self.assertIn('Design Inspiration', build_commerce.draft_card(product))
                detail = build_commerce.draft_page(product, [product])
                self.assertIn('This is not ready-made stock or a claim of previous Mr Sewing production.', detail)
                self.assertNotIn('A verified completed Mr Sewing customer project', detail)
                self.assertNotIn('data-completed-project-link', detail)


if __name__ == '__main__':
    unittest.main()
