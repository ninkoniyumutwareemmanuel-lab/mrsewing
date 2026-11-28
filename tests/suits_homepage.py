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

    def test_rule_changes_propagate_without_rewriting_editorial_data(self):
        data = facts()
        for key in ['policySuitPrices', 'policyAllSuitBenefits', 'policyMeasurementAppointments', 'policyOnlineMeasurements', 'policyTailoringTime', 'policyDomesticPayment', 'policyInternationalPayment']:
            fixture = copy.deepcopy(data); fixture['texts'][key] = 'Changed authoritative ' + key
            with patch('customer_policies.facts', return_value=fixture):
                markup = pages.suits_content()
            # Public tariff projection deliberately replaces policySuitPrices.
            if key != 'policySuitPrices':
                self.assertIn('Changed authoritative ' + key, markup)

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

    def test_four_service_architecture_and_unchanged_business_authorities(self):
        shell = json.loads((ROOT / '_data/site-shell.json').read_text())
        self.assertEqual(shell['serviceNavigation'], ['custom-tailoring', 'suits', 'alterations', 'garment-care'])
        self.assertEqual(shell['destinations']['suits']['href'], '/suits/')
        for path in ['_data/customer-policy-facts.json', '_data/suit-package-prices.json', '_data/tuxedo-package-prices.json', '_data/policy-documents.json', '_data/customer-request-backend.json', '_data/shop-products.json', '_data/meta-pixel.json', '_templates/customer-tracking.js', '_templates/enquiry-measurement.js', '_data/rebuild-preview.json']:
            with self.subTest(path=path):
                self.assertEqual((ROOT / path).read_bytes(), subprocess.check_output(['git', 'show', '37834f86:' + path], cwd=ROOT))


if __name__ == '__main__':
    unittest.main()
