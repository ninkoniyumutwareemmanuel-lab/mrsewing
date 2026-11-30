#!/usr/bin/env python3
"""NAV-001/PAY-001–003 source fixtures; no generated or approved data writes."""
import copy
from html.parser import HTMLParser
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import customer_policies
import custom_tailoring_landing
import service_information
import suit_references
from build_collections import load
from customer_site import hero, service_map, service_page


class Elements(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.elements = []
        self.text = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


class NavPaymentCorrectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.designs = load()[0]

    def pages(self):
        return {
            'S01': custom_tailoring_landing.render(service_map()['custom-tailoring'], hero),
            'men': suit_references.landing('men', self.designs),
            'women': suit_references.landing('women', self.designs),
        }

    def test_all_topics_resolve_to_hub_with_existing_root_base(self):
        parsed = Elements(service_information.render_hub())
        ids = {attrs['id'] for _, attrs in parsed.elements if 'id' in attrs}
        config = service_information.configuration()
        # Model browser resolution against the clean page's actual <base href="/">.
        base = urljoin('https://mrsewing-staging.pages.dev/customer-information/', '/')
        topics = config['sections']
        hrefs = [attrs['href'] for tag, attrs in parsed.elements if tag == 'a']
        self.assertEqual(len(topics), 13)
        for topic in topics:
            href = config['route'] + '#' + topic['id']
            self.assertEqual(hrefs.count(href), 1)
            resolved = urlsplit(urljoin(base, href))
            self.assertEqual(resolved.path, config['route'])
            self.assertEqual(resolved.fragment, topic['id'])
            self.assertIn(resolved.fragment, ids)
        self.assertFalse(any(href.startswith('#') for href in hrefs))

    def test_ordinary_percentages_propagate_from_fact_fixture_to_all_three_pages(self):
        fixture = copy.deepcopy(customer_policies.facts())
        fixture['payments'].update(domesticCustomAdvancePercent=67, domesticCustomBalancePercent=33)
        with patch('customer_policies.facts', return_value=fixture), patch.object(service_information, 'facts', return_value=fixture):
            for name, markup in self.pages().items():
                with self.subTest(page=name):
                    notice = markup.split('<div class="tailoring-payment-notice">', 1)[1].split('</div>', 1)[0]
                    self.assertIn('67% advance', notice)
                    self.assertIn('remaining 33%', notice)
                    self.assertIn('advance below 67%', notice)
                    self.assertNotIn('70%', notice)
                    self.assertNotIn('30%', notice)

    def test_one_editorial_notice_is_reused_only_by_authorized_landings(self):
        marker = '<p>Single maintained payment notice fixture</p>'
        with patch.object(service_information, 'tailoring_payment_notice', return_value=marker) as shared:
            for name, markup in self.pages().items():
                with self.subTest(page=name):
                    self.assertEqual(markup.count(marker), 1)
            self.assertEqual(shared.call_count, 3)
            for category in suit_references.categories():
                self.assertNotIn(marker, suit_references.gallery(category, self.designs))
            for service in ('alterations', 'garment-care', 'mobile-fitting', 'vip'):
                self.assertNotIn(marker, service_page(service))
            self.assertEqual(shared.call_count, 3)

    def test_default_notice_has_scoped_essential_conditions_and_full_rule_link(self):
        required = ('70% advance', 'remaining 30% at completion, before release or delivery', 'after tailoring completion, before final cleaning and release',
                    'Eligible domestic Standard custom tailoring', 'individually approved advance below 70%',
                    'operational and financial feasibility', 'confirmed order conditions',
                    'entire outstanding balance', 'three calendar days of the initial payment',
                    'even if the garment is unfinished', 'unavailable for Express orders')
        for name, markup in self.pages().items():
            with self.subTest(page=name):
                notice = markup.split('<div class="tailoring-payment-notice">', 1)[1].split('</div>', 1)[0]
                text = ' '.join(Elements(notice).text)
                for phrase in required:
                    self.assertIn(phrase, text)
                self.assertIn('href="/customer-information/#payments"', notice)
                self.assertNotIn('<details', notice)
                self.assertNotIn('Flexible Advance Payment', notice)
                self.assertNotIn('automatic entitlement', notice)
                if name in ('men', 'women'):
                    self.assertLess(markup.index('class="tailoring-payment-notice"'), markup.index('class="suit-request-actions"'))
                    self.assertLess(markup.index('class="tailoring-payment-notice"'), markup.index('id="suit-styles-heading"'))

    def test_full_exception_and_overdue_safeguards_stay_source_owned_at_hub(self):
        policy = customer_policies.facts()
        fixture = copy.deepcopy(policy)
        keys = ('policyFlexibleAdvance', 'policyOverdueAdvance', 'policyOverdueCancellation')
        for key in keys:
            fixture['texts'][key] = 'Authoritative central fixture ' + key + '.'
        with patch('customer_policies.facts', return_value=fixture), patch.object(service_information, 'facts', return_value=fixture), patch('service_homepages.faq_section', return_value=''):
            hub = service_information.render_hub()
            for name, markup in self.pages().items():
                for key in keys:
                    with self.subTest(page=name, policy=key):
                        self.assertIn(fixture['texts'][key], hub)
                        self.assertNotIn(fixture['texts'][key], markup)
        hub_text = ' '.join(Elements(service_information.render_hub()).text)
        for phrase in ('not an automatic entitlement', 'initial amount, remaining balance and exact deadline',
                       'does not automatically apply to international orders, mobile assistance, consultations or VIP',
                       'production is suspended', 'notify the customer',
                       'does not itself mean cancellation or forfeiture', 'genuine, documented nonrecoverable'):
            self.assertIn(phrase, hub_text)

    def test_notice_escapes_authoritative_values_and_does_not_mutate_facts(self):
        fixture = copy.deepcopy(customer_policies.facts())
        fixture['payments']['domesticCustomAdvancePercent'] = '<img src=x onerror=1>'
        before = copy.deepcopy(fixture)
        markup = service_information.tailoring_payment_notice(fixture)
        self.assertIn('&lt;img src=x onerror=1&gt;', markup)
        self.assertFalse(any(tag == 'img' for tag, _ in Elements(markup).elements))
        self.assertEqual(fixture, before)


if __name__ == '__main__':
    unittest.main()
