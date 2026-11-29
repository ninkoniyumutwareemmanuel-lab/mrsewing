#!/usr/bin/env python3
"""Scoped shared-service contracts, exercising copied authoritative sources only."""
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import customer_policies
import public_content
import service_information as information
import service_options as options


class Markup(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.elements = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def attrs(self, tag):
        return [attrs for name, attrs in self.elements if name == tag]


class ServiceOptionsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.fixture = Path(self.temp.name)
        (self.fixture / '_data').mkdir()
        (self.fixture / '_templates').mkdir()
        for name in ('service-options.json', 'customer-policy-facts.json',
                     'public-content-policy.json', 'suit-package-prices.json',
                     'tuxedo-package-prices.json', 'site-shell.json',
                     'customer-interface-labels.json', 'service-information-hub.json'):
            shutil.copyfile(ROOT / '_data' / name, self.fixture / '_data' / name)
        shutil.copyfile(ROOT / '_templates/service-options.css', self.fixture / '_templates/service-options.css')
        self.patches = [patch.object(module, 'ROOT', self.fixture)
                        for module in (options, information, customer_policies, public_content)]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def edit(self, name, change):
        path = self.fixture / '_data' / name
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))

    def test_six_accessible_cards_link_to_the_single_shared_information_hub(self):
        targets = {row['id'] for row in information.configuration()['sections']}
        for department in options.DEPARTMENTS:
            with self.subTest(department=department):
                parsed = Markup(options.render(department))
                self.assertEqual(len(parsed.attrs('section')), 1)
                self.assertEqual(len(parsed.attrs('article')), 6)
                self.assertEqual(len(parsed.attrs('h2')), 1)
                self.assertEqual(len(parsed.attrs('h3')), 6)
                self.assertEqual(parsed.attrs('section')[0]['aria-labelledby'], parsed.attrs('h2')[0]['id'])
                self.assertFalse(parsed.attrs('form'))
                for link in parsed.attrs('a'):
                    route = urlsplit(link['href'])
                    self.assertEqual(route.path, '/customer-information/')
                    self.assertIn(route.fragment, targets, link['href'])
                self.assertEqual([urlsplit(link['href']).fragment for link in parsed.attrs('a')],
                                 ['standard', 'express', 'vip', 'on-site', 'delivery', 'after-hours'])

    def test_one_editorial_source_edit_propagates_to_every_department_without_caching(self):
        self.edit('service-options.json', lambda data: data['options'][0].update(description='Fixture shared Standard summary'))
        for department in options.DEPARTMENTS:
            self.assertIn('Fixture shared Standard summary', options.render(department))
        self.edit('service-options.json', lambda data: data['options'][0].update(description='Second shared summary revision'))
        for department in options.DEPARTMENTS:
            self.assertIn('Second shared summary revision', options.render(department))
            self.assertNotIn('Fixture shared Standard summary', options.render(department))

    def test_authoritative_policy_texts_do_not_duplicate_hub_rules_in_option_cards(self):
        def change(data):
            data['texts'].update(policyTailoringTime='Fixture standard duration and express duration.',
                                 policyCharges='Fixture charges: 31%, 19%, 50%, 18:15 to 21:45.')
        self.edit('customer-policy-facts.json', change)
        for department in options.DEPARTMENTS:
            markup = options.render(department)
            for value in ('Fixture standard duration', 'express duration', '31%', '19%', '50%', '18:15', '21:45'):
                self.assertNotIn(value, markup)
            self.assertIn('/customer-information/#standard', markup)
            self.assertIn('/customer-information/#after-hours', markup)

    def test_service_timings_and_delivery_entitlements_stay_scoped(self):
        def change(data):
            for service, key in [('custom-tailoring', 'policyTailoringTime'),
                                 ('alterations', 'policyAlterationTime'), ('garment-care', 'policyCareTime')]:
                data['texts'][key] = service + ' standard fixture; ' + service + ' express fixture.'
            data['texts']['policyCustomDelivery'] = 'Eligible custom-suit fixture delivery only. Full conditions remain required.'
            data['texts']['policyTransport'] = 'Alteration and care fixture transport only. Full conditions remain required.'
        self.edit('customer-policy-facts.json', change)
        for department in options.DEPARTMENTS:
            markup = options.render(department)
            for other in ('custom-tailoring', 'alterations', 'garment-care'):
                for priority in ('standard', 'express'):
                    marker = other + ' ' + priority + ' fixture'
                    self.assertNotIn(marker, markup)
            self.assertNotIn('Eligible custom-suit fixture delivery only.', markup)
            self.assertNotIn('Alteration and care fixture transport only.', markup)
            self.assertIn('Professional visits and garment transport are different services.', markup)
            self.assertIn('/customer-information/#delivery', markup)
        self.assertNotIn('combined', options.configuration()['departments'])

    def test_cards_keep_numeric_rules_at_the_hub_under_every_public_projection(self):
        for prices_visible, rates_visible in [(False, True), (True, True), (True, False)]:
            self.edit('public-content-policy.json', lambda data: data.update(servicePricesVisible=prices_visible, serviceSurchargeRatesVisible=rates_visible))
            for department in options.DEPARTMENTS:
                markup = unescape(options.render(department))
                self.assertNotRegex(markup, r'\b[\d,]+\s+RWF\b|\b\d+%')
                self.assertIn('Read the shared conditions, charges, eligibility and exceptions', markup)

    def test_config_does_not_store_commercial_amounts_or_turnaround_values(self):
        data = options.configuration()
        self.assertEqual(set(data['departments']), set(options.DEPARTMENTS))
        source = json.dumps({key: value for key, value in data.items() if key != 'schemaVersion'})
        self.assertNotRegex(source, r'\b\d+(?:[,.]\d+)?\b|\bRWF\b|%')
        self.assertNotIn('standardTurnaround', source)
        self.assertNotIn('expressTurnaround', source)

    def test_on_site_copy_matches_department_without_transport_as_fitting(self):
        custom = unescape(options.render('custom-tailoring'))
        suits = unescape(options.render('suits'))
        alterations = unescape(options.render('alterations'))
        care = unescape(options.render('garment-care'))
        self.assertIn('consultation, measurements or fittings at your location', custom)
        self.assertIn('suit measurements, fittings or a consultation at your location', suits)
        self.assertIn('Collection alone is a transport service, not a professional fitting visit', alterations)
        self.assertIn('A professional visit is arranged only when relevant', care)

    def test_related_cards_resolve_canonical_name_and_route_from_shared_source(self):
        self.edit('site-shell.json', lambda data: data['destinations']['suits'].update(navLabel='Fixture Suit Department', href='/fixture-suit-information/'))
        markup = options.related_cards([{'destinationId': 'suits', 'description': 'Contextual suit help.'}], 'Related Services', 'related-fixture')
        self.assertIn('<h3>Fixture Suit Department</h3>', markup)
        self.assertIn('href="/fixture-suit-information/"', markup)
        self.assertIn('Explore Fixture Suit Department', markup)
        self.assertIn('Contextual suit help.', markup)
        self.assertEqual(options.related_cards([], 'Unused', 'unused'), '')

    def test_untrusted_source_and_caller_text_are_escaped(self):
        dangerous = '<img src=x onerror="alert(1)"> & \' text'
        self.edit('service-options.json', lambda data: (data.update(description=dangerous),
                  data['options'][0].update(title=dangerous, action=dangerous, description=dangerous),
                  data['departments']['suits'].update(onSiteDescription=dangerous)))
        self.edit('customer-policy-facts.json', lambda data: data['services']['custom-tailoring'].update(standardTurnaround=dangerous))
        markup = options.render('suits')
        self.assertIn(escape(dangerous, quote=True), markup)
        self.assertNotIn('<img', markup)
        self.edit('site-shell.json', lambda data: data['destinations']['suits'].update(navLabel=dangerous, href='/safe/?q="quoted"&x=1'))
        markup = options.related_cards([{'destinationId': 'suits', 'description': dangerous}], dangerous, 'related-safe')
        self.assertEqual(markup.count(escape(dangerous, quote=True)), 4)
        self.assertIn('href="/safe/?q=&quot;quoted&quot;&amp;x=1"', markup)
        self.assertNotIn('<img', markup)

    def test_unsafe_option_and_related_urls_fail_closed(self):
        unsafe = ('https://example.invalid/', '//example.invalid/', 'javascript:alert(1)',
                  '/\\example.invalid/', '/%5cexample.invalid/', '/%2fexample.invalid/',
                  '/safe/../escape/', '/safe/%2e%2e/escape/', '/safe\n/escape/', '/safe/%00bad/')
        for value in unsafe:
            with self.subTest(value=value):
                self.edit('service-options.json', lambda data: data['options'][0].update(href=value))
                with self.assertRaises(ValueError):
                    options.render('suits')
                self.edit('site-shell.json', lambda data: data['destinations']['suits'].update(href=value))
                with self.assertRaises(ValueError):
                    options.related_cards([{'destinationId': 'suits', 'description': 'Test'}], 'Related', 'related-safe')

    def test_cross_department_overrides_and_unsafe_identifiers_are_rejected(self):
        with self.assertRaises(ValueError):
            options.render('combined')
        self.edit('service-options.json', lambda data: data['departments']['suits'].update(policyService='alterations'))
        with self.assertRaises(ValueError):
            options.render('suits')
        for ident in ('', 'Related', 'related" onclick="bad', '../related'):
            with self.assertRaises(ValueError):
                options.related_cards([{'destinationId': 'suits', 'description': 'Test'}], 'Related', ident)
        with self.assertRaises(ValueError):
            options.related_cards([{'destinationId': 'suits', 'description': 'Test'}] * 2, 'Related', 'related-safe')

    def test_invalid_or_incomplete_shared_configuration_is_rejected(self):
        original = (self.fixture / '_data/service-options.json').read_text()
        changes = [
            lambda data: data.update(schemaVersion=2),
            lambda data: data.update(title='Unapproved alternate title'),
            lambda data: data['options'].reverse(),
            lambda data: data['options'].pop(),
            lambda data: data['options'][0].update(description=''),
            lambda data: data['departments'].pop('garment-care'),
            lambda data: data['departments'].update(combined={}),
            lambda data: data['departments']['suits'].update(deliveryTextKey='policyTransport'),
            lambda data: data['departments']['suits'].update(links={'unknown-option': '/customer-information/'}),
            lambda data: data['departments']['suits'].update(links={'standard': '//example.invalid/'}),
        ]
        for change in changes:
            (self.fixture / '_data/service-options.json').write_text(original)
            self.edit('service-options.json', change)
            with self.subTest(change=changes.index(change)), self.assertRaises(ValueError):
                options.render('suits')

    def test_stylesheet_is_raw_scoped_css_with_responsive_and_focus_rules(self):
        css = options.styletext()
        self.assertNotIn('<style', css)
        self.assertIn('.service-options', css)
        self.assertIn('.related-services', css)
        self.assertIn(':focus-visible', css)
        self.assertIn('@media(max-width:540px)', css)
        self.assertNotRegex(css, r'(?:^|\})\s*(?:body|html|a|h[1-6])\s*\{')


if __name__ == '__main__':
    unittest.main()
