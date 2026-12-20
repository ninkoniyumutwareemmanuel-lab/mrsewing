#!/usr/bin/env python3
"""CONTENT001–007: factual FAQ correction without new commercial arrangements."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import customer_policies
import faq_help

BASE = '6936bbad5dd8275cb19ee42154b3dc3e80c7d806'


class ContentAuthorityCorrectionTests(unittest.TestCase):
    def test_historical_corrections_and_original_commercial_answers_are_preserved(self):
        old = json.loads(subprocess.check_output(['git', 'show', BASE + ':_data/customer-faqs.json'], cwd=ROOT))
        actual = json.loads((ROOT / '_data/customer-faqs.json').read_text())
        expected = copy.deepcopy(old)
        topic = next(t for t in expected['topics'] if t['slug'] == 'prices-packages-payments')
        topic['description'] = actual_topic = next(t for t in actual['topics'] if t['slug'] == topic['slug'])['description']
        for key in ['tailoring-next', 'cotton-prices']:
            expected['questions'][key]['answer'] = actual['questions'][key]['answer']
        # Phase One adds explicitly approved topic navigation and new derived
        # guidance without changing any existing commercial answer record.
        renamed = {'mobile-fitting':'On-site Service','alterations':'Alterations & Repairs',
                   'garment-care':'Garment Care','collections-designs':'Suits & Design References',
                   'express-tailoring':'Standard & Express',
                   'prices-packages-payments':'Pricing, Advances & Payment Arrangements',
                   'production-delivery':'Completion, Shipping & Delivery',
                   'privacy-photographs':'Privacy Policy & Customer Photographs'}
        for item in expected['topics']:
            if item['slug'] in renamed:item['title']=renamed[item['slug']]
        original_slugs={item['slug'] for item in expected['topics']}
        historical=copy.deepcopy(actual)
        historical['topics']=[item for item in historical['topics'] if item['slug'] in original_slugs]
        for item in historical['topics']:item.pop('questionGroups',None)
        historical['questions']={key:actual['questions'][key] for key in old['questions']}
        from ia_scope_preservation import assert_faq_records_preserved, current_onsite_topic, ONSITE_FAQ_REVISED
        # Compare the already approved CONTENT correction projection: the two
        # explicit historical Cotton-wording corrections above are retained.
        assert_faq_records_preserved(self, expected, actual)
        expected['topics'] = [current_onsite_topic(item) for item in expected['topics']]
        for ident in ONSITE_FAQ_REVISED:
            expected['questions'][ident] = actual['questions'][ident]
        self.assertEqual(historical, expected, 'Only latest approved On-site records may supersede historical answers')
        self.assertNotIn('Cotton base prices', actual_topic)
        self.assertNotIn('Cotton prices', actual['questions']['tailoring-next']['answer'])
        self.assertNotIn('fabric tiers and photographs', actual['questions']['cotton-prices']['answer'])
        self.assertIn('{{policySuitPrices}}', actual['questions']['cotton-prices']['answer'])

    def test_changed_copy_reaches_topic_metadata_schema_and_search(self):
        _, topics, questions, owners = faq_help.catalogue()
        topic = next(t for t in topics if t['slug'] == 'prices-packages-payments')
        output = faq_help.outputs()[ROOT / 'faq/prices-packages-payments/index.html']
        self.assertIn(topic['description'], output)
        self.assertIn('fabric collections, materials, patterns and colours', output)
        search = {e['id']: e for e in faq_help.search_data()['entries']}
        for key in ['tailoring-next', 'cotton-prices']:
            self.assertEqual(search[key]['url'], '/faq/' + owners[key] + '/#' + key)
            self.assertNotIn('Cotton prices', search[key]['answer'])
            self.assertNotIn('fabric tiers and photographs', search[key]['answer'])
        self.assertIn('href="/guides/fabrics/"', questions['cotton-prices']['answer'])

    def test_benefits_still_propagate_from_shared_authority(self):
        fixture = customer_policies.facts()
        keys = ['policyCleaningBenefits', 'policyGiftBenefits', 'policyAllSuitBenefits']
        for key in keys:
            fixture['texts'][key] = 'Private authoritative propagation fixture ' + key + '.'
        with patch('customer_policies.facts', return_value=fixture):
            output = ''.join(faq_help.outputs().values())
            search = json.dumps(faq_help.search_data())
        for key in keys:
            self.assertIn(fixture['texts'][key], output)
            self.assertIn(fixture['texts'][key], search)

    def test_no_new_numerical_policy_or_fabric_tier_mapping(self):
        for name in ['suit-package-prices', 'tuxedo-package-prices',
                     'customer-information', 'fabric-collections', 'content-offers']:
            path = '_data/' + name + '.json'
            baseline = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
            self.assertEqual((ROOT / path).read_bytes(), baseline, path)
        for path in ['scripts/suit_pricing.py']:
            self.assertEqual((ROOT / path).read_bytes(), subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT))
        # CONTENT004–007 centralizes existing programme prose without changing
        # its financial meaning or effective Terms. Preserve every old fact;
        # compare the shared release projection to the exact baseline as well.
        sys.path.insert(0, str(ROOT / 'tests'))
        from tracking_scope_preservation import assert_tracking_authorities_preserved
        assert_tracking_authorities_preserved(self)


if __name__ == '__main__':
    unittest.main()
