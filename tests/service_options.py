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
                     'customer-interface-labels.json'):
            shutil.copyfile(ROOT / '_data' / name, self.fixture / '_data' / name)
        shutil.copyfile(ROOT / '_templates/service-options.css', self.fixture / '_templates/service-options.css')
        self.patches = [patch.object(module, 'ROOT', self.fixture)
                        for module in (options, customer_policies, public_content)]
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

    def test_six_complete_accessible_cards_use_existing_support_destinations(self):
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
                    path = ROOT / route.path.lstrip('/') / 'index.html'
                    self.assertTrue(path.is_file(), link['href'])
                    if route.fragment:
                        target = Markup(path.read_text())
                        self.assertIn(route.fragment, [a.get('id') for _, a in target.elements], link['href'])

    def test_single_source_edit_propagates_to_current_consumers_without_caching(self):
        def change(data):
            data['services']['custom-tailoring'].update(standardTurnaround='Fixture standard duration', expressTurnaround='Fixture express duration')
            data['charges'].update(expressPercent=31, afterHoursPercent=19, combinedPercent=50,
                                   afterHoursStart='18:15', afterHoursEnd='21:45')
        self.edit('customer-policy-facts.json', change)
        for department in ('custom-tailoring', 'suits'):
            markup = options.render(department)
            for value in ('Fixture standard duration', 'Fixture express duration', '31%', '19%', '50%', '18:15', '21:45'):
                self.assertIn(value, markup)
            for stale in ('35%', '25%', '60%', '17:00', '22:00'):
                self.assertNotIn(stale, markup)
        self.edit('customer-policy-facts.json', lambda data: data['services']['custom-tailoring'].update(standardTurnaround='Second source revision'))
        for department in ('custom-tailoring', 'suits'):
            self.assertIn('Second source revision', options.render(department))

    def test_service_timings_and_delivery_entitlements_stay_scoped(self):
        def change(data):
            for service in ('custom-tailoring', 'alterations', 'garment-care'):
                data['services'][service].update(standardTurnaround=service + ' standard fixture',
                                                  expressTurnaround=service + ' express fixture')
            data['texts']['policyCustomDelivery'] = 'Eligible custom-suit fixture delivery only. Full conditions remain required.'
            data['texts']['policyTransport'] = 'Alteration and care fixture transport only. Full conditions remain required.'
        self.edit('customer-policy-facts.json', change)
        for department in options.DEPARTMENTS:
            markup = options.render(department)
            service = 'custom-tailoring' if department == 'suits' else department
            for other in ('custom-tailoring', 'alterations', 'garment-care'):
                for priority in ('standard', 'express'):
                    marker = other + ' ' + priority + ' fixture'
                    self.assertEqual(marker in markup, other == service)
            custom = service == 'custom-tailoring'
            self.assertEqual('Eligible custom-suit fixture delivery only.' in markup, custom)
            self.assertEqual('Alteration and care fixture transport only.' in markup, not custom)
        self.assertNotIn('combined', options.configuration()['departments'])

    def test_public_projection_keeps_tariffs_hidden_and_obeys_surcharge_visibility(self):
        markup = unescape(options.render('alterations'))
        self.assertIn('separately quoted collection-and-return charge', markup)
        self.assertNotRegex(markup, r'\b[\d,]+\s+RWF\b')
        self.assertIn('35%', markup)
        self.edit('public-content-policy.json', lambda data: data.update(servicePricesVisible=True))
        self.assertIn('10,000 RWF total collection-and-return charge', options.render('alterations'))
        self.edit('public-content-policy.json', lambda data: data.update(serviceSurchargeRatesVisible=False))
        for department in options.DEPARTMENTS:
            markup = options.render(department)
            self.assertNotIn('%', markup)
            self.assertIn('requires an agreed quotation', markup)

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
        self.edit('service-options.json', lambda data: data['departments']['suits'].update(policyService='alterations'))
        with self.assertRaises(ValueError):
            options.render('suits')
        for ident in ('', 'Related', 'related" onclick="bad', '../related'):
            with self.assertRaises(ValueError):
                options.related_cards([{'destinationId': 'suits', 'description': 'Test'}], 'Related', ident)
        with self.assertRaises(ValueError):
            options.related_cards([{'destinationId': 'suits', 'description': 'Test'}] * 2, 'Related', 'related-safe')
        with self.assertRaises(ValueError):
            options.render('combined')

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
