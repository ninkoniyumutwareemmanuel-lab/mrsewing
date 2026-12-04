#!/usr/bin/env python3
"""Shared information IA contracts, using temporary copies of approved sources.

The owner moved complete shared rules from the directory into dedicated pages.
These tests retain source propagation, tariff gates, eligibility, compatibility
anchors and fail-closed link/escaping coverage without freezing the old layout.
"""
from functools import partial
from html import escape
from html.parser import HTMLParser
import json
import re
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
        self.words = []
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
        self.words.append(data)
        for ident in self.section_stack:
            if ident:
                self.sections[ident].append(data)

    def attrs(self, tag):
        return [attrs for name, attrs in self.elements if name == tag]

    def text(self, ident=None):
        return ' '.join(self.sections[ident] if ident else self.words)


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
        item = patch.object(site_shell, 'hours_summary', partial(site_shell.hours_summary, root=self.fixture))
        item.start()
        self.addCleanup(item.stop)

    def edit(self, name, change):
        path = self.fixture / '_data' / name
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))

    def projections(self):
        return ''.join(information.render_destination(route) for route in
                       ('/payments/', '/benefits/', '/delivery-and-collection/'))

    def test_directory_retains_all_thirteen_topics_numeric_aliases_and_absolute_destinations(self):
        markup = information.render_hub()
        parsed = Markup(markup)
        ids = [attrs['id'] for _, attrs in parsed.elements if 'id' in attrs]
        topics = [row['id'] for row in information.configuration()['sections']]
        self.assertEqual(len(topics), 13)
        self.assertEqual(len(parsed.attrs('h1')), 1)
        self.assertEqual([attrs['id'] for attrs in parsed.attrs('h2')], topics)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(parsed.sections), set(topics))
        self.assertIn('Everything you need to know before ordering.', markup)
        self.assertFalse(parsed.attrs('form'))
        for fragment in [str(number) for number in range(1, 7)] + ['service-estimates']:
            self.assertEqual(ids.count(fragment), 1, fragment)
        for attrs in parsed.attrs('section'):
            if 'aria-labelledby' in attrs:
                self.assertIn(attrs['aria-labelledby'], ids)
        self.assertEqual([a['href'] for a in parsed.attrs('a')[:13]],
                         [information.destination(topic) for topic in topics])
        self.assertTrue(all(a['href'].startswith('/') and not a['href'].startswith('//')
                            for a in parsed.attrs('a')))
        # Universal commercial rules and service timelines do not become a
        # second document copied below the new directory.
        texts = public_content.public_texts(customer_policies.facts()['texts'])
        for key in ('policyDomesticPayment', 'policyFlexibleAdvance', 'policyCharges',
                    'policyTailoringTime', 'policyAlterationTime', 'policyCareTime'):
            self.assertNotIn(escape(texts[key]), markup)

    def test_complete_payment_rules_are_projected_once_in_their_dedicated_sections(self):
        markup = information.render_destination('/payments/')
        parsed = Markup(markup)
        texts = public_content.public_texts(customer_policies.facts()['texts'])
        used = []
        for section in information.dedicated_pages()['/payments/']['sections']:
            for key in section['policyKeys']:
                with self.subTest(section=section['id'], key=key):
                    self.assertIn(texts[key], parsed.text(section['id']))
                    self.assertEqual(markup.count(escape(texts[key])), 1)
                    used.append(key)
        self.assertEqual(len(used), len(set(used)))
        self.assertNotIn('{{', markup)
        self.assertIn('/terms-and-conditions/current/', markup)
        self.assertEqual(len(parsed.attrs('h1')), 1)

    def test_real_policy_edits_propagate_to_dedicated_pages_and_search_not_panels(self):
        for revision in ('First', 'Second'):
            changes = {
                'policyCharges': revision + ' fixture approved charges and exceptions.',
                'policyDomesticPayment': revision + ' fixture domestic payment stages.',
                'policyTransport': revision + ' fixture garment transport conditions.',
                'policyParentChild': revision + ' fixture approved family benefit.',
            }
            self.edit('customer-policy-facts.json', lambda data: data['texts'].update(changes))
            destinations = self.projections()
            answers = ' '.join(row['answer'] for row in information.search_entries())
            directory = information.render_hub()
            for text in changes.values():
                self.assertEqual(destinations.count(text), 1)
                self.assertIn(text, answers)
                self.assertNotIn(text, directory)
                for department in (*service_options.DEPARTMENTS, 'mobile-fitting', 'vip'):
                    self.assertNotIn(text, information.service_panel(department))
            if revision == 'Second':
                self.assertNotIn('First fixture', destinations)
                self.assertNotIn('First fixture', answers)

    def test_public_tariff_projection_preserves_surcharges_payments_and_eligibility(self):
        before = (self.fixture / '_data/customer-policy-facts.json').read_bytes()
        for visible in (False, True, False):
            self.edit('public-content-policy.json', lambda data: data.update(servicePricesVisible=visible))
            markup = self.projections()
            answers = ' '.join(row['answer'] for row in information.search_entries())
            for output in (markup, answers):
                for value in ('35%', '25%', '60%', '70%', '30%', '100%'):
                    self.assertIn(value, output)
                self.assertIn('not compounded', output)
                self.assertIn('individually agreed VIP quotation', output)
                self.assertIn('follow-up collection and delivery transport is customer-paid', output.lower())
                if not visible:
                    commission = format(customer_policies.facts()['programmes']['referral']['commissionPerQualifyingSuitRwf'], ',') + ' RWF'
                    self.assertLessEqual(set(re.findall(r'\b[\d,]+\s+RWF\b', output)), {commission}, 'Hidden service tariffs must not leak; the approved referrer benefit is not a service tariff.')
            if visible:
                for value in ('10,000 RWF', '5,000 RWF'):
                    self.assertIn(value, answers)
                self.assertNotIn('35,000 RWF', answers)
                self.assertNotIn('50,000 RWF', answers)
                self.assertIn('no separate task or personnel surcharge', answers)
        self.assertEqual((self.fixture / '_data/customer-policy-facts.json').read_bytes(), before)

    def test_service_estimate_directory_and_transport_preserve_exact_scopes(self):
        directory = Markup(information.render_hub())
        estimates = directory.text('service-estimates')
        for value in ('1–3 weeks', '12–15 working hours', 'approximately 3 days'):
            self.assertNotIn(value, estimates)
        estimate_links = [attrs['href'] for attrs in directory.attrs('a')]
        for route in ('/services/custom-tailoring/#tailoring-conditions', '/suits/#suit-production',
                      '/services/alterations/#service-info-timing', '/services/garment-care/#service-info-timing'):
            self.assertIn(route, estimate_links)
        # No loss of exact approved scope in the service authorities used by
        # each service renderer, even though the directory is now concise.
        texts = public_content.public_texts(customer_policies.facts()['texts'])
        for service, phrase in (('custom-tailoring','1–3 weeks'), ('alterations','12–15 working hours'),
                               ('garment-care','approximately 3 days')):
            key = customer_policies.facts()['services'][service]['timingTextKey']
            self.assertIn(phrase, texts[key])
        delivery = Markup(information.render_destination('/delivery-and-collection/')).text()
        for phrase in ('eligible custom-suit packages', 'does not automatically apply to Alterations or Garment Care',
                       'The same order combining alterations and cleaning is not charged twice',
                       'professional visits', 'no nationwide delivery price is implied',
                       'full payment is still required before release'):
            self.assertIn(phrase, delivery)
        self.assertNotIn('follow-up collection and delivery transport is customer-paid', delivery.lower())
        benefits = Markup(information.render_destination('/benefits/')).text()
        self.assertIn('follow-up collection and delivery transport is customer-paid', benefits.lower())
        self.assertIn('no universal overnight percentage', Markup(information.render_destination('/payments/')).text())

    def test_standard_advance_exception_preserves_startpoint_express_and_service_exclusions(self):
        payment = Markup(information.render_destination('/payments/')).text()
        for phrase in ('not an automatic entitlement', 'three calendar days of the initial payment',
                       'not available for Express orders',
                       'does not automatically apply to international orders, mobile assistance, consultations or VIP',
                       'does not itself mean cancellation or forfeiture',
                       'Payment screenshots alone do not establish receipt'):
            self.assertIn(phrase, payment)
        notice = information.tailoring_payment_notice()
        for phrase in ('70%', '30%', 'individually approved advance below 70%',
                       'operational and financial feasibility', 'three calendar days of the initial payment',
                       'Express is excluded'):
            self.assertIn(phrase, notice)
        self.assertIn('href="/payments/#advance"', notice)
        self.assertNotIn('Flexible Advance Payment', notice)

    def test_existing_request_confirmation_and_support_sources_are_not_discarded(self):
        release = json.loads((self.fixture / '_data/customer-release.json').read_text())
        standard = ' '.join(p for row in release['pages']['/customer-information/']['sections']
                            if row['id'] in {'1','2'} for p in row['paragraphs'])
        for phrase in ('Sending a request or choosing a design does not confirm production, payment or availability',
                       'Standard order-confirmation target: 24 hours', 'Express order-confirmation target: 2 hours',
                       'confirmation targets, not garment-completion promises'):
            self.assertIn(phrase, standard)
        support = ' '.join(p for row in release['pages']['/customer-support/']['sections'] for p in row['paragraphs'])
        for phrase in ('Monday–Friday', 'excluding Rwandan public holidays', '24 support working hours',
                       'not a completion guarantee or refund-payment deadline', 'live tracking'):
            self.assertIn(phrase, support)
        self.assertEqual(information.destination('standard'), '/our-process/')
        self.assertEqual(information.destination('contact'), '/customer-support/')
        acknowledgement = customer_policies.facts()['texts']['policySubmissionConfirmation']
        self.assertIn('does not establish staff inbox receipt or completed human review', acknowledgement)

    def test_hours_search_still_uses_shared_business_authority_and_points_to_contact(self):
        self.edit('business.json', lambda data: data.update(
            openingHoursSpecification=[{'dayOfWeek': ['https://schema.org/Monday', 'https://schema.org/Wednesday']}]))
        self.edit('business-hours.json', lambda data: data.update(
            regularOpen='08:15', regularClose='16:45', umugandaOpen='13:15', umugandaClose='16:15'))
        hours = next(row for row in information.search_entries() if row['id'] == 'service-information-hours')
        self.assertIn('Mon, Wed 08:15–16:45', hours['answer'])
        self.assertIn('Umuganda: 13:15–16:15 by advance appointment', hours['answer'])
        self.assertIn('Sunday: by appointment only', hours['answer'])
        self.assertIn('(Kigali time)', hours['answer'])
        self.assertEqual(hours['url'], '/contact/#hours-heading')

    def test_suit_benefits_still_derive_from_existing_helper_in_page_and_search(self):
        self.edit('customer-policy-facts.json', lambda data: data['texts'].update(
            policyAllSuitBenefits='Independent stale benefit copy fixture.'))
        with patch.object(suit_pricing, 'all_benefits', return_value='Current suit benefit authority fixture.'):
            markup = information.render_destination('/benefits/')
            self.assertIn('Current suit benefit authority fixture.', markup)
            self.assertNotIn('Independent stale benefit copy fixture.', markup)
            self.assertIn('Current suit benefit authority fixture.', next(
                row['answer'] for row in information.search_entries() if row['id'] == 'service-information-benefits'))

    def test_search_and_contextual_links_share_the_same_destination_authority(self):
        config = information.configuration()
        rows = information.search_entries()
        self.assertEqual([row['question'] for row in rows], [row['title'] for row in config['sections']])
        self.assertEqual(len({row['id'] for row in rows}), 13)
        for row, section in zip(rows, config['sections']):
            self.assertEqual(row['url'], information.destination(section['id']))
            self.assertEqual(row['source'], 'https://mrsewingfashion.com' + row['url'])
            self.assertTrue(row['answer'].strip())
            self.assertEqual(row['topic'], 'Service Information & Options')
        self.assertEqual([a['href'] for a in Markup(information.links()).attrs('a')],
                         ['/our-process/', '/payments/#express', '/payments/', '/delivery-and-collection/'])
        self.assertIn('/guides/fabrics/', information.links(topics=['fabric']))
        with self.assertRaises(ValueError):
            information.anchor_link('nonexistent', 'Missing topic')

    def test_service_panels_are_scoped_native_disclosures_with_lazy_authoritative_topics(self):
        from service_experience import topic_model, topic_content
        allowed = {'custom-tailoring','suits','alterations','garment-care','mobile-fitting','vip'}
        full = customer_policies.facts()['texts']['policyDomesticPayment']
        for department in allowed:
            markup = information.service_layout(department, '<section><h2>Own service details</h2></section>')
            parsed = Markup(markup)
            self.assertEqual(len(parsed.attrs('details')), 1)
            self.assertEqual(len(parsed.attrs('summary')), 1)
            self.assertNotIn('open', parsed.attrs('details')[0])
            self.assertIn('Everything you need to know before ordering.', markup)
            self.assertLess(markup.index('class="mr-service-tools"'), markup.index('class="service-information-main"'))
            self.assertEqual(len(parsed.attrs('dialog')), 1)
            self.assertEqual(parsed.attrs('dialog')[0]['id'], 'mrServiceInformation')
            self.assertEqual(markup.count('data-service-experience="' + department + '"'), 1)
            hrefs = [a['href'] for a in parsed.attrs('a')]
            self.assertIn('/payments/', hrefs)
            # Privacy/Refund/Terms are subdocuments inside the same Policies
            # panel; effective Terms remains the shared contextual reader.
            policy_topic = topic_content('policies')
            self.assertIn('href="/terms-and-conditions/current/"', policy_topic)
            self.assertIn('href="/refund-policy/" data-service-topic="refund"', policy_topic)
            self.assertIn('href="/privacy-policy/" data-service-topic="privacy"', policy_topic)
            self.assertIn('/benefits/', hrefs)
            topics = {row['id']: row for row in topic_model(department)}
            self.assertTrue({'payments', 'benefits', 'delivery', 'onsite', 'policies', 'privacy', 'refund', 'faq'} <= topics.keys())
            self.assertEqual('fabric' in topics, department in {'custom-tailoring', 'suits'})
            for key, row in topics.items():
                self.assertEqual(row['asset'], '/assets/service-information/' + key + '.json')
            self.assertNotIn(full, Markup(markup).text())
            self.assertFalse(parsed.attrs('form'))
        with self.assertRaises(ValueError):
            information.service_panel('not-an-approved-service')

    def test_untrusted_editorial_policy_and_link_text_is_escaped(self):
        dangerous = '<img src=x onerror="alert(1)"> & \' fixture'
        self.edit('service-information-hub.json', lambda data: (
            data.update(title=dangerous, description=dangerous),
            data['sections'][0].update(title=dangerous, description=dangerous),
            data['sections'][3].update(links=[['/safe/?q="quoted"&x=1', dangerous]])))
        self.edit('customer-policy-facts.json', lambda data: data['texts'].update(policyCharges=dangerous))
        for markup in (information.render_hub(), information.render_destination('/payments/')):
            self.assertIn(escape(dangerous), markup)
            self.assertNotIn('<img', markup)
            self.assertFalse(Markup(markup).attrs('img'))
        self.assertIn('href="/safe/?q=&quot;quoted&quot;&amp;x=1"', information.render_hub())
        self.assertIn(escape(dangerous), information.anchor_link('standard', dangerous))

    def test_unsafe_topic_destinations_and_link_overrides_fail_closed(self):
        path = self.fixture / '_data/service-information-hub.json'
        original = path.read_text()
        for field in ('destination', 'links'):
            for value in ('https://example.invalid/', '//example.invalid/', 'javascript:alert(1)',
                          '/\\example.invalid/', '/%5cexample.invalid/', '/%2fexample.invalid/',
                          '/safe/../escape/', '/safe/%2e%2e/escape/', '/safe\n/escape/', '/safe/%00bad/'):
                path.write_text(original)
                self.edit('service-information-hub.json', lambda data: data['sections'][3].update(
                    **({field:value} if field=='destination' else {field:[[value, 'Unsafe']]})))
                with self.subTest(field=field,value=value), self.assertRaises(ValueError):
                    information.render_hub()

    def test_unsupported_schema_or_colliding_compatibility_ids_fail_closed(self):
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
            lambda data: data['sections'][0].update(legacyAnchors=['1','1']),
            lambda data: data['sections'][0].update(legacyAnchors=['3']),
        ]
        for index, change in enumerate(changes):
            path.write_text(original)
            self.edit('service-information-hub.json', change)
            with self.subTest(change=index), self.assertRaises(ValueError):
                information.render_hub()

    def test_new_dedicated_routes_ids_and_panel_scopes_fail_closed(self):
        path = self.fixture / '_data/service-information-hub.json'
        original = path.read_text()
        changes = [
            lambda data: data['dedicatedPages'].update({'javascript:alert(1)': data['dedicatedPages']['/payments/']}),
            lambda data: data['dedicatedPages'].update({'/unsafe/?q=x': data['dedicatedPages']['/payments/']}),
            lambda data: data['dedicatedPages']['/payments/']['sections'][0].update(id='standard" onclick="bad'),
            lambda data: data['dedicatedPages']['/payments/']['sections'][0].update(id='express'),
            lambda data: data['panelTopics'][0].update(topic='unrecognized'),
            lambda data: data['panelTopics'][0].update(services=['not-an-approved-service']),
        ]
        for index, change in enumerate(changes):
            path.write_text(original)
            self.edit('service-information-hub.json', change)
            with self.subTest(change=index), self.assertRaises(ValueError):
                information.configuration()

    def test_legacy_information_section_ids_cannot_inject_html_attributes(self):
        dangerous = 'old" onclick="alert(1)'
        self.edit('customer-release.json', lambda data: data['pages']['/benefits/']['sections'][0].update(id=dangerous))
        with self.assertRaises(ValueError):
            information.render_destination('/benefits/')

    def test_editorial_config_owns_no_independent_numeric_commercial_schedule(self):
        source = information.configuration()
        content = json.dumps({key:value for key,value in source.items() if key!='schemaVersion'})
        self.assertNotRegex(content, r'\b[\d,]+\s+RWF\b|\d+%')
        for key in ('standardTurnaround','expressTurnaround','expressPercent','priceRwf'):
            self.assertNotIn(key,content)


if __name__ == '__main__':
    unittest.main()
