"""S01 source ownership, safe projection, route/quotation and policy boundaries."""
import copy
from html import unescape
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import custom_tailoring_landing as landing
import service_information as information
from customer_site import hero, service_map, service_page
from customer_policies import facts


class CustomTailoringTests(unittest.TestCase):
    def test_distinct_page_purpose_and_direct_existing_enquiry(self):
        markup = service_page('custom-tailoring')
        self.assertIn('<h1>Tailored to Your Style</h1>', markup)
        self.assertIn('cut, make and trim (CMT)', markup)
        self.assertIn('href="/services/custom-tailoring/special-order/"', markup)
        self.assertIn('Request a Quotation', markup)
        self.assertNotIn('id="customerRequestForm"', markup)
        self.assertNotIn('How Else Can We Help?', markup)
        self.assertNotIn('official activation is being reconciled', markup)
        self.assertNotIn('Request a flexible advance payment', markup)
        self.assertIn('Eligible domestic Standard custom tailoring may request an individually approved advance below 70%', unescape(markup))
        self.assertIn('Full settlement is due within three calendar days of the initial payment; Express is excluded.', unescape(markup))

    def test_editorial_copy_is_projected_and_escaped(self):
        data = copy.deepcopy(landing.content_data())
        data['scope']['items'][0]['description'] = 'Fixture <script> is text'
        with patch.object(landing, 'content_data', return_value=data):
            markup = landing.render(service_map()['custom-tailoring'], hero)
        self.assertIn('Fixture &lt;script&gt; is text', markup)
        self.assertNotIn('Fixture <script>', markup)
        with self.assertRaises(ValueError):
            landing.text('')

    def test_shared_rules_propagate_at_dedicated_destinations_and_services_link(self):
        # Current owner architecture makes the directory concise. The actual
        # authoritative rules now render at the relevant dedicated destination.
        policy = facts()
        destinations = {
            'policyDomesticPayment': '/payments/', 'policyCharges': '/payments/',
            'policyExpressAdvance': '/payments/', 'policyInternationalPayment': '/payments/',
            'policyFlexibleAdvance': '/payments/', 'policyOverdueAdvance': '/payments/',
            'policyCustomDelivery': '/delivery-and-collection/'
        }
        for key, route in destinations.items():
            with self.subTest(key=key):
                fixture = copy.deepcopy(policy)
                marker = 'Authoritative fixture ' + key
                fixture['texts'][key] = marker
                with patch('customer_policies.facts', return_value=fixture), patch.object(information, 'facts', return_value=fixture), patch('service_homepages.faq_section', return_value=''):
                    dedicated = information.render_destination(route)
                    rendered = landing.render(service_map()['custom-tailoring'], hero)
                    directory = information.render_hub()
                self.assertIn(marker, dedicated)
                if key == 'policyCharges':
                    # Phase One Pricing explicitly discloses applicable approved
                    # surcharges, still projected from the same policy authority.
                    self.assertEqual(rendered.count(marker), 1)
                    self.assertIn('data-pricing-component', rendered)
                else:
                    self.assertNotIn(marker, rendered)
                self.assertNotIn(marker, directory)
        fixture = copy.deepcopy(policy)
        fixture['texts']['policyProductionStart'] = 'Authoritative production-start fixture'
        with patch('customer_policies.facts', return_value=fixture):
            rendered = landing.render(service_map()['custom-tailoring'], hero)
        self.assertIn('Authoritative production-start fixture', rendered)
        hub = information.render_hub()
        rendered = landing.render(service_map()['custom-tailoring'], hero)
        self.assertIn('data-service-information-open', rendered)
        self.assertIn('id="mrServiceInformation"', rendered)
        for topic, panel_id in [('payments', 'payments'), ('on-site', 'onsite'), ('delivery', 'delivery')]:
            with self.subTest(topic=topic):
                self.assertIn('href="' + information.destination(topic) + '" data-service-topic="' + panel_id + '"', rendered)
                self.assertIn('id="' + topic + '"', hub)
        self.assertIn('id="after-hours"', hub)
        # After-hours is part of the full Payments topic, rather than another
        # link that navigates away from the principal service.
        from service_experience import topic_content
        self.assertIn(facts()['texts']['policyCharges'], unescape(topic_content('payments')))

    def test_scoped_fabric_and_payment_timing_essentials_keep_authoritative_sources(self):
        policy = facts()
        fixture = copy.deepcopy(policy)
        fixture['texts']['policyOwnFabric'] = 'Authoritative own-fabric fixture'
        with patch('customer_policies.facts', return_value=fixture):
            rendered = landing.render(service_map()['custom-tailoring'], hero)
        self.assertIn('Authoritative own-fabric fixture', rendered)
        fixture = copy.deepcopy(policy)
        fixture['services']['custom-tailoring']['standardTurnaround'] = 'Fixture estimate'
        fixture['services']['custom-tailoring']['expressTurnaround'] = 'Fixture express estimate'
        fixture['payments']['domesticCustomAdvancePercent'] = 71
        fixture['payments']['domesticCustomBalancePercent'] = 29
        with patch('customer_policies.facts', return_value=fixture):
            rendered = landing.render(service_map()['custom-tailoring'], hero)
        self.assertIn('Fixture estimate', rendered)
        self.assertIn('Fixture express estimate', rendered)
        self.assertIn('71% advance', rendered)
        self.assertIn('29% at completion', rendered)
        self.assertIn('Full payment must be verified before garment release.', rendered)

    def test_custom_clothing_routes_suits_to_its_independent_information_page(self):
        markup = landing.render(service_map()['custom-tailoring'], hero)
        self.assertNotIn('class="tailoring-hub-category"', markup)
        self.assertIn('id="tailoring-hub-categories"', markup)
        for route in ['/mensuits/', '/womensuits/', '/services/alterations/', '/services/garment-care/']:
            self.assertIn('href="' + route + '"', markup)
        self.assertIn('data-tailoring-combination="customer-fabric-customer-design"', markup)
        self.assertEqual(markup.count('data-service-experience="custom-tailoring"'), 1)
        self.assertIn('Service Information &amp; Options', markup)

    def test_editorial_destinations_reject_external_or_script_urls(self):
        for target in ['javascript:alert(1)', 'https://foreign.invalid/', '//foreign.invalid/', '/\\foreign', '/bad\npath']:
            with self.subTest(target=target), self.assertRaises(ValueError):
                landing.page_link(target, 'Fixture')

    def test_generated_page_keeps_canonical_media_and_keyword_ownership(self):
        markup = (ROOT / 'services/custom-tailoring/index.html').read_text()
        self.assertIn('href="https://mrsewingfashion.com/services/custom-tailoring/"', markup)
        seo = json.loads((ROOT / '_data/public-page-seo.json').read_text())['/services/custom-tailoring/']
        self.assertIn('<title>' + seo['title'].replace('&', '&amp;') + '</title>', markup)
        self.assertIn('Tailored to Your Style', unescape(markup))
        self.assertIn('id="tailoring-hub-categories"', markup)
        for old in ['tailoring-hub-fabric-title', 'tailoring-hub-essentials-title', 'tailoring-hub-final-title']:
            self.assertIn('id="' + old + '"', markup)
        self.assertIn('href="/suits/"', markup)
        image = json.loads((ROOT / '_data/service-hero-images.json').read_text())['images']['custom-tailoring']
        self.assertIn('src="' + image['src'] + '"', markup)
        from ia_scope_preservation import assert_approved_onsite_tariffs_only
        assert_approved_onsite_tariffs_only(self, markup)
        self.assertNotIn('name="keywords"', markup)
        sitemap = (ROOT / 'sitemap.xml').read_text()
        self.assertIn('<loc>https://mrsewingfashion.com/services/custom-tailoring/</loc>', sitemap)
        graph = [json.loads(raw) for raw in re.findall(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', markup, re.S)]
        self.assertTrue(any(n.get('@type') == 'Service' and n.get('name') == 'Custom Tailoring' for g in graph for n in g.get('@graph', [g])))

    def test_no_protected_business_or_form_contract_changed(self):
        paths = ['_data/customer-policy-facts.json', '_data/suit-package-prices.json', '_data/tuxedo-package-prices.json', '_data/customer-request-backend.json', '_data/policy-documents.json', '_data/meta-pixel.json']
        # Phase2B expressly extends direct suit forms and service navigation;
        # commercial authorities and disabled private/Terms gates stay intact.
        for path in paths:
            with self.subTest(path=path):
                before = subprocess.check_output(['git', 'show', '9b8f4439ebae4310badc74a9a8a28094e4e651e6:' + path], cwd=ROOT)
                if path == '_data/customer-policy-facts.json':
                    current = json.loads((ROOT / path).read_text())
                    current.pop('programmes', None)  # All previously approved facts remain exact.
                    self.assertEqual(current, json.loads(before))
                else:
                    self.assertEqual((ROOT / path).read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
