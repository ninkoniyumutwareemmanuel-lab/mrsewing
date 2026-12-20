"""Service-specific coverage and shared-source contracts for the approved IA.

No providers, browser transports or customer records are accessed here.
"""
import copy
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from customer_policies import facts
from customer_site import hero, service_map
import custom_tailoring_landing as custom
import service_homepages as suits
import service_information as information
import service_landings as landings
from public_content import public_texts


class Structure(HTMLParser):
    def __init__(self, markup):
        super().__init__(); self.nodes = []; self.feed(markup)
    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class ServiceInformationCoverage(unittest.TestCase):
    def test_independent_fabric_and_design_combinations_are_complete(self):
        markup = custom.render(service_map()['custom-tailoring'], hero)
        combinations = [attrs['data-tailoring-combination'] for _, attrs in Structure(markup).nodes if 'data-tailoring-combination' in attrs]
        self.assertEqual(set(combinations), {
            'company-fabric-website-design', 'company-fabric-customer-design',
            'customer-fabric-website-design', 'customer-fabric-customer-design'})
        self.assertEqual(len(combinations), 4)
        for phrase in ['Fabric supplied by Mr Sewing', 'Your own fabric', 'Choose an available design', 'Your own design or professional guidance']:
            self.assertIn(phrase, unescape(markup))
        self.assertIn('suitability, quantity, condition', unescape(markup))
        self.assertIn('cut, make and trim (CMT)', markup)
        self.assertIn('/services/custom-tailoring/special-order/', markup)
        self.assertNotIn('type="file"', markup)

    def test_custom_order_process_reaches_completion_and_handover(self):
        data = custom.content_data()
        self.assertEqual(len(data['process']['steps']), 6)
        process = ' '.join(item['description'] for item in data['process']['steps'])
        for phrase in ['design', 'fabric', 'quotation', 'measurements', 'fittings', 'production-start notice', 'payment verification', 'collect', 'delivery']:
            self.assertIn(phrase, process)
        markup = custom.render(service_map()['custom-tailoring'], hero)
        for key in ['standardTurnaround', 'expressTurnaround']:
            self.assertIn(facts()['services']['custom-tailoring'][key], unescape(markup))
        self.assertIn('href="/payments/#advance"', markup)
        self.assertIn('below 70%', unescape(markup))
        self.assertIn('three calendar days of the initial payment', unescape(markup))
        self.assertIn('Express is excluded', markup)

    def test_all_suit_entry_points_reuse_one_order_information_source(self):
        for audience in [None, 'men', 'women']:
            with self.subTest(audience=audience):
                markup = suits.suit_order_information(audience)
                self.assertEqual(markup.count('data-suit-information='), 1)
                for ident in ['suit-design-options', 'suit-fabrics', 'suit-measurements', 'suit-pricing', 'suit-order-process', 'suit-production', 'suit-payment']:
                    self.assertIn('id="' + ident + '"', markup)
                for phrase in ['your own photograph or sketch', 'fabric you supply', 'quantity, condition', 'fittings', 'before final cleaning and release', 'official production-start notice']:
                    self.assertIn(phrase, unescape(markup))
                for key in ['standardTurnaround', 'expressTurnaround']:
                    self.assertIn(facts()['services']['custom-tailoring'][key], unescape(markup))
                self.assertIn('href="/request/custom-tailoring/?suit=1"', markup)
                self.assertIn('href="/payments/#advance"', markup)
        with self.assertRaises(ValueError):
            suits.suit_order_information('unapproved-category')

    def test_each_service_keeps_its_scope_and_one_prominent_shared_component(self):
        pages = {'custom-tailoring': custom.render(service_map()['custom-tailoring'], hero), 'suits': suits.suits_content()}
        for ident in landings.configuration():
            pages[ident] = landings.content(service_map()[ident], hero, suits.page_link)
        for ident, markup in pages.items():
            with self.subTest(service=ident):
                self.assertEqual(markup.count('data-service-experience="' + ident + '"'), 1)
                self.assertIn('Everything you need to know before ordering.', markup)
                self.assertEqual(len(re.findall(r'<h1\b', markup)), 1)
                self.assertLess(markup.index('class="service-hero-actions"'), markup.index('class="mr-service-tools"'))
                self.assertEqual(markup.count('id="mrServiceInformation"'), 1)
                self.assertIn('data-service-information-open', markup)
                self.assertIn('data-service-info-back', markup)
                self.assertIn('data-service-info-close', markup)
                self.assertIn('data-service-info-content', markup)
                self.assertIn('data-service-topic="payments"', markup)
                if ident in {'custom-tailoring', 'alterations', 'garment-care'}:
                    self.assertEqual(markup.count('class="mr-service-contact-bar"'), 1)
                    self.assertEqual(markup.count('data-service-panel-contact'), 1)
                else:
                    self.assertIn('class="service-information-main"', markup)
                self.assertNotIn('class="service-option"', markup)
                self.assertIn('Request a Quotation', markup)
                self.assertNotIn('type="file"', markup)
                from ia_scope_preservation import assert_approved_onsite_tariffs_only
                assert_approved_onsite_tariffs_only(self, markup)

    def test_alterations_and_care_have_receipt_assessment_work_and_handover(self):
        for ident in ['alterations', 'garment-care']:
            with self.subTest(service=ident):
                markup = landings.content(service_map()[ident], hero, suits.page_link)
                for section in ['service-garment-receipt', 'service-assessment', 'service-requirements', 'service-quotation', 'service-info-timing', 'service-process', 'service-handover']:
                    self.assertIn('id="' + section + '"', markup)
                for phrase in ['workplace', 'arranged collection', 'assessment', 'itemized quotation', 'before release']:
                    self.assertIn(phrase, unescape(markup))
                self.assertIn('/request/' + ident + '/?combined=1', markup)
                self.assertIn('no automatic combined-service discount', markup)
                self.assertIn('not charged twice', markup)
                timing = public_texts(facts()['texts'])[facts()['services'][ident]['timingTextKey']]
                self.assertIn(timing, unescape(markup))

    def test_onsite_scope_and_rates_propagate_from_one_current_authority(self):
        from universal_quotation import configuration
        from phase_two_pages import render_onsite
        from service_experience import onsite_information, topic_content
        source = copy.deepcopy(configuration())
        source['onsite']['activities'][0]['name'] = 'Private authoritative activity fixture'
        source['onsite']['rates']['kigali'][0] = 123456
        before = copy.deepcopy(source)
        with patch('universal_quotation.configuration', return_value=source):
            projections = (render_onsite(), onsite_information(), topic_content('onsite'))
        for markup in projections:
            self.assertIn('Private authoritative activity fixture', markup)
            self.assertIn('123,456 RWF', markup)
            self.assertIn('100% of the agreed appointment fee', markup)
            self.assertIn('verified paid', markup)
            self.assertIn('payment claim or screenshot does not establish eligibility', markup)
            self.assertIn('remain under review and are not automatically applied', markup)
            self.assertNotRegex(markup, r'(?<![\d,])(?:35,000|50,000)(?![\d,])|up to five people and three hours')
        self.assertEqual(source, before, 'Rendering must not mutate the authority')
        vip = landings.content(service_map()['vip'], hero, suits.page_link)
        self.assertIn('individually', vip)
        self.assertIn('id="service-info-timing"', vip)
        self.assertNotIn('Standard estimate:', vip)
        self.assertNotIn('VIP Subscription', vip)

    def test_authorities_backend_and_tracking_are_unchanged(self):
        baseline = '732907ff5bd15429855ec7a55bc1922012928efa'
        from tracking_scope_preservation import assert_universal_measurement_extension, restore_approved_meta_coverage
        assert_universal_measurement_extension(self)
        for path in ['_data/customer-policy-facts.json', '_data/suit-package-prices.json', '_data/tuxedo-package-prices.json', '_data/customer-request-backend.json', '_data/policy-documents.json', '_data/advertising-measurement.json', '_data/meta-pixel.json', '_templates/meta-event-adapter.js']:
            with self.subTest(path=path):
                original = subprocess.check_output(['git', 'show', baseline + ':' + path], cwd=ROOT)
                current = (ROOT / path).read_bytes()
                if path == '_templates/meta-event-adapter.js':
                    current = restore_approved_meta_coverage(self, current.decode()).encode()
                self.assertEqual(current, original)


if __name__ == '__main__':
    unittest.main()
