#!/usr/bin/env python3
"""Protect commercial boundaries while adding textile education and pricing UI."""
from pathlib import Path
import json
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import fabric_classifications as fabrics
from service_pricing import pricing_model
from customer_information import expand
from customer_guides import request_fabrics


class FabricClassificationPricing(unittest.TestCase):
    def test_fibres_constructions_patterns_are_distinct_and_required_examples_exist(self):
        data = fabrics.catalogue()
        self.assertGreaterEqual(len(data['fibres']), 9)
        self.assertGreaterEqual(len(data['constructions']), 10)
        self.assertGreaterEqual(len(data['patterns']), 15)
        self.assertTrue({'wool', 'cashmere', 'polyester', 'cotton', 'linen', 'viscose-rayon', 'silk'} <= {x['id'] for x in data['fibres']})
        self.assertTrue({'poplin', 'oxford', 'twill', 'gabardine', 'crepe', 'satin', 'flannel', 'velvet', 'denim'} <= {x['id'] for x in data['constructions']})
        self.assertTrue({'pinstripe', 'chalk-stripe', 'windowpane', 'glen-check', 'prince-of-wales', 'gingham', 'plaid-tartan', 'houndstooth', 'herringbone', 'birdseye', 'jacquard', 'brocade', 'kitenge', 'floral', 'geometric'} <= {x['id'] for x in data['patterns']})

    def test_definitions_do_not_equate_solid_colour_with_plain_weave_or_tier(self):
        text = fabrics.public_summary('classification')
        self.assertIn('Solid colour does not necessarily mean plain weave', text)
        self.assertIn('separate from the existing Standard, Premium and Tier', text)
        self.assertIn('not a fibre', fabrics.public_summary('elegra'))
        self.assertIn('No price eligibility is inferred', fabrics.public_summary('pricing'))

    def test_evaluation_does_not_expand_existing_commercial_choices(self):
        for name in ('fabric-collections.json', 'fabric-reference-catalogue.json', 'fabric-colours.json'):
            old = subprocess.check_output(['git', 'show', '5a65372c:' + '_data/' + name], cwd=ROOT)
            self.assertEqual((ROOT / '_data' / name).read_bytes(), old)
        selected = request_fabrics()
        self.assertEqual(len(json.loads((ROOT / '_data/fabric-collections.json').read_text())['collections']), 7)
        for item in fabrics.catalogue()['fibres']:
            self.assertNotIn('evaluation-' + item['id'], selected)
        self.assertIn('not confirmed stock', fabrics.evaluation())

    def test_bounded_review_markup_is_script_free_and_source_derived(self):
        fragment = fabrics.information_fragment()
        self.assertEqual(fragment.count(fabrics.START), 1)
        self.assertEqual(fragment.count(fabrics.END), 1)
        self.assertNotIn('<script', fragment.lower())
        self.assertNotIn('<form', fragment.lower())
        self.assertNotIn('<header', fragment.lower())
        self.assertNotIn('<footer', fragment.lower())
        self.assertIn('id="elegra-fabrics"', fragment)
        self.assertIn('id="patterned-special-fabrics"', fragment)
        self.assertNotIn('_data/', fragment)

    def test_illustrations_remain_generic_not_supplier_or_composition_claims(self):
        for image in fabrics.catalogue()['illustrations']:
            self.assertIn('illustration', image['alt'])
            self.assertIn('not a verified supplier sample', image['caption'])
            self.assertEqual((image['width'], image['height']), (480, 320))
        self.assertNotIn('100%', fabrics.information_fragment())

    def test_unavailable_research_is_not_claimed_verified(self):
        external = [s for s in fabrics.catalogue()['sources'] if s.get('url')]
        self.assertTrue(external)
        self.assertTrue(all(s['verification'] == 'access-blocked' for s in external))
        for source in external:
            self.assertRegex(source['attemptedAt'], r'^\d{4}-\d{2}-\d{2}$')
            self.assertIn('not independently read', source['observation'])
        # Account/network verification belongs in the private evidence/data,
        # while the customer-facing evaluation retains material/stock caveats.
        self.assertNotIn('in this environment', fabrics.evaluation())
        self.assertNotIn('CONNECT403', fabrics.evaluation())
        self.assertIn('Suitability, composition, availability', fabrics.evaluation())

    def test_shared_faq_tokens_use_the_same_authority(self):
        for token, key in [('fabricClassElegra', 'elegra'), ('fabricClassPatternedSpecial', 'patterned-special'), ('fabricClassClassification', 'classification'), ('fabricClassPricing', 'pricing'), ('fabricClassAvailability', 'availability')]:
            self.assertEqual(expand('{{' + token + '}}'), fabrics.public_summary(key))

    def test_pricing_fails_closed_without_publishing_internal_rates(self):
        policy = json.loads((ROOT / '_data/public-content-policy.json').read_text())
        self.assertFalse(policy['servicePricesVisible'])
        for service in ('custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting', 'vip'):
            model = pricing_model(service)
            self.assertTrue(model['rows'])
            self.assertTrue(all(row['display'] == 'Request a Quotation' for row in model['rows']))
            self.assertFalse(re.search(r'\b[\d,]+\s*RWF\b', json.dumps(model)))
            self.assertFalse(model['numericServiceSchedulesVisible'])
        with self.assertRaises(ValueError):
            pricing_model('unapproved-service')


if __name__ == '__main__':
    unittest.main()
