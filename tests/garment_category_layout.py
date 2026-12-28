#!/usr/bin/env python3
"""One parameterized category build/metadata/publication preservation check."""
from pathlib import Path
import json
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from universal_quotation import catalogue
from site_seo import _Metadata
from terms_reader import EFFECTIVE_HTML_SHA256
import hashlib

subprocess.run([sys.executable, str(ROOT / 'scripts/build_garment_categories.py'), '--check'], check=True, cwd=ROOT)
model = catalogue()
titles, descriptions, matrix = set(), set(), []
for category in model['categories']:
    route = category['route']
    path = ROOT / route.strip('/') / 'index.html'
    text = path.read_text()
    meta = _Metadata(text)
    title = re.search(r'<title>(.*?)</title>', text)[1]
    description = meta.meta['description']
    assert title not in titles and description not in descriptions, route
    titles.add(title)
    descriptions.add(description)
    assert meta.canonicals == ['https://mrsewingfashion.com' + route], route
    assert len(re.findall(r'<h1\b', text)) == 1, route
    hero = re.search(r'<section class="p2-category-hero mensuits-pilot-intro"[\s\S]*?</section>', text)[0]
    assert not re.search(r'<(?:a|button)\b', hero), route
    assert text.count('data-quotation-context') == 1 and text.index('data-quotation-context') > text.index('id="designs"'), route
    assert 'data-service-launcher-anchor="mensuits-title"' in text, route
    assert len(re.findall(r'data-mensuits-faq=', text)) == 3, route
    for required in ['fabric-and-fit', 'completion-estimates', 'pricing', 'other-services', 'our-work']:
        assert 'id="' + required + '"' in text, (route, required)
    for ident in category['designIds']:
        design = next(d for d in model['designs'] if d['id'] == ident)
        assert text.count('data-design-id="' + ident + '"') == 1, (route, ident)
        assert 'data-quotation-view="' + ident + '"' in text and 'data-quotation-design="' + ident + '"' in text, (route, ident)
        assert design['images'][0]['src'] in text, (route, ident)
    fixtures = category.get('reviewFixtureIds', [])
    if fixtures:
        assert 'data-review-fixture-notice' in text and 'review samples cannot be added' in text, route
        for ident in fixtures:
            assert 'data-design-id="' + ident + '" data-review-fixture="true"' in text, (route, ident)
    # Real photos are always ahead of the preserved noncommercial drawings.
    if fixtures and category['designIds']:
        assert text.index('data-design-id="' + category['designIds'][0] + '"') < text.index('data-review-fixture="true"'), route
    image = meta.meta['og:image']
    assert meta.meta['twitter:image'] == image and meta.meta['og:title'] == meta.meta['twitter:title'], route
    local_image = ROOT / unquote(urlsplit(image).path).lstrip('/')
    assert local_image.is_file(), (route, image)
    if category['id'] in {'mens-suits', 'womens-suits', 'uniforms-group-orders'}:
        assert 'LOGO' not in image.upper() and int(meta.meta['og:image:width']) >= 900, route
        assert meta.meta['twitter:card'] == 'summary_large_image', route
    matrix.append({'category':category['name'], 'route':route, 'buildSEO':'PASS', 'approvedReferences':len(category['designIds']), 'reviewIllustrations':len(fixtures), 'social':'PASS' if category['designIds'] else 'HELD: approved representative photograph required', 'image':image})
assert hashlib.sha256((ROOT / 'terms-and-conditions/current/index.html').read_bytes()).hexdigest() == EFFECTIVE_HTML_SHA256
for script in ['seo_preservation.py', 'sitemap_discovery.py']:
    subprocess.run([sys.executable, str(ROOT / 'tests' / script)], check=True, cwd=ROOT)
print(json.dumps({'status':'PASS','categories':matrix,'frozenTerms':'PASS'}, indent=2))
