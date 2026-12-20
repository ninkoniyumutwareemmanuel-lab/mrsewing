#!/usr/bin/env python3
"""Phase One naming/navigation and source-backed FAQ expansion; no external calls."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import faq_help
from customer_information import expand
import site_shell

BASELINE = '5a65372c4fbe485fbf6ff35b1dbaba83f9ab4b28'


def before(name):
    return subprocess.check_output(['git', 'show', BASELINE + ':' + name], cwd=ROOT)


class PhaseOneNavigationFaq(unittest.TestCase):
    def test_original_question_records_and_topic_routes_are_preserved(self):
        original = json.loads(before('_data/customer-faqs.json'))
        actual, topics, questions, owners = faq_help.catalogue()
        self.assertEqual(len(topics), 21)
        self.assertEqual(len(owners), 156)
        from ia_scope_preservation import assert_faq_records_preserved, current_onsite_topic
        assert_faq_records_preserved(self, original, actual)
        actual_topics = {t['slug']: t for t in topics}
        for topic in original['topics']:
            topic = current_onsite_topic(topic)
            current = actual_topics[topic['slug']]
            for field in ('questions', 'related', 'destination', 'icon', 'keywords', 'description'):
                self.assertEqual(current[field], topic[field], (topic['slug'], field))
        self.assertEqual(actual['legacyFragments'], original['legacyFragments'])
        self.assertEqual(actual['synonyms'], original['synonyms'])

    def test_new_guidance_uses_existing_shared_policy_and_fabric_sources(self):
        actual, topics, questions, owners = faq_help.catalogue()
        additions = set(questions) - set(json.loads(before('_data/customer-faqs.json'))['questions'])
        self.assertEqual(len(additions), 25)
        expected_tokens = {'{{fabricClassElegra}}', '{{fabricClassClassification}}',
                           '{{fabricClassPatternedSpecial}}', '{{fabricClassPricing}}',
                           '{{fabricClassAvailability}}', '{{policyProgrammeLoyalty}}',
                           '{{policyProgrammeReferralCustomer}}', '{{policyProgrammeReferrerCommission}}',
                           '{{policyProgrammeDiscountCombination}}', '{{policyAllSuitBenefits}}',
                           '{{policyCleaningBenefits}}', '{{policyGiftBenefits}}', '{{policyParentChild}}'}
        joined = ' '.join(questions[ident]['answer'] for ident in additions)
        for token in expected_tokens:
            self.assertIn(token, joined)
        for ident in additions:
            record = questions[ident]
            self.assertEqual(record['approvalDate'], '2026-12-02')
            self.assertNotIn('{{', expand(record['answer']))
            self.assertNotIn('already in stock', expand(record['answer']).lower())
        for topic in topics:
            for group in topic.get('questionGroups', []):
                self.assertIn(group['question'], topic['questions'])

    def test_main_faq_visual_and_interaction_sources_remain_unchanged(self):
        for name in ('_templates/faq.html', '_templates/faq.css',
                     '_templates/faq-actions.js', '_templates/faq-help.js'):
            self.assertEqual((ROOT / name).read_bytes(), before(name), name)

    def test_principal_and_custom_guide_navigation_contracts(self):
        config = site_shell.configuration()
        self.assertEqual(config['serviceNavigation'], ['custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting'])
        self.assertEqual(config['guideNavigation'], ['measurements', 'fabrics', 'loyalty', 'referral'])
        header = site_shell.render('header')
        self.assertIn('Custom Guides', header)
        for route in ('/privacy-policy/', '/refund-policy/', '/about/', '/contact/', '/faq/'):
            self.assertIn('href="' + route + '"', header)
        self.assertNotIn('/terms-and-conditions/', header)
        self.assertIn('/services/mobile-fitting/', header)
        self.assertNotIn('/services/vip/', header)
        self.assertEqual(site_shell.destination('showroom')['label'], 'Outfits')
        self.assertEqual(site_shell.destination('showroom')['href'], '/collections/')

    def test_search_entries_remain_unique_and_source_expanded(self):
        _, topics, questions, owners = faq_help.catalogue()
        entries = faq_help.search_data()['entries']
        self.assertTrue(set(owners) <= {row['id'] for row in entries})
        self.assertEqual(len({row['url'] for row in entries}), len(entries))
        self.assertTrue(all('{{' not in row['answer'] for row in entries))
        self.assertTrue(any('Elegra' in row['answer'] for row in entries))
        self.assertTrue(any('Patterned' in row['answer'] for row in entries))


if __name__ == '__main__':
    unittest.main()
