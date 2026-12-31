#!/usr/bin/env python3
"""Temporary Shop navigation/indexing hold with intact development contracts."""
from pathlib import Path
import json
import hashlib
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from shop_release_hold import settings, public_navigation, public_page_navigation, holding_page, http_headers, private_review_navigation
from custom_tailoring import component
from prepare_release_candidate import projection
from homepage_content import render_sections
from html import unescape
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit


class ShopReleasePreparationTests(unittest.TestCase):
    def test_shop_hold_survives_owner_approved_main_home_restoration(self):
        self.assertFalse(settings()['publicNavigation'])
        self.assertTrue(private_review_navigation())
        self.assertIn('/shop/', component('header'))
        for source in [component('header'), component('footer'),
                       (ROOT / 'header.html').read_text(), (ROOT / 'footer.html').read_text()]:
            self.assertNotRegex(public_page_navigation(source), r'''<a\b[^>]*href=["']/shop(?:/|["'])''')
        probe = '<header><ul><li><a href="/shop/">Shop <span>More</span></a></li><li><a href="/contact/">Contact Us</a></li></ul></header>'
        self.assertEqual(public_page_navigation(probe), '<header><ul><li><a href="/contact/">Contact Us</a></li></ul></header>')
        self.assertNotIn('/shop/', public_navigation('<a class="button" href="https://mrsewingfashion.com/shop/">Shop</a>'))
        masthead = '<header class="shop-masthead"><a href="/shop/">Home</a></header>'
        self.assertEqual(public_page_navigation(masthead), masthead)
        # Verified V20 photo-first hero replaces the earlier Main-acquisition
        # composition. Retain its exact approved copy, photo provenance and
        # gallery action while still excluding every Shop navigation link.
        current = render_sections()['hero']
        plain = lambda source: ' '.join(unescape(re.sub(r'<[^>]+>', ' ', source)).split())
        copy=json.loads((ROOT / '_data/homepage-content.json').read_text())['hero']
        self.assertEqual(copy['title'], 'Your tailor')
        self.assertEqual(copy['emphasis'], 'in Kigali')
        self.assertEqual(copy['description'], 'Custom suits and clothing, made to suit your design, style and measurements.')
        self.assertIn(copy['title'], plain(current))
        self.assertIn(copy['description'], plain(current))
        self.assertNotIn('/shop/', current)
        class Hero(HTMLParser):
            def __init__(self, source):
                super().__init__(); self.images=[]; self.links=[]; self.feed(source)
            def handle_starttag(self, tag, attrs):
                item=dict(attrs)
                if tag=='img': self.images.append(item)
                if tag=='a':
                    url=urlsplit(item['href'])
                    self.links.append((url.path,parse_qs(url.query),url.fragment,item.get('class')))
        hero=Hero(current)
        self.assertEqual(len(hero.images),1)
        self.assertEqual(hero.images[0]['src'],'assets/homepage-photo-first/tailor-at-work-1600.webp')
        self.assertIn('not a photograph of the Mr Sewing workshop',hero.images[0]['alt'])
        self.assertEqual([(item[0],item[1],item[2]) for item in hero.links], [
            ('/collections/', {}, '')])
        self.assertIn('Explore Gallery', plain(current))

    def test_sitemap_and_all_direct_staging_pages_are_excluded(self):
        urls = [node.text for node in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        self.assertFalse(any('/shop/' in url for url in urls))
        intents = json.loads((ROOT / '_data/seo-search-intent.json').read_text())
        held = intents['temporarilyExcludedPages']['pages']
        self.assertEqual(len(held), 7)
        self.assertTrue(all(row['route'].startswith('/shop/') for row in held))
        self.assertFalse(any(row['route'].startswith('/shop/') for row in intents['pages']))
        pages = list((ROOT / 'shop').rglob('index.html'))
        self.assertGreater(len(pages), 20)
        for path in pages:
            html = path.read_text()
            self.assertRegex(html, r'<meta name="robots" content="noindex[, ]')
        self.assertIn('/shop/*\n  X-Robots-Tag: noindex, follow', (ROOT / '_headers').read_text())
        self.assertNotIn('Disallow: /shop', (ROOT / 'robots.txt').read_text())
        self.assertIn('/shop/*', http_headers())
        excluded = {'_templates', '_data', '_media', 'scripts', 'tests', 'docs', 'functions', 'artifacts', 'node_modules'}
        for path in ROOT.rglob('*.html'):
            relative = path.relative_to(ROOT)
            if any(part.startswith('.') or part in excluded for part in relative.parts):
                continue
            source = path.read_text()
            if not private_review_navigation():
                self.assertEqual(public_page_navigation(source), source, 'Prominent Shop navigation remains: ' + str(relative))
        produced, _ = projection(mode='production')
        for name, value in produced.items():
            if name.endswith('.html'):
                self.assertEqual(public_page_navigation(value.decode()), value.decode(), 'Production Shop navigation remains: '+name)

    def test_production_uses_only_holding_views_at_existing_urls(self):
        files, _ = projection()
        existing = {str(path.relative_to(ROOT)) for path in (ROOT / 'shop').rglob('index.html')}
        self.assertTrue(existing.issubset(files))
        for name in existing:
            source = files[name].decode()
            self.assertIn('The online Shop is temporarily unavailable.', source)
            self.assertIn('name="robots" content="noindex, follow"', source)
            self.assertIn('href="https://mrsewingfashion.com/' + name.removesuffix('index.html') + '"', source)
            self.assertNotIn('<form', source)
            self.assertNotIn('data-shop-whatsapp', source)
            self.assertNotIn('data-commerce-form', source)
            self.assertNotIn('"@type":"Product"', source)
            self.assertIn('href="/services/custom-tailoring/"', source)
            self.assertIn('href="/contact/"', source)
        staged, _ = projection(mode='staging')
        self.assertIn('data-shop-whatsapp-form', staged['shop/sky-blue-elegance-suit/index.html'].decode())

    def test_authorized_owned_email_fix_preserves_other_shop_receiving_rules(self):
        # TECH-005 authorized email parity. The later independently verified
        # immutable-consent successor also authorizes the exact consent
        # validation and terms-review response changes. Pin the ENTIRE handler
        # to that explicitly approved immutable commit, not a moving branch.
        # This protects email checks, referral/stock/price/provider rules and
        # every non-consent byte more strictly than the old partial comparisons.
        current = (ROOT / 'functions/_lib/shop-handler.js').read_bytes()
        approved = subprocess.check_output([
            'git', 'show',
            '33225a657b8fda83badf284aea87f91240fe6458:functions/_lib/shop-handler.js'
        ], cwd=ROOT)
        self.assertEqual(current, approved)

    def test_existing_shop_data_and_receiving_functions_remain(self):
        for name in ['_data/shop-products.json', '_data/shop-public-enquiries.json', 'functions/api/shop-request.js',
                     'functions/_lib/shop-runtime.js', 'functions/shop/[[path]].js']:
            self.assertEqual((ROOT / name).read_bytes(), subprocess.check_output(['git', 'show', '7808a5a1:' + name], cwd=ROOT), name)
        terms = 'terms-and-conditions/current/index.html'
        legal_body = lambda source: re.search(r'<main\b[^>]*>(.*?)</main>', source, re.S)[1]
        # The owner subsequently approved four exact timing/quantity Terms
        # changes, prospectively only. Verify the current legal body against
        # that immutable approved revision, and KEEP the previous historical-
        # body comparison against the immutable preserved agreement.
        self.assertEqual(legal_body((ROOT / terms).read_text()), legal_body(subprocess.check_output([
            'git', 'show', 'd08de60a23900dbb2b05b71d4f8755a62b0b146f:' + terms
        ], cwd=ROOT, text=True)))
        registry = json.loads((ROOT / '_data/effective-terms.json').read_text())
        self.assertTrue(registry['prospectiveOnly'])
        prior = next(doc for doc in registry['historical'] if doc['id'] == 'general-2026-11-05-r6')
        archived = (ROOT / prior['archiveRoute'].lstrip('/')).read_bytes()
        self.assertEqual(hashlib.sha256(archived).hexdigest(), 'fe399bcc00e0bbec9409bb0228a6f50cc4f9c873d13be4fbeb05ba903b00165e')
        self.assertEqual(prior['sha256'], hashlib.sha256(archived).hexdigest())
        self.assertEqual(legal_body(archived.decode()), legal_body(subprocess.check_output([
            'git', 'show', '7808a5a1d96389a40b925b87f4172974ba41704f:' + terms
        ], cwd=ROOT, text=True)))
        for route in ['https://example.invalid/shop/', '/shop/../contact/', '/shop/?a=b', '//shop/']:
            with self.assertRaises(ValueError):
                holding_page(route)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / '_data').mkdir()
            (root / '_data/shop-release.json').write_text(json.dumps({'publicNavigation': 'false'}))
            with self.assertRaises(ValueError):
                settings(root)


if __name__ == '__main__':
    unittest.main()
