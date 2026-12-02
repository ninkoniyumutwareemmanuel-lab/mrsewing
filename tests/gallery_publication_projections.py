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
            male: '2026-11-30T10:00:00+02:00',
            female: '2026-11-30T08:01:00Z',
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
                record.update(published_at='2026-11-30T23:00:00Z',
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
                project.update(published_at='2026-11-30T10:00:00Z',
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


if __name__ == '__main__':
    unittest.main()
