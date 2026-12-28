"""Shared Phase One components reuse authorities without changing contracts."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import service_experience as ui


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.rows = []; self.feed(source)
    def handle_starttag(self, tag, attrs):
        self.rows.append((tag, dict(attrs)))


class ServiceExperienceTests(unittest.TestCase):
    def test_one_scoped_panel_and_primary_contacts(self):
        for service in ui.SERVICES:
            source = ui.service_tools(service)
            self.assertEqual(source.count('id="mrServiceInformation"'), 1)
            self.assertIn('Service Information &amp; Options', source)
            self.assertIn('Everything you need to know before ordering.', source)
            self.assertIn('aria-haspopup="dialog"', source)
            self.assertIn('data-service-info-back hidden', source)
            self.assertIn('data-service-info-close', source)
            outer = [attrs for tag, attrs in Tags(source).rows if tag == 'nav' and attrs.get('class') == 'mr-service-contact-bar']
            inner = [attrs for tag, attrs in Tags(source).rows if tag == 'nav' and 'data-service-panel-contact' in attrs]
            self.assertEqual(len(outer), 1)
            self.assertEqual(len(inner), 1, 'Native modal needs its own accessible contact actions')
            compatibility = ui.service_tools(service, contacts=False)
            self.assertNotIn('class="mr-service-contact-bar"', compatibility)
            self.assertIn('class="mr-service-panel-contact"', compatibility)

    def test_verified_destinations_and_native_fallback(self):
        business = json.loads((ROOT / '_data/business.json').read_text())
        for service in ui.SERVICES:
            source = ui.contact_actions(service)
            links = {attrs['data-service-contact']: attrs['href'] for tag, attrs in Tags(source).rows if tag == 'a'}
            self.assertEqual(links['call'], 'tel:' + business['telephone'])
            self.assertTrue(links['whatsapp'].startswith('/whatsapp/?text='))
            self.assertEqual(links['quote'], ui.quote_route(service))
            for topic in ui.topic_model(service):
                self.assertTrue(topic['route'].startswith('/'))
                self.assertEqual(topic['asset'], '/assets/service-information/' + topic['id'] + '.json')

    def test_assets_are_information_only_and_lazy(self):
        values = ui.outputs()
        self.assertEqual(len(values), len(ui.TOPICS) + 4, 'Shared edge CSS/JS are generated alongside the original panel assets')
        for path, source in values.items():
            if path.suffix != '.json':
                continue
            model = json.loads(source)
            self.assertEqual(model['id'], path.stem)
            self.assertEqual(model['schemaVersion'], 1)
            self.assertFalse(re.search(r'<(?:script|iframe|object|embed|form|style|link|header|footer)\b', model['html'], re.I), path.name)
            self.assertNotIn('mr-tracking-consent', model['html'])
        page = ui.service_tools('alterations')
        self.assertNotIn('Loading information', page)
        self.assertNotIn(ui.topic_content('payments'), page, 'Full policies must not add initial page bytes')

    def test_actual_legal_renderers_are_reused_without_forms(self):
        from customer_site import information
        for key, count in [('privacy', 7), ('refund', 5)]:
            route = next(row[2] for row in ui.TOPICS if row[0] == key)
            expected = ''.join(ui._Fragment(information(route), clauses_only=True).parts)
            self.assertEqual(ui.topic_content(key), ui._clean_fragment(expected))
            self.assertEqual(len(re.findall(r'<section\b[^>]*\bid="[0-9]+"', expected)), count)
            self.assertNotIn('customerRequestForm', expected)

    def test_full_shared_facts_and_on_site_distinctions(self):
        from customer_policies import facts
        from public_content import public_texts, policy
        texts = public_texts(facts()['texts'])
        payment = ui.topic_content('payments')
        for key in ['policyFlexibleAdvance', 'policyOverdueAdvance', 'policyOverdueCancellation']:
            self.assertIn(__import__('html').escape(texts[key]), payment)
        onsite = ui.onsite_information()
        self.assertIn('requested independently or in connection', onsite)
        self.assertIn('not charged per activity or per team member', onsite)
        self.assertIn('one to six reserved hours', onsite)
        self.assertIn('Travel time is excluded', onsite)
        self.assertIn('100% of the agreed appointment fee', onsite)
        self.assertIn('at least 70% of its agreed amount verified paid', onsite)
        self.assertIn('payment claim or screenshot does not establish eligibility', onsite)
        self.assertIn('remain under review and are not automatically applied', onsite)
        self.assertIn('payment is not active', onsite)
        self.assertIn('not treated as zero', onsite)
        from ia_scope_preservation import assert_approved_onsite_tariffs_only
        assert_approved_onsite_tariffs_only(self, onsite)
        self.assertFalse(policy()['servicePricesVisible'], 'Garment schedules remain held')

    def test_pricing_and_onsite_order_and_native_expansion(self):
        from service_pricing import pricing_model
        for service in ui.PRIMARY:
            source = ui.pricing(service)
            self.assertIn('data-phase-section="pricing"', source)
            self.assertIn('Explore our prices and quotation options.', source)
            self.assertIn('details data-service-pricing', source)
            for row in pricing_model(service)['rows']:
                self.assertIn(__import__('html').escape(row['label']), source)
                self.assertIn(__import__('html').escape(row['display']), source)
            onsite = ui.onsite(service)
            self.assertIn('data-phase-section="onsite"', onsite)
            self.assertIn('Independent or order-linked appointment', onsite)
            self.assertIn('details data-service-onsite', onsite)
            self.assertIn('loading="lazy"', onsite)

    def test_decoration_is_bounded_and_idempotent(self):
        plain = '<html><head></head><body><p>Unrelated page</p></body></html>'
        self.assertEqual(ui.decorate(plain), plain)
        source = '<html><head></head><body>' + ui.onsite() + '</body></html>'
        result = ui.decorate(source)
        self.assertEqual(ui.decorate(result), result)
        self.assertEqual(result.count('/assets/service-experience.css'), 1)
        self.assertEqual(result.count('/assets/service-experience.js'), 1)
        self.assertIn('defer', result)

    def test_unknown_scopes_and_active_information_fail_closed(self):
        with self.assertRaises(ValueError):
            ui.service_tools('invented-service')
        with self.assertRaises(ValueError):
            ui.topic_content('invented-policy')
        for value in ['<iframe src="/x"></iframe>', '<a href="javascript:alert(1)">x</a>', '<form></form>']:
            with self.assertRaises(ValueError):
                ui._clean_fragment(value)

    def test_controller_preserves_existing_consent_and_form_ownership(self):
        source = (ROOT / '_templates/service-experience.js').read_text()
        self.assertNotIn('localStorage', source)
        self.assertNotIn('sessionStorage', source)
        self.assertNotIn('FormData', source)
        self.assertNotIn('gtag(', source)
        self.assertNotIn('fbq(', source)
        self.assertIn("dialog.insertBefore(banner", source, 'Move the existing cookie interface rather than clone it')
        self.assertIn('history.pushState', source)
        self.assertIn('popstate', source)
        self.assertIn('event.preventDefault(); close();', source)
        css = (ROOT / '_templates/service-experience.css').read_text()
        for marker in ['mr-terms-context-open', 'mr-service-input-active', 'mr-service-other-modal', 'home-navigation-open']:
            self.assertIn(marker, css)


if __name__ == '__main__':
    unittest.main()
