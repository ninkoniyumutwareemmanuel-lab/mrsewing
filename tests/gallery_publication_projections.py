#!/usr/bin/env python3
"""Exercise one publication authority through every existing gallery projection.

Synthetic timestamps are supplied in memory only; approved records, images,
rights, categories and the actual on-disk publication chronology stay unchanged.
These tests cover the customer result, not a second ordering implementation.
"""
from contextlib import contextmanager
from copy import deepcopy
from html.parser import HTMLParser
import json
import re
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_collections
import build_journey
import homepage_galleries
import project_catalog
import suit_references
from media_sorting import newest_first


@contextmanager
def authority_fixture(filename, document):
    """Replace just one JSON read, never write synthetic metadata to the repo."""
    authority = ROOT / '_data' / filename
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path == authority:
            return json.dumps(document)
        return original(path, *args, **kwargs)

    with patch.object(Path, 'read_text', read):
        yield


class Cards(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article' and attrs.get('class') == 'show-card':
            self.ids.append(attrs['data-id'])
        if tag == 'article' and attrs.get('class') == 'p2-design-card':
            self.ids.append(attrs['data-design-id'])


class GalleryPublicationProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw_designs = json.loads((ROOT / '_data/collection-designs.json').read_text())
        cls.raw_projects = json.loads((ROOT / '_data/customer-projects.json').read_text())
        cls.designs = build_collections.load()[0]
        cls.established_ids = [d['id'] for d in cls.designs]
        cls.home_ids = {
            gender: list(dict.fromkeys(item['id'] for item in homepage_galleries.collection_items(gender)))
            for gender in ('men', 'women')
        }

    def test_one_publication_update_reaches_showroom_category_and_home(self):
        source = deepcopy(self.raw_designs)
        male, female = self.home_ids['men'][-1], self.home_ids['women'][-1]
        additions = {
            male: '2099-11-30T10:00:00+02:00',
            female: '2099-11-30T08:01:00Z',
        }
        for record in source['designs']:
            if record['id'] in additions:
                record.update(published_at=additions[record['id']],
                              published_at_evidence='Synthetic projection fixture only')
        with authority_fixture('collection-designs.json', source):
            ordered = build_collections.load()[0]
            ids = [d['id'] for d in ordered]
            self.assertEqual(ids[:2], [female, male])
            self.assertEqual(set(ids), set(self.established_ids))
            page = build_collections.render('collections.html', 'all', 'Showroom', ordered)
            self.assertEqual(Cards(page).ids, ids)
            for gender, ident in [('men', male), ('women', female)]:
                with self.subTest(gender=gender):
                    self.assertEqual(homepage_galleries.collection_items(gender)[0]['id'], ident)
                    category = suit_references.assignment(ident)
                    self.assertEqual(suit_references.references(category, ordered)[0]['id'], ident)
            self.assertEqual({d['id']: d['images'] for d in ordered},
                             {d['id']: d['images'] for d in self.designs})

    def test_missing_or_unproved_dates_preserve_the_established_sequence(self):
        source = deepcopy(self.raw_designs)
        for record in source['designs']:
            record['updated_at'] = '2026-12-01T12:00:00Z'
            if record['id'] == self.established_ids[-1]:
                record.update(published_at='2099-11-30T23:00:00Z',
                              published_at_evidence='')
        with authority_fixture('collection-designs.json', source):
            self.assertEqual([d['id'] for d in build_collections.load()[0]], self.established_ids)
            for gender in ('men', 'women'):
                actual = list(dict.fromkeys(item['id'] for item in homepage_galleries.collection_items(gender)))
                self.assertEqual(actual, self.home_ids[gender])

    def test_new_timestamp_does_not_publish_a_held_record(self):
        source = deepcopy(self.raw_designs)
        held = next(d for d in source['designs'] if not d['published'])
        held.update(published_at='2026-12-01T00:00:00Z',
                    published_at_evidence='Synthetic fixture; does not grant permission')
        with authority_fixture('collection-designs.json', source):
            self.assertNotIn(held['id'], [d['id'] for d in build_collections.load()[0]])
            for gender in ('men', 'women'):
                self.assertNotIn(held['id'], [item['id'] for item in homepage_galleries.collection_items(gender)])

    def test_project_publication_reaches_home_and_our_work_without_splitting_views(self):
        source = deepcopy(self.raw_projects)
        eligible = project_catalog.projects()
        newest = eligible[-1]['slug']
        for project in source['projects']:
            if project['slug'] == newest:
                project.update(published_at='2099-11-30T10:00:00Z',
                               published_at_evidence='Synthetic project fixture only')
        with authority_fixture('customer-projects.json', source):
            ordered = project_catalog.projects()
            self.assertEqual(ordered[0]['slug'], newest)
            self.assertEqual([p['slug'] for p in build_journey.projects()],
                             [p['slug'] for p in ordered])
            projected = homepage_galleries.project_items()
            self.assertEqual([(item['id'], item['photo']['src']) for item in projected],
                             [(project['slug'], image['src']) for project in ordered for image in project['images']])
            self.assertEqual({p['slug']: p['images'] for p in ordered},
                             {p['slug']: p['images'] for p in eligible})
            work = build_journey.work_page(ordered)
            self.assertLess(work.index('/our-work/' + newest + '/'),
                            work.index('/our-work/' + ordered[1]['slug'] + '/'))


    def test_both_universal_audience_landings_keep_all_authoritative_ordered_designs(self):
        from universal_quotation import catalogue
        model = catalogue()
        aliases = model['designAliases']
        self.assertEqual(aliases, {'MS-006': 'MS-005', 'MS-007': 'MS-005'})
        self.assertEqual(len(self.designs), len({d['id'] for d in self.designs}), 'Published raw identities remain unique')
        self.assertEqual(len(model['designs']), len(self.designs) - len(aliases), 'Verified angles are not separate quotable designs')
        by_id = {record['id']: record for record in model['designs']}
        for alias, canonical in aliases.items():
            raw = next(record for record in self.designs if record['id'] == alias)
            self.assertTrue({image['src'] for image in raw['images']} <=
                            {image['src'] for image in by_id[canonical]['images']},
                            'Each preserved source angle remains in the shared viewer')
        for gender in ('men', 'women'):
            with self.subTest(gender=gender):
                ordered = suit_references.audience_designs(gender, self.designs)
                ordered = [design for design in ordered if design['id'] not in aliases]
                html = suit_references.landing(gender, self.designs)
                self.assertEqual(Cards(html).ids, [design['id'] for design in ordered])
                self.assertLess(html.index('data-quotation-filter="all"'), html.index('class="p2-design-card"'))
                self.assertIn('only Add to My Quotation saves', html)
                for design in ordered:
                    self.assertIn('data-quotation-view="' + design['id'] + '"', html)
                    self.assertIn(design['images'][0]['src'], html)
                self.assertNotIn('Available in Stock', html)
                for category in suit_references.categories():
                    if category['gender'] == gender:
                        self.assertIn('data-quotation-filter="' + category['id'] + '"', html)

    def test_future_approved_catalogue_relationship_projects_without_page_lists(self):
        source = deepcopy(self.raw_designs)
        record = next(item for item in source['designs'] if item['id'] == 'MS-152')
        self.assertFalse(record['published'])
        category_id = 'men-double-breasted'
        record.update(published=True, metadataReviewStatus='approved', publicationBlockers=[],
                      categoryId=category_id, categoryPlacementEvidence='Synthetic approved placement fixture only',
                      published_at='2099-12-02T10:00:00Z',
                      published_at_evidence='Synthetic first-publication fixture only')
        with authority_fixture('collection-designs.json', source):
            ordered = build_collections.load()[0]
            self.assertEqual(ordered[0]['id'], record['id'])
            category = suit_references.assignment(record['id'])
            self.assertEqual(category['id'], category_id)
            self.assertEqual(suit_references.references(category, ordered)[0]['id'], record['id'])
            self.assertEqual(suit_references.audience_designs('men', ordered)[0]['id'], record['id'])
            self.assertEqual(homepage_galleries.collection_items('men')[0]['id'], record['id'])
            landing = suit_references.landing('men', ordered)
            self.assertEqual(Cards(landing).ids[0], record['id'])
            self.assertEqual(Cards(build_collections.render('collections.html', 'all', 'Showroom', ordered)).ids[0], record['id'])
            self.assertIn(build_collections.design_route(record), build_collections.render_design(ordered[0], ordered))
        # The existing category authority was never edited to create a page-specific list.
        original = json.loads((ROOT / '_data/suit-reference-categories.json').read_text())
        self.assertNotIn(record['id'], next(c for c in original['categories'] if c['id'] == category_id)['designIds'])


    def test_new_catalogue_publication_requires_verified_first_publication_chronology(self):
        invalid_dates = [
            {},
            {'published_at': '2099-12-02T10:00:00Z'},
            {'published_at': '2099-12-02T10:00:00Z', 'published_at_evidence': ''},
            {'published_at': '2026-12-02', 'published_at_evidence': 'Synthetic evidence'},
            {'mediaDateAdded': '2026-12-02', 'mediaDateBasis': 'verified-upload',
             'mediaDateEvidence': 'Upload alone does not establish new publication time'},
        ]
        for date_fields in invalid_dates:
            with self.subTest(date_fields=date_fields):
                source = deepcopy(self.raw_designs)
                record = next(item for item in source['designs'] if item['id'] == 'MS-152')
                record.update(published=True, metadataReviewStatus='approved', publicationBlockers=[],
                              categoryId='men-double-breasted',
                              categoryPlacementEvidence='Synthetic approved placement fixture only', **date_fields)
                with authority_fixture('collection-designs.json', source):
                    with self.assertRaisesRegex(AssertionError, 'verified first-publication timestamp'):
                        suit_references.categories()

    def test_new_publication_order_precedes_preview_limit_and_keeps_family_views(self):
        source = deepcopy(self.raw_designs)
        oldest = self.home_ids['men'][-1]
        for record in source['designs']:
            if record['id'] == oldest:
                record.update(published_at='2099-12-02T10:00:00Z',
                              published_at_evidence='Synthetic publication fixture only')
        with authority_fixture('collection-designs.json', source):
            ordered = build_collections.load()[0]
            self.assertEqual(suit_references.audience_designs('men', ordered)[0]['id'], oldest)
            section = suit_references.featured_mens_designs(ordered)
            self.assertEqual(re.findall(r'data-design-id="(MS-\d+)"', section)[0], oldest)
            self.assertEqual(len(re.findall(r'data-design-id="(MS-\d+)"', section)), 3)
            self.assertEqual({r['id']: r['images'] for r in ordered}, {r['id']: r['images'] for r in self.designs})

    def test_catalogue_placement_does_not_turn_proposals_or_held_uploads_into_publication(self):
        source = deepcopy(self.raw_designs)
        held = next(record for record in source['designs'] if record['id'] == 'MS-152')
        held.update(categoryId='men-double-breasted',
                    categoryPlacementEvidence='Synthetic held placement fixture only')
        with authority_fixture('collection-designs.json', source):
            self.assertIsNone(suit_references.assignment(held['id']))
            self.assertNotIn(held['id'], [r['id'] for r in build_collections.load()[0]])
        held.pop('categoryId');held.pop('categoryPlacementEvidence')
        held.update(proposedCategoryId='men-double-breasted', published=True,
                    metadataReviewStatus='approved', publicationBlockers=[])
        with authority_fixture('collection-designs.json', source):
            self.assertIsNone(suit_references.assignment(held['id']))
            with self.assertRaisesRegex(AssertionError, 'deliberate published category placement'):
                build_collections.load()

    def test_live_catalogue_placement_rejects_wrong_audience_unknown_conflicts_or_unreviewed_metadata(self):
        mutations = [
            {'categoryId': 'unregistered-category'},
            {'categoryId': 'men-single-breasted'},
            {'metadataReviewStatus': 'pending'},
            {'categoryPlacementEvidence': ''},
            {'rightsStatus': 'restricted'},
            {'publicationPermission': {'approved': False}},
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                source = deepcopy(self.raw_designs)
                record = next(r for r in source['designs'] if r['id'] == 'MS-174')
                record.update(mutation)
                with authority_fixture('collection-designs.json', source):
                    with self.assertRaises(AssertionError):suit_references.categories()


    def test_explicit_future_placement_reaches_home_without_reviving_legacy_exclusions(self):
        source = deepcopy(self.raw_designs)
        target = next(record for record in source['designs'] if record['id'] == 'MS-036')
        target.update(categoryId='men-kaunda',
                      categoryPlacementEvidence='Synthetic reviewed future placement fixture only',
                      metadataReviewStatus='approved', publicationBlockers=[])
        target['publicationPermission'] = {'approved': True, 'evidenceRef': 'Synthetic permission fixture only'}
        with authority_fixture('collection-designs.json', source):
            home = list(dict.fromkeys(row['id'] for row in homepage_galleries.collection_items('men')))
            self.assertIn('MS-036', home)
            self.assertNotIn('MS-035', home)
        self.assertNotIn('MS-036', self.home_ids['men'])

    def test_verified_ties_dates_and_edits_remain_stable_before_projection(self):
        fixtures = [
            {'id': 'b', 'published_at': '2099-12-02T10:00:00Z', 'published_at_evidence': 'Fixture'},
            {'id': 'a', 'published_at': '2099-12-02T12:00:00+02:00', 'published_at_evidence': 'Fixture'},
            {'id': 'unknown-first', 'updated_at': '2099-01-01T10:00:00Z'},
            {'id': 'unknown-second', 'published_at': '2099-01-01T10:00:00Z', 'published_at_evidence': ''},
        ]
        self.assertEqual([r['id'] for r in newest_first(fixtures)],
                         ['a', 'b', 'unknown-first', 'unknown-second'])


if __name__ == '__main__':
    unittest.main()
