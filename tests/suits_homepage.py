"""I01 ownership, purposeful publication, central rules and preserved authorities."""
import copy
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
import service_homepages as pages
import service_information as information
from customer_site import frame
from customer_policies import facts
from site_seo import finalize


class Elements(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.nodes = []; self.feed(source)
    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class SuitHomepageTests(unittest.TestCase):
    def test_information_hub_has_one_hero_no_gallery_and_direct_enquiry(self):
        markup = pages.suits_content()
        self.assertEqual(len(re.findall(r'<h1\b', markup)), 1)
        self.assertIn('Suits in Kigali, Rwanda', markup)
        self.assertEqual(len(re.findall(r'<img\b', markup)), 1)
        self.assertNotIn('show-card', markup)
        self.assertNotIn('Continue to Our Approved Designs', markup)
        for value in ['/mensuits/', '/womensuits/', '/request/custom-tailoring/?suit=1']:
            self.assertIn('href="' + value + '"', markup)
        for anchor in ['suit-tailoring', 'suit-types', 'suit-pricing', 'suit-fabrics', 'suit-measurements', 'suit-production', 'suit-payment', 'service-options-suits', 'suit-categories', 'suit-related-services', 'suit-faqs', 'suit-enquiry']:
            self.assertIn('id="' + anchor + '"', markup)
        self.assertNotRegex(markup, r'\b[\d,]+\s+RWF\b')
        self.assertNotIn('type="file"', markup)

    def test_scoped_preparation_rules_keep_authoritative_sources(self):
        data = facts()
        for key in ['policyOwnFabric', 'policyMeasurementAppointments', 'policyOnlineMeasurements']:
            fixture = copy.deepcopy(data); fixture['texts'][key] = 'Changed authoritative ' + key
            with patch('customer_policies.facts', return_value=fixture):
                markup = pages.suits_content()
            self.assertIn('Changed authoritative ' + key, markup)

    def test_universal_rules_propagate_to_dedicated_sources_and_suits_link(self):
        data = facts()
        destinations = {
            'policyAllSuitBenefits': '/benefits/',
            'policyDomesticPayment': '/payments/', 'policyInternationalPayment': '/payments/',
            'policyExpressAdvance': '/payments/', 'policyFlexibleAdvance': '/payments/',
            'policyOverdueAdvance': '/payments/'
        }
        for key, route in destinations.items():
            with self.subTest(key=key):
                fixture = copy.deepcopy(data)
                marker = 'Changed authoritative ' + key
                fixture['texts'][key] = marker
                with patch('customer_policies.facts', return_value=fixture), patch.object(information, 'facts', return_value=fixture), patch.object(pages, 'faq_section', return_value=''):
                    markup = pages.suits_content()
                    dedicated = information.render_destination(route)
                    directory = information.render_hub()
                self.assertIn(marker, dedicated)
                self.assertNotIn(marker, markup)
                self.assertNotIn(marker, directory)
        markup = pages.suits_content()
        for topic in ['express', 'on-site', 'delivery', 'payments', 'benefits']:
            with self.subTest(topic=topic):
                self.assertIn('href="' + information.destination(topic) + '"', markup)
        self.assertEqual(markup.count('data-service-experience="suits"'), 1)
        self.assertEqual(markup.count('id="mrServiceInformation"'), 1)
        self.assertIn('data-service-topic="payments"', markup)

    def test_payment_and_production_essentials_follow_authoritative_values(self):
        fixture = copy.deepcopy(facts())
        fixture['services']['custom-tailoring']['standardTurnaround'] = 'Fixture standard estimate'
        fixture['services']['custom-tailoring']['expressTurnaround'] = 'Fixture express estimate'
        fixture['payments']['domesticCustomAdvancePercent'] = 71
        fixture['payments']['domesticCustomBalancePercent'] = 29
        fixture['payments']['internationalCustomAdvancePercent'] = 99
        with patch('customer_policies.facts', return_value=fixture):
            markup = pages.suits_content()
        for value in ['Fixture standard estimate', 'Fixture express estimate', '71% advance', '29% at completion', 'International custom orders require 99% before production', 'official production-start notice']:
            self.assertIn(value, markup)
        self.assertIn('before final cleaning and release', markup)

    def test_empty_unpublished_categories_cannot_create_cards(self):
        with patch('clothing_categories.active', return_value=[]):
            markup = pages.suits_content()
        self.assertNotIn('id="suit-categories"', markup)
        self.assertIn('/request/custom-tailoring/?suit=1', markup)

    def test_current_faq_answers_not_a_separate_copy(self):
        original = Path.read_text
        def fixture(path, *args, **kwargs):
            content = original(path, *args, **kwargs)
            if path == ROOT / '_data/customer-faqs.json':
                data = json.loads(content)
                data['questions']['own-fabric']['answer'] = 'Fixture <strong>central answer</strong> &amp; safe.'
                return json.dumps(data)
            return content
        with patch.object(Path, 'read_text', fixture):
            markup = pages.faq_section(['own-fabric'], 'FAQ fixture', 'fixture-faq')
        self.assertIn('central answer', markup)
        self.assertIn('&amp; safe.', markup)
        self.assertNotIn('<strong>', markup)

    def test_generated_url_seo_and_sitemap_are_independent(self):
        markup = (ROOT / 'suits/index.html').read_text()
        self.assertIn('href="https://mrsewingfashion.com/suits/"', markup)
        self.assertIn('name="robots" content="index, follow"', markup)
        self.assertNotIn('data-publication-hold', markup)
        self.assertNotIn('data-legacy-canonical-redirect', markup)
        self.assertIn('<loc>https://mrsewingfashion.com/suits/</loc>', (ROOT / 'sitemap.xml').read_text())
        self.assertIn('/suits.html /suits/ 301', (ROOT / '_redirects').read_text())
        seo = json.loads((ROOT / '_data/public-page-seo.json').read_text())['/suits/']
        self.assertIn('<title>' + seo['title'] + '</title>', markup)
        graph = [json.loads(s) for s in re.findall(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', markup, re.S)]
        nodes = [n for g in graph for n in g.get('@graph', [g])]
        self.assertTrue(any(n.get('name') == seo['title'] and n.get('url') == 'https://mrsewingfashion.com/suits/' for n in nodes))
        self.assertTrue(any(n.get('@type') == 'Service' and n.get('name') == 'Suit Tailoring' for n in nodes))
        self.assertIn('property="og:image" content="https://mrsewingfashion.com/hero-custom-tailoring.webp"', markup)

    def test_three_principal_services_keep_suits_and_business_authorities(self):
        shell = json.loads((ROOT / '_data/site-shell.json').read_text())
        self.assertEqual(shell['serviceNavigation'], ['custom-tailoring', 'alterations', 'garment-care'])
        self.assertIn('suits', shell['primaryNavigation'])
        self.assertNotIn('mobile-fitting', shell['serviceNavigation'])
        self.assertNotIn('vip', shell['serviceNavigation'])
        self.assertEqual(shell['destinations']['suits']['href'], '/suits/')
        for path in ['_data/customer-policy-facts.json', '_data/suit-package-prices.json', '_data/tuxedo-package-prices.json', '_data/policy-documents.json', '_data/customer-request-backend.json', '_data/shop-products.json', '_data/meta-pixel.json', '_templates/enquiry-measurement.js']:
            with self.subTest(path=path):
                # The independently reviewed tracking controller is retained
                # exactly; this rebuild does not introduce tracking changes.
                baseline = '21ae37f0c5592805c0652f4ad81bef2db1c16061' if path == '_templates/customer-tracking.js' else '37834f86'
                before = subprocess.check_output(['git', 'show', baseline + ':' + path], cwd=ROOT)
                if path == '_data/customer-policy-facts.json':
                    current = json.loads((ROOT / path).read_text())
                    current.pop('programmes', None)  # Programme parity has its own focused regression.
                    self.assertEqual(current, json.loads(before))
                elif path == '_templates/enquiry-measurement.js':
                    # The approved standalone handoff adds only an embedded
                    # flag, preserving the original accepted-event contract.
                    expected=before.decode().replace("{eventId,kind,service,outcome:'provider_accepted'}", "{eventId,kind,service,outcome:'provider_accepted',...(window.top!==window?{embedded:true}:{})}")
                    self.assertNotEqual(expected,before.decode())
                    self.assertEqual((ROOT/path).read_text(),expected)
                else:
                    self.assertEqual((ROOT / path).read_bytes(), before)

    def test_authorized_consent_repair_preserves_authorities_and_privacy_contracts(self):
        from tracking_scope_preservation import assert_tracking_authorities_preserved
        assert_tracking_authorities_preserved(self)

    def test_shop_review_opt_in_preserves_preview_auth_and_disabled_writes_tracking(self):
        path = '_data/rebuild-preview.json'
        baseline = json.loads(subprocess.check_output(['git', 'show', '37834f86:' + path], cwd=ROOT))
        preview = json.loads((ROOT / path).read_text())
        self.assertIs(preview.pop('shopReviewEnabled'), True)
        self.assertEqual(preview, baseline)
        self.assertIs(preview['enabled'], True)
        self.assertEqual(preview['publication'], 'authenticated-preview')
        self.assertEqual(preview['project'], 'mrsewing-staging')
        self.assertIs(preview['submissionsEnabled'], False)
        self.assertIs(preview['trackingEnabled'], False)


if __name__ == '__main__':
    unittest.main()
