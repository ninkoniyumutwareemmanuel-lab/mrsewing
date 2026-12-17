"""Verify route-selected assets in memory; this test never writes generated files."""
from html.parser import HTMLParser
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import legacy_selection_loading as loading


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.scripts = []
        self.styles = []
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == 'script':
            self.scripts.append(attributes)
        elif tag == 'link':
            self.styles.append(attributes)


class LegacySelectionLoadingTests(unittest.TestCase):
    def test_finalizer_replaces_old_bundle_tags_without_duplicates(self):
        import site_seo
        # Image scheduling has separate source tests. Isolate this injection
        # contract while reading retained generated pages without changing them.
        with patch.dict(sys.modules, {'image_scheduling': types.SimpleNamespace(finalize=lambda source, route=None: source)}):
            for name, expected in [
                ('mensuits/index.html', 1),
                ('request/index.html', 4),
                ('services/custom-tailoring/index.html', 2),
                ('services/custom-tailoring/fabric/index.html', 3),
                ('services/custom-tailoring/selected-designs/index.html', 1),
                ('guides/fabrics/index.html', 3),
            ]:
                with self.subTest(name=name):
                    source = (ROOT / name).read_text()
                    for _ in range(2):
                        source = site_seo.finalize(source, ROOT / name)
                        tags = Tags(source)
                        modules = [tag for tag in tags.scripts if 'data-mr-selection-module' in tag]
                        styles = [tag for tag in tags.styles if 'data-mr-selection-style' in tag]
                        self.assertEqual(len(modules), expected)
                        self.assertEqual(len(styles), 1)
                        self.assertEqual(source.count('id="designSelectionData"'), 1)
                        self.assertEqual(sum(tag.get('src', '').startswith('/assets/design-selections.js')
                                             for tag in tags.scripts), 1)

    def test_route_dependency_order_and_receiving_page_styles(self):
        for route, source, modules, style in [
            ('/mensuits/', '', [], 'design-selections-shell'),
            ('/collections/', '', [], 'design-selections-shell'),
            ('/collections/designs/white-suit/', '', [], 'design-selections-shell'),
            ('/our-work/project/', '', [], 'design-selections-shell'),
            ('/services/custom-tailoring/', '', ['express-enquiry'], 'design-selections-shell'),
            ('/services/custom-tailoring/selected-designs/', '', [], 'design-selections'),
            ('/services/custom-tailoring/fabric/', '<form id="fabricChoiceForm">',
             ['fabric-journey', 'selected-suit-quote'], 'design-selections'),
            ('/guides/fabrics/', '', ['fabric-journey', 'selected-suit-quote'], 'design-selections'),
            ('/guides/fabrics/wool/', '', ['fabric-journey', 'selected-suit-quote'], 'design-selections'),
            ('/request/', '<form id="customerRequestForm">',
             ['selected-suit-quote', 'quotation-arrangements', 'express-enquiry'], 'design-selections'),
            ('/services/custom-tailoring/special-order/', '<form id="customerRequestForm">',
             ['selected-suit-quote', 'quotation-arrangements', 'express-enquiry'], 'design-selections'),
        ]:
            with self.subTest(route=route):
                tags = Tags(loading.tags(route, source))
                self.assertEqual([tag['src'].split('?')[0] for tag in tags.scripts],
                                 ['/assets/' + name + '.js' for name in ['design-selections', *modules]])
                self.assertTrue(all('defer' in tag and 'async' not in tag for tag in tags.scripts))
                self.assertTrue(all('data-mr-selection-module' in tag for tag in tags.scripts))
                self.assertEqual(len(tags.styles), 1)
                self.assertEqual(tags.styles[0]['href'].split('?')[0], '/assets/' + style + '.css')
                self.assertEqual(tags.styles[0]['rel'], 'stylesheet')
                self.assertNotIn('media', tags.styles[0])
                self.assertTrue(all(loading.VERSION in tag.get('src', tag.get('href', ''))
                                    for tag in [*tags.scripts, *tags.styles]))

    def test_existing_controllers_and_receiving_styles_are_preserved(self):
        assets = loading.assets()
        template = lambda name: (ROOT / '_templates' / name).read_text()
        self.assertEqual(assets[ROOT / 'assets/design-selections.js'], '\n'.join(
            template(name + '.js') for name in loading.CORE))
        for name in loading.MODULES:
            with self.subTest(name=name):
                self.assertEqual(assets[ROOT / ('assets/' + name + '.js')], template(name + '.js'))
        self.assertEqual(assets[ROOT / 'assets/design-selections.css'], '\n'.join(
            template(name + '.css') for name in loading.STYLES))
        self.assertEqual(assets[ROOT / 'assets/tailoring-request-dialog.css'],
                         template('tailoring-request-dialog.css'))
        for name in ['fabric-journey', 'selected-suit-quote', 'quotation-arrangements',
                     'express-enquiry', 'tailoring-request-dialog']:
            self.assertNotIn(template(name + '.js'), assets[ROOT / 'assets/design-selections.js'])

    def test_shell_preserves_initial_browsing_controls(self):
        full = (ROOT / '_templates/design-selections.css').read_text()
        shell = (ROOT / '_templates/design-selections-shell.css').read_text()
        self.assertIn(full.split('.batch-design-summary article,')[0].strip(), shell)
        for rule in ['html.has-selected-designs body{padding-bottom:110px}',
                     'html.has-selected-designs{scroll-padding-bottom:110px}',
                     'html.has-selected-designs :focus{scroll-margin-bottom:110px}']:
            self.assertIn(rule, full)
            self.assertIn(rule, shell)
        responsive = '@media(max-width:430px){.selected-design-bar{padding:8px 12px;gap:10px}.selected-design-bar>span:first-child{font-size:11px}.selected-design-bar>span:last-child{font-size:12px}}'
        self.assertIn(responsive, shell)
        self.assertIn(responsive.replace('padding:8px 12px;gap:10px',
                                         'padding:8px 12px}.selected-design-bar{gap:10px'), full)
        resume = '.tailoring-resume-request{margin:16px 0;min-height:44px}'
        self.assertIn(resume, shell)
        self.assertIn(resume, (ROOT / '_templates/tailoring-request-dialog.css').read_text())


if __name__ == '__main__':
    unittest.main()
