#!/usr/bin/env python3
"""Central service-information contracts using copied authoritative sources.

These tests never rebuild pages or modify approved repository data. Policy
edits happen in temporary fixtures, with the same public projection as the hub.
"""
from functools import partial
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import customer_information
import customer_policies
import public_content
import service_information as information
import service_options
import site_shell
import suit_pricing


class Markup(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.elements = []
        self.sections = {}
        self.section_stack = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag == 'section':
            ident = attrs.get('aria-labelledby')
            self.section_stack.append(ident)
            if ident:
                self.sections[ident] = []

    def handle_endtag(self, tag):
        if tag == 'section':
            self.section_stack.pop()

    def handle_data(self, data):
        for ident in self.section_stack:
            if ident:
                self.sections[ident].append(data)

    def attrs(self, tag):
        return [attrs for name, attrs in self.elements if name == tag]

    def text(self, ident):
        return ' '.join(self.sections[ident])


class ServiceInformationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.fixture = Path(self.temp.name)
        (self.fixture / '_data').mkdir()
        (self.fixture / '_templates').mkdir()
        for name in ('service-information-hub.json', 'service-options.json',
                     'customer-policy-facts.json', 'public-content-policy.json',
                     'suit-package-prices.json', 'tuxedo-package-prices.json',
                     'customer-release.json', 'customer-information.json',
                     'business.json', 'business-hours.json'):
            shutil.copyfile(ROOT / '_data' / name, self.fixture / '_data' / name)
        shutil.copyfile(ROOT / '_templates/service-information.css',
                        self.fixture / '_templates/service-information.css')
        for module in (information, customer_policies, customer_information,
                       public_content, service_options, suit_pricing):
            item = patch.object(module, 'ROOT', self.fixture)
            item.start()
            self.addCleanup(item.stop)
        # hours_summary has a bound root default; exercise its real fixture
        # implementation rather than inadvertently reading the repository.
        item = patch.object(site_shell, 'hours_summary', partial(site_shell.hours_summary, root=self.fixture))
        item.start()
        self.addCleanup(item.stop)

    def edit(self, name, change):
        path = self.fixture / '_data' / name
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))

    def test_one_accessible_hub_contains_all_topics_and_legacy_fragment_targets(self):
        parsed = Markup(information.render_hub())
        ids = [attrs['id'] for _, attrs in parsed.elements if 'id' in attrs]
        topics = [row['id'] for row in information.configuration()['sections']]
        self.assertEqual(len(topics), 13)
        self.assertEqual(len(parsed.attrs('h1')), 1)
        self.assertEqual([attrs['id'] for attrs in parsed.attrs('h2')], topics)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(parsed.sections), set(topics))
        self.assertIn('Service Information &amp; Options', information.render_hub())
        self.assertFalse(parsed.attrs('form'))
        for fragment in [str(number) for number in range(1, 7)] + ['service-estimates']:
            self.assertEqual(ids.count(fragment), 1, fragment)
        for attrs in parsed.attrs('section'):
            if 'aria-labelledby' in attrs:
                self.assertIn(attrs['aria-labelledby'], ids)
        topic_links = [urlsplit(attrs['href']).fragment for attrs in parsed.attrs('a')
                       if attrs['href'].startswith(information.configuration()['route'] + '#')]
        self.assertEqual(topic_links, topics)

    def test_every_complete_policy_is_projected_once_in_its_assigned_section(self):
        markup = information.render_hub()
        parsed = Markup(markup)
        texts = public_content.public_texts(customer_policies.facts()['texts'])
        used = []
        for section in information.configuration()['sections']:
            keys = section['policyKeys'] + [key for detail in section.get('details', [])
                                          for key in detail['policyKeys']]
            for key in keys:
                with self.subTest(section=section['id'], key=key):
                    self.assertIn(texts[key], parsed.text(section['id']))
                    self.assertEqual(markup.count(escape(texts[key])), 1)
                    used.append(key)
        self.assertEqual(len(used), len(set(used)))
        self.assertNotIn('{{', markup)
        self.assertIn('/terms-and-conditions/current/', markup)

    def test_real_policy_text_edits_update_hub_and_search_without_department_copies(self):
        for revision in ('First', 'Second'):
            changes = {
                'policyTailoringTime': revision + ' fixture tailoring duration.',
                'policyAlterationTime': revision + ' fixture alteration duration.',
                'policyCareTime': revision + ' fixture care duration.',
                'policyCharges': revision + ' fixture approved charges and exceptions.',
                'policyDomesticPayment': revision + ' fixture domestic payment stages.',
            }
            self.edit('customer-policy-facts.json', lambda data: data['texts'].update(changes))
            markup = information.render_hub()
            answers = ' '.join(row['answer'] for row in information.search_entries())
            for text in changes.values():
                self.assertEqual(markup.count(text), 1)
                self.assertIn(text, answers)
                for department in service_options.DEPARTMENTS:
                    self.assertNotIn(text, service_options.render(department))
            if revision == 'Second':
                self.assertNotIn('First fixture', markup)
                self.assertNotIn('First fixture', answers)

    def test_public_tariff_projection_preserves_surcharges_payments_and_eligibility(self):
        before = (self.fixture / '_data/customer-policy-facts.json').read_bytes()
        for visible in (False, True, False):
            self.edit('public-content-policy.json', lambda data: data.update(servicePricesVisible=visible))
            markup = information.render_hub()
            answers = ' '.join(row['answer'] for row in information.search_entries())
            for output in (markup, answers):
                for value in ('35%', '25%', '60%', '70%', '30%', '100%'):
                    self.assertIn(value, output)
                self.assertIn('not compounded', output)
                self.assertIn('individually agreed VIP quotation', output)
                self.assertIn('follow-up collection and delivery transport is customer-paid', output.lower())
                if visible:
                    for value in ('10,000 RWF', '35,000 RWF', '50,000 RWF', '5,000 RWF'):
                        self.assertIn(value, output)
                else:
                    self.assertNotRegex(output, r'\b[\d,]+\s+RWF\b')
                    self.assertIn('individually quoted', output)
        self.assertEqual((self.fixture / '_data/customer-policy-facts.json').read_bytes(), before)

    def test_service_estimates_and_transport_keep_their_exact_scopes(self):
        parsed = Markup(information.render_hub())
        estimates = parsed.text('service-estimates')
        for phrase in ('1–3 weeks', '12–15 working hours', 'approximately 3 days',
                       'not consecutive clock hours or calendar days', 'No stain-removal or fabric-outcome guarantee'):
            self.assertIn(phrase, estimates)
        delivery = parsed.text('delivery')
        for phrase in ('eligible custom-suit packages', 'does not automatically apply to Alterations or Garment Care',
                       'The same order combining alterations and cleaning is not charged twice',
                       'professional visits', 'no nationwide delivery price is implied',
                       'full payment is still required before release'):
            self.assertIn(phrase, delivery)
        self.assertNotIn('follow-up collection and delivery transport is customer-paid', delivery.lower())
        self.assertIn('follow-up collection and delivery transport is customer-paid', parsed.text('benefits').lower())
        self.assertIn('up to five people and three hours', parsed.text('on-site'))
        self.assertIn('Exceeding either limit requires VIP assessment', parsed.text('on-site'))
        self.assertIn('no universal overnight percentage', parsed.text('after-hours'))

    def test_standard_advance_exception_retains_express_and_service_exclusions(self):
        parsed = Markup(information.render_hub())
        payment = parsed.text('payments')
        for phrase in ('not an automatic entitlement', 'three calendar days',
                       'not available for Express orders',
                       'does not automatically apply to international orders, mobile assistance, consultations or VIP',
                       'does not itself mean cancellation or forfeiture',
                       'Payment screenshots alone do not establish receipt'):
            self.assertIn(phrase, payment)
        details = parsed.attrs('details')
        self.assertEqual(len(details), 1)
        self.assertNotIn('open', details[0])
        self.assertEqual(len(parsed.attrs('summary')), 1)

    def test_legacy_request_confirmation_and_support_guidance_survives(self):
        parsed = Markup(information.render_hub())
        standard = parsed.text('standard')
        self.assertIn('Sending a request or choosing a design does not confirm production, payment or availability', standard)
        self.assertIn('Standard order-confirmation target: 24 hours', standard)
        self.assertIn('Express order-confirmation target: 2 hours', standard)
        self.assertIn('confirmation targets, not garment-completion promises', standard)
        contact = parsed.text('contact')
        for phrase in ('Monday–Friday', 'excluding Rwandan public holidays',
                       '24 support working hours', 'not a refund-payment deadline',
                       'does not provide live order tracking',
                       'does not establish staff inbox receipt or completed human review'):
            self.assertIn(phrase, contact)

    def test_business_contacts_and_hours_use_the_existing_authorities(self):
        self.edit('business.json', lambda data: data.update(
            telephone='+250700000123', email='fixture-service@example.invalid',
            openingHoursSpecification=[{'dayOfWeek': ['https://schema.org/Monday', 'https://schema.org/Wednesday']}]))
        self.edit('business-hours.json', lambda data: data.update(
            regularOpen='08:15', regularClose='16:45', umugandaOpen='13:15', umugandaClose='16:15'))
        parsed = Markup(information.render_hub())
        hrefs = [attrs['href'] for attrs in parsed.attrs('a')]
        self.assertIn('tel:+250700000123', hrefs)
        self.assertIn('mailto:fixture-service@example.invalid', hrefs)
        hours = parsed.text('hours')
        self.assertIn('Mon, Wed 08:15–16:45', hours)
        self.assertIn('Umuganda: 13:15–16:15 by advance appointment', hours)
        self.assertIn('Sunday: by appointment only', hours)
        self.assertIn('(Kigali time)', hours)
        self.assertNotIn('09:00–17:00', hours)
        self.assertIn('08:15–16:45', next(row['answer'] for row in information.search_entries()
                                        if row['id'] == 'service-information-hours'))

    def test_derived_suit_benefits_are_loaded_from_the_existing_helper(self):
        self.edit('customer-policy-facts.json', lambda data: data['texts'].update(
            policyAllSuitBenefits='Independent stale benefit copy fixture.'))
        with patch.object(suit_pricing, 'all_benefits', return_value='Current suit benefit authority fixture.'):
            parsed = Markup(information.render_hub())
            self.assertIn('Current suit benefit authority fixture.', parsed.text('benefits'))
            self.assertNotIn('Independent stale benefit copy fixture.', parsed.text('benefits'))
            self.assertIn('Current suit benefit authority fixture.', next(
                row['answer'] for row in information.search_entries() if row['id'] == 'service-information-benefits'))

    def test_search_and_contextual_links_resolve_the_same_hub_topics(self):
        parsed = Markup(information.render_hub())
        targets = {attrs['id'] for _, attrs in parsed.elements if 'id' in attrs}
        config = information.configuration()
        rows = information.search_entries()
        self.assertEqual([row['question'] for row in rows], [row['title'] for row in config['sections']])
        self.assertEqual(len({row['id'] for row in rows}), len(config['sections']))
        for row in rows:
            route = urlsplit(row['url'])
            self.assertEqual(route.path, '/customer-information/')
            self.assertIn(route.fragment, targets)
            self.assertEqual(row['source'], 'https://mrsewingfashion.com' + row['url'])
            self.assertTrue(row['answer'].strip())
            self.assertEqual(row['topic'], 'Service Information & Options')
        for department in service_options.DEPARTMENTS:
            links = Markup(information.links(department))
            self.assertEqual([attrs['href'] for attrs in links.attrs('a')],
                             ['/customer-information/#' + topic for topic in ('standard', 'express', 'payments', 'delivery')])
        self.assertIn('/customer-information/#fabric', information.links(topics=['fabric']))
        with self.assertRaises(ValueError):
            information.anchor_link('nonexistent', 'Missing topic')

    def test_untrusted_editorial_policy_contact_and_link_text_is_escaped(self):
        dangerous = '<img src=x onerror="alert(1)"> & \' fixture'
        self.edit('service-information-hub.json', lambda data: (
            data.update(title=dangerous, description=dangerous),
            data['sections'][0].update(title=dangerous),
            data['sections'][7]['details'][0].update(title=dangerous),
            data['sections'][3].update(links=[['/safe/?q="quoted"&x=1', dangerous]])))
        self.edit('customer-policy-facts.json', lambda data: data['texts'].update(policyCharges=dangerous))
        self.edit('business.json', lambda data: data.update(telephone=dangerous, email=dangerous))
        self.edit('customer-release.json', lambda data: data['pages']['/customer-information/']['sections'][0].update(
            paragraphs=[dangerous]))
        markup = information.render_hub()
        self.assertIn(escape(dangerous), markup)
        self.assertIn('href="/safe/?q=&quot;quoted&quot;&amp;x=1"', markup)
        self.assertNotIn('<img', markup)
        self.assertFalse(Markup(markup).attrs('img'))
        self.assertIn(escape(dangerous), information.anchor_link('standard', dangerous))

    def test_unsafe_configured_destinations_fail_closed(self):
        for value in ('https://example.invalid/', '//example.invalid/', 'javascript:alert(1)',
                      '/\\example.invalid/', '/%5cexample.invalid/', '/%2fexample.invalid/',
                      '/safe/../escape/', '/safe/%2e%2e/escape/', '/safe\n/escape/', '/safe/%00bad/'):
            self.edit('service-information-hub.json', lambda data: data['sections'][3].update(links=[[value, 'Unsafe']]))
            with self.subTest(value=value), self.assertRaises(ValueError):
                information.render_hub()

    def test_unsupported_route_schema_and_unsafe_or_colliding_fragment_ids_fail_closed(self):
        path = self.fixture / '_data/service-information-hub.json'
        original = path.read_text()
        changes = [
            lambda data: data.update(schemaVersion=2),
            lambda data: data.update(route='/alternate-hub/'),
            lambda data: data['sections'][0].update(id='express'),
            lambda data: data['sections'][0].update(id='standard" onclick="bad'),
            lambda data: data['sections'][0].update(id=''),
            lambda data: data['sections'][0].update(id=1),
            lambda data: data['sections'][0].update(legacyAnchors=['1" onclick="bad']),
            lambda data: data['sections'][0].update(legacyAnchors=['express']),
            lambda data: data['sections'][0].update(legacyAnchors=['1', '1']),
            lambda data: data['sections'][0].update(legacyAnchors=['3']),
        ]
        for index, change in enumerate(changes):
            path.write_text(original)
            self.edit('service-information-hub.json', change)
            with self.subTest(change=index), self.assertRaises(ValueError):
                information.render_hub()

    def test_editorial_config_has_no_independent_commercial_schedule(self):
        source = information.configuration()
        content = json.dumps({key: value for key, value in source.items() if key != 'schemaVersion'})
        self.assertNotRegex(content, r'\b[\d,]+\s+RWF\b|\d+%')
        for key in ('standardTurnaround', 'expressTurnaround', 'expressPercent', 'priceRwf'):
            self.assertNotIn(key, content)


if __name__ == '__main__':
    unittest.main()
