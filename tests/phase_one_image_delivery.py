#!/usr/bin/env python3
"""Four scoped responsive photographs: bytes, rights authority and loading guards."""
from pathlib import Path
import copy
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import phase_one_image_delivery as delivery
import customer_site
import phase_one_presentation

BASELINE = 'feb0e4cbfa151f2838fab657f755d783b7185cbb'

def approved_later_photos():
    """Later publication authority is explicit; preserve the original P1 scope."""
    from media_sorting import verified_publication
    records=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']
    return {image['originalPath'] for record in records
            if record.get('published') is True and record.get('rightsStatus')=='approved'
            and record.get('publicationPermission',{}).get('approved') is True
            and record.get('publicationPermission',{}).get('evidenceRef')
            and record.get('metadataReviewStatus')=='approved' and not record.get('publicationBlockers')
            and verified_publication(record) is not None for image in record['images']}


def before(name):
    return subprocess.check_output(['git', 'show', BASELINE + ':' + name], cwd=ROOT)


class PhaseOneImageDelivery(unittest.TestCase):
    def test_only_four_new_delivery_records_and_historical_records_unchanged(self):
        old = json.loads(before('_data/image-delivery.json'))
        current = json.loads((ROOT / '_data/image-delivery.json').read_text())
        expected = set(delivery.approved_sources())
        self.assertEqual(len(expected), 4)
        later=(set(current)-set(old))-expected
        self.assertTrue(later <= approved_later_photos(),'Unknown new delivery source is not approved publication')
        self.assertEqual(set(current) - set(old), expected | later)
        for name, record in old.items():
            self.assertEqual(current[name], record, name)
        for authority in ['_data/service-hero-images.json', '_data/phase-one-presentation.json']:
            self.assertEqual((ROOT / authority).read_bytes(), before(authority))

    def test_originals_and_committed_derivatives_have_verified_bytes_and_aspect_ratio(self):
        for name, source in delivery.approved_sources().items():
            self.assertEqual((ROOT / name).read_bytes(), before(name), name)
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), source['sha256'])
            record = delivery.verified_entry(name)
            self.assertTrue(all(row['width'] < source['width'] for row in record['variants']))
            self.assertTrue(all(row['bytes'] < record['originalBytes'] for row in record['variants']))
            self.assertEqual([row['width'] for row in record['variants']], [width for width in delivery.WIDTHS if width < source['width']])

    def test_standard_library_only_check_has_no_pillow_dependency(self):
        result = subprocess.run([sys.executable, '-S', str(ROOT / 'scripts/phase_one_image_delivery.py'), '--check'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('no Pillow required', result.stdout)

    def test_supporting_inventories_preserve_original_records_and_do_not_publish_merchandise(self):
        expected = {row['src'] for name in delivery.approved_sources() for row in delivery.verified_entry(name)['variants']}
        collection_name = '_data/collection-image-inventory.json'
        old = json.loads(before(collection_name))
        actual = json.loads((ROOT / collection_name).read_text())
        self.assertEqual(actual['images'][:len(old['images'])], old['images'])
        added = actual['images'][len(old['images']):]
        # The 4 December owner instruction adds original explanatory artwork.
        # Keep the exact four-photo derivative scope, and account for every
        # extra SVG through the two explicit noncommercial illustration sources.
        from catalogue_review_fixtures import assets as review_assets
        from service_catalogue import illustration_assets
        review_paths = {str(path.relative_to(ROOT)) for path in review_assets()}
        service_paths = {str(path.relative_to(ROOT)) for path in illustration_assets()}
        self.assertEqual(len(review_paths), 29)
        self.assertEqual(len(service_paths), 12)
        # The final readiness instruction additionally permits appropriate
        # responsive delivery of the existing r7 photograph, not a new design.
        from extend_responsive_delivery import check as extension_check
        extension_check()
        media = json.loads((ROOT / '_data/homepage-media.json').read_text())['r7.jpeg']
        extension = next(row['src'] for row in media['variants'] if row['width'] == 768)
        manifest=json.loads((ROOT/'_data/image-delivery.json').read_text())
        later_originals=approved_later_photos()-set(json.loads(before('_data/image-delivery.json')))-set(delivery.approved_sources())
        later_paths=later_originals|{v['src'] for name in later_originals for v in manifest.get(name,{}).get('variants',[])}
        self.assertEqual({row['originalImagePath'] for row in added}, expected | review_paths | service_paths | {extension} | later_paths)
        self.assertTrue(all(row['designId'] is None and row['galleryLocation'] is None for row in added if row['originalImagePath'] != extension and row['originalImagePath'] not in later_paths))
        for row in added:
            name = row['originalImagePath']
            if name == extension:
                parent_path = next(row['src'] for row in media['variants'] if row['width'] == 960)
                parent = next(row for row in old['images'] if row['originalImagePath'] == parent_path)
                self.assertEqual({key: value for key, value in row.items() if key != 'originalImagePath'}, {key: value for key, value in parent.items() if key != 'originalImagePath'})
            elif name in later_paths:
                approved_ids={record['id'] for record in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs'] if record.get('published') and any(i['originalPath'] in later_originals for i in record['images'])}
                self.assertIn(row['designId'],approved_ids)
                self.assertEqual(row['rightsStatus'],'approved')
                self.assertIn(row['provenance'],('made_by_mr_sewing','design_inspiration'))
            elif name in expected:
                self.assertEqual(row['provenance'], 'not_a_design_record')
            elif name in review_paths:
                self.assertEqual(row['provenance'], 'original_staging_review_illustration')
                self.assertEqual(row['rightsStatus'], 'original_authorized_staging_illustration')
                self.assertTrue(row['reviewOnly'])
                self.assertIn('not a photograph, commercial design, stock or confirmed capability', row['excludedReason'])
            else:
                self.assertEqual(row['provenance'], 'original_staging_service_illustration')
                self.assertEqual(row['rightsStatus'], 'owner_authorized_original_staging_illustration')
                self.assertIn('not a garment design, completed customer work or merchandise', row['excludedReason'])
            self.assertFalse(row['missing'])
        for path, content in {**review_assets(), **illustration_assets()}.items():
            self.assertEqual(path.read_text(), content)
        shop_name = '_data/shop-image-inventory.json'
        old = json.loads(before(shop_name))
        actual = json.loads((ROOT / shop_name).read_text())
        self.assertEqual(actual['images'][:len(old['images'])], old['images'])
        added = actual['images'][len(old['images']):]
        self.assertEqual({row['path'].lstrip('/') for row in added}, expected)
        self.assertTrue(all(not row['publishedShopIds'] and not row['matchedShopIds'] and not row['existingSuitReferenceIds'] for row in added))
        self.assertEqual(actual['totals']['publishedShopProducts'], old['totals']['publishedShopProducts'])
        self.assertEqual(actual['totals']['candidateImages'], old['totals']['candidateImages'])

    def test_hero_original_alt_dimensions_and_initial_priority_are_preserved(self):
        for service in delivery.PRINCIPAL:
            hero = customer_site.hero(service)
            tag = re.search(r'<div class="service-hero-photo">(<img[^>]+>)', hero).group(1)
            source = json.loads((ROOT / '_data/service-hero-images.json').read_text())['images'][service]
            self.assertIn('src="' + source['src'] + '"', tag)
            for field in ['alt', 'width', 'height']:
                from html import escape
                self.assertIn(field + '="' + escape(str(source[field]), quote=True) + '"', tag)
            self.assertIn('srcset="', tag)
            self.assertIn('sizes="(min-width: 1000px) 45vw, 100vw"', tag)
            self.assertIn('loading="eager" fetchpriority="high"', tag)
        self.assertNotIn('srcset=', re.search(r'<div class="service-hero-photo">(<img[^>]+>)', customer_site.hero('vip')).group(1))

    def test_card_delivery_keeps_loading_layout_and_gallery_priority(self):
        clothing = phase_one_presentation.clothing_cards()
        shirt = re.search(r'data-clothing-card="shirts"[\s\S]*?(<img[^>]+>)', clothing).group(1)
        self.assertIn('src="/classic-white-fitted-formal-dress-shirt.webp"', shirt)
        self.assertIn('srcset="', shirt)
        self.assertIn('loading="lazy"', shirt)
        self.assertIn('sizes="(min-width: 1000px) 280px, (min-width: 600px) 45vw, 46vw"', shirt)
        cards = phase_one_presentation.service_cards()
        self.assertEqual(cards.count('srcset="'), 3)
        self.assertEqual(cards.count('loading="lazy"'), 4)
        gallery = phase_one_presentation.latest_designs()
        # This preview follows the hero and clothing cards, at y=2501 in the
        # measured mobile view. It must not compete with the actual hero.
        self.assertEqual(gallery.count('loading="eager"'), 0)
        self.assertEqual(gallery.count('loading="lazy"'), 12)
        self.assertNotIn('fetchpriority="high"', gallery)

    def test_tampered_hash_missing_width_and_original_change_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ['_data/service-hero-images.json', '_data/phase-one-presentation.json', '_data/image-delivery.json']:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, target)
            for name in delivery.approved_sources():
                shutil.copy2(ROOT / name, root / name)
                record = delivery.verified_entry(name)
                for row in record['variants']:
                    target = root / row['src']
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / row['src'], target)
            manifest_path = root / '_data/image-delivery.json'
            original = json.loads(manifest_path.read_text())
            name = next(iter(delivery.approved_sources()))
            for edit in [lambda record: record['variants'][0].update(sha256='0' * 64),
                         lambda record: record['variants'].pop(),
                         lambda record: record.update(sourceSha256='0' * 64)]:
                altered = copy.deepcopy(original)
                edit(altered[name])
                manifest_path.write_text(json.dumps(altered))
                with self.assertRaises(ValueError):
                    delivery.verified_entry(name, root)
            manifest_path.write_text(json.dumps(original))
            (root / name).write_bytes(b'changed synthetic original')
            with self.assertRaises(ValueError):
                delivery.verified_entry(name, root)


if __name__ == '__main__':
    unittest.main()
