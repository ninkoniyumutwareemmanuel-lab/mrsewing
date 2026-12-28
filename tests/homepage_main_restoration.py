#!/usr/bin/env python3
"""Preserve the live homepage while applying the owner-approved Home-only update.

The 20 December homepage brief supersedes the exact eleven-section/H1
presentation hold. Existing content, visual sheets and customer safeguards stay.
No generation, submissions or external transports occur in these tests.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_homepage import render, Section
from homepage_content import render_sections, clothing_destinations
from homepage_galleries import collection_items
from site_seo import finalize
from universal_quotation import configuration

MAIN = 'd69023f5d6b1aa240696dbf98cb82517b0bc3964'


def original(path):
    return subprocess.check_output(['git', 'show', MAIN + ':' + path], cwd=ROOT, text=True)


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.sections, self.elements = [], []
        self.main, self.depth = False, 0
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag == 'main':
            self.main = True
        if tag == 'section' and self.main:
            if not self.depth:
                self.sections.append(attrs.get('id', 'hero'))
            self.depth += 1

    def handle_endtag(self, tag):
        if tag == 'section' and self.main:
            self.depth -= 1
        if tag == 'main':
            self.main = False


class MainHomepageRestorationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = render()
        cls.output = finalize(cls.source, ROOT / 'index.html')

    def test_original_sections_survive_the_authorized_homepage_addition(self):
        previous = Document(original('index.html')).sections
        current = Document(self.source).sections
        # Preserve every original substantive section in its existing order;
        # the sole added proof gallery belongs immediately after the hero.
        self.assertEqual(len(previous), 11)
        self.assertEqual(len(current), 12)
        self.assertEqual([ident for ident in current if ident in previous], previous)
        self.assertNotIn(current[1], previous)
        self.assertIn('Made by Mr Sewing', render_sections()['made_by_mr_sewing'])
        self.assertEqual(len(re.findall(r'<h1\b', self.output)), 1)
        self.assertIn('Your tailor', self.source)
        self.assertIn('in Kigali', self.source)
        self.assertIn('Custom suits and clothing, made to suit your design, style and measurements.', self.source)
        self.assertIn('Professional Tailoring &amp; Personal Service', self.source)
        self.assertNotIn('Tailored to Your Style', self.source)
        self.assertNotIn('p1-home-content', self.source)

    def test_original_visual_sheets_and_cascade_are_retained(self):
        sheets = ['homepage-galleries.css', 'homepage-tailoring.css', 'homepage-motion.css', 'homepage-phase1.css']
        offsets = []
        for name in sheets:
            source = original('_templates/' + name)
            # The current gallery sheet appends the approved reference-enquiry
            # action styling; the full Main visual system stays intact.
            self.assertTrue((ROOT / '_templates' / name).read_text().startswith(source))
            offsets.append(self.source.index(source))
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn('/* Shared approved Phase One', self.source)

    def test_four_services_extend_original_editorial_showcase(self):
        source = render_sections()['services']
        doc = Document(source)
        cards = [attrs for tag, attrs in doc.elements if tag == 'a' and attrs.get('data-service-card')]
        self.assertEqual([card['data-service-card'] for card in cards], ['custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting'])
        self.assertTrue(all('tailoring-primary-card' in card['class'] for card in cards))
        self.assertLess(source.index('<h2 id="services-title">'), source.index('tailoring-primary-grid'))
        self.assertLess(source.index('tailoring-primary-grid'), source.index('tailoring-photo-duo'))
        self.assertIn('href="/services/wedding-tailoring/"', source)
        self.assertLess(source.index('tailoring-primary-grid'), source.index('tailoring-feature-photo'))
        self.assertNotIn('p1-services-grid', source)

    def test_both_travelling_suit_galleries_use_current_eligible_sources(self):
        source = render_sections()['suit_collections']
        doc = Document(source)
        galleries = [attrs for tag, attrs in doc.elements if 'data-moving-gallery' in attrs]
        self.assertEqual(len(galleries), 2)
        for gender in ('men', 'women'):
            for item in collection_items(gender):
                self.assertIn('data-reference="' + item['id'] + '"', source)
        self.assertLess(source.index('women-gallery-heading'), source.index('home-clothing-destinations'))
        self.assertNotIn('data-quotation-design', source)  # Photos retain their original browsing behavior.

    def test_all_nine_destinations_are_projected_without_inventing_media(self):
        source = clothing_destinations()
        actual = [(attrs['data-home-clothing-category'], attrs['href']) for tag, attrs in Document(source).elements if attrs.get('data-home-clothing-category')]
        self.assertEqual(actual, [(item['id'], item['route']) for item in configuration()['categories']])
        self.assertEqual(len(actual), 9)
        self.assertNotIn('<img', source)
        # Saved selections are reached in the catalogue/design journey; Home
        # no longer repeats a separate basket invitation beside these links.
        self.assertNotIn('data-quotation-open="basket"', source)

    def test_support_and_current_legal_tracking_metadata_boundaries_survive(self):
        support = Section((ROOT / '_templates/homepage-sections.html').read_text(), 'section', ('id', 'customer-support'))
        support.feed(support.source)
        form = lambda source: re.search(r'<form\b[^>]*id="supportForm".*?</form>', source, re.S)[0]
        self.assertEqual(form(self.source), form(support.markup))
        self.assertEqual(self.source.count('id="supportForm"'), 1)
        self.assertNotIn('p1-support-disclosure', self.source)
        for asset in ('whatsapp-consent.js', 'customer-tracking.js', 'meta-event-adapter.js', 'quotation-bootstrap.js'):
            self.assertIn(asset, self.output)
        self.assertIn('data-service-experience="custom-tailoring"', self.output)
        self.assertIn('data-service-pricing', self.output)
        self.assertIn('href="https://mrsewingfashion.com/"', self.output)
        self.assertNotIn('We accept Mobile Money, Bank Transfer and Cryptocurrency', self.output)
        self.assertNotIn('{{', self.output)


if __name__ == '__main__':
    unittest.main()
