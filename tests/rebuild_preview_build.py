#!/usr/bin/env python3
"""Preview-only projection/generation fixtures; no credentials or deploy calls."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('rebuild_preview_builder', ROOT / 'scripts/build_rebuild_preview.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class RebuildPreviewBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / '_data').mkdir()
        (self.root / '_templates').mkdir()
        shutil.copyfile(ROOT / '_templates/rebuild-preview-worker.js', self.root / '_templates/rebuild-preview-worker.js')
        self.settings = json.loads((ROOT / '_data/rebuild-preview.json').read_text())
        self.save()

    def save(self):
        (self.root / '_data/rebuild-preview.json').write_text(json.dumps(self.settings))

    def tearDown(self):
        self.temp.cleanup()

    def test_root_worker_allowlist_excludes_hosting_source_and_uses_safe_projections(self):
        (self.root / 'index.html').write_text('<h1>Home</h1>')
        (self.root / 'robots.txt').write_text('Allow: /')
        files = {'index.html': b'<h1>Home</h1>', 'terms-and-conditions/index.html': b'<h1>Effective terms</h1>', 'robots.txt': b'Allow: /', '_headers': b'host rules', '_redirects': b'alias rules', '.nojekyll': b''}
        with patch('terms_reader.production_terms_html',return_value='<h1>Effective terms</h1>'):
            result = tool.outputs(self.root, branch='phase1/customer-journey-repairs', projection_fn=lambda **_: (files, []))
        self.assertEqual(set(p.name for p in result), {'_worker.js', '_routes.json'})
        worker = result[self.root / '_worker.js']
        self.assertIn('Effective terms', worker)
        self.assertNotIn('host rules', worker)
        self.assertNotIn('alias rules', worker)
        self.assertIn('"index.html":{"type":"text/html; charset=utf-8"}', worker)
        self.assertEqual(json.loads(result[self.root / '_routes.json']), {'version': 1, 'include': ['/*'], 'exclude': []})

    def test_private_shop_keeps_review_reader_effective_compatibility_and_document_hold(self):
        files={'shop/index.html':b'<h1>Approved enquiry display</h1>',
               'terms-and-conditions/index.html':b'Review PDF reader',
               'terms-and-conditions/current/index.html':b'Effective HTML terms',
               'assets/policy-documents/held/manifest.json':b'{}',
               'held.pdf':b'held PDF bytes'}
        modes=[]
        def projection(**kwargs):
            modes.append(kwargs['mode'])
            return dict(files),[]
        self.settings['shopReviewEnabled']=True
        self.save()
        with patch('terms_reader.production_terms_html',side_effect=AssertionError('Private presentation must not be replaced by production Terms')):
            worker=tool.outputs(self.root,branch='phase1/customer-journey-repairs',projection_fn=projection)[self.root/'_worker.js']
        self.assertEqual(modes,['staging'])
        self.assertIn('Approved enquiry display',worker)
        self.assertIn('Effective HTML terms',worker)
        self.assertIn('Review PDF reader',worker)
        config=json.loads(worker.split('const CONFIG = ',1)[1].split(';\n',1)[0])
        self.assertEqual(config['overrides']['terms-and-conditions/index.html'],'Review PDF reader')
        self.assertEqual(config['overrides']['terms-and-conditions/current/index.html'],'Effective HTML terms')
        self.assertNotIn('held.pdf',worker)
        self.assertNotIn('policy-documents/held',worker)

    def test_registered_review_pdf_and_all_page_images_are_authenticated_assets(self):
        from terms_reader import review_asset_paths, received_version, page_manifest
        worker=tool.outputs(ROOT,branch='phase1/customer-journey-repairs')[ROOT/'_worker.js']
        config=json.loads(worker.split('const CONFIG = ',1)[1].split(';\n',1)[0])
        entry=received_version()
        expected=review_asset_paths()
        self.assertEqual(len(expected),1+entry['technicalInspection']['pages'])
        self.assertEqual(expected,{entry['publishedPath'].lstrip('/')} |
                         {item['path'].lstrip('/') for item in page_manifest(entry)['pages']})
        actual={name for name in config['assets']
                if name.lower().endswith('.pdf') or name.startswith('assets/policy-documents/')}
        self.assertEqual(actual,expected,'Only the validated review document and page images may be served')
        self.assertIn('terms-and-conditions/review/index.html',config['assets'])
        self.assertEqual(config['assets'][entry['publishedPath'].lstrip('/')]['type'],'application/pdf')
        for item in page_manifest(entry)['pages']:
            self.assertEqual(config['assets'][item['path'].lstrip('/')]['type'],'image/png')
        self.assertEqual(config['deniedHosts'],['main.mrsewing-staging.pages.dev','mrsewingfashion.com','www.mrsewingfashion.com'])
        self.assertIn("const COOKIE = '__Host-ms-preview'",worker)
        self.assertIn("const SESSION_PATH = '/__preview/session'",worker)
        for guard in ("form-action 'none'","connect-src 'self'","object-src 'none'",
                      'private, no-store','noindex, nofollow, noarchive, nosnippet'):
            self.assertIn(guard,worker)

    def test_incomplete_review_projection_fails_closed(self):
        self.settings['shopReviewEnabled']=True
        self.save()
        files={'terms-and-conditions/review/index.html':b'Protected review',
               'assets/policy-documents/terms-and-conditions/1.2.pdf':b'Fixture PDF'}
        expected=frozenset({'assets/policy-documents/terms-and-conditions/1.2.pdf',
                            'assets/policy-documents/terms-and-conditions/pages/1.2-01.png'})
        with patch('terms_reader.review_asset_paths',return_value=expected):
            with self.assertRaisesRegex(ValueError,'Protected Terms review dependencies missing'):
                tool.outputs(self.root,branch='phase1/customer-journey-repairs',projection_fn=lambda **_: (files,[]))

    def test_main_unrelated_project_and_enquiry_activation_rejected(self):
        for branch in ('main', 'release/unapproved', 'detached'):
            with self.subTest(branch=branch), self.assertRaises(ValueError):
                tool.outputs(self.root, branch=branch)
        for key, value in [('project', 'mrsewingfashion'), ('submissionsEnabled', True), ('trackingEnabled', True), ('tokenSha256', 'not-a-hash')]:
            invalid = dict(self.settings, **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                tool.validate(invalid, 'phase1/customer-journey-repairs')

    def test_absent_config_is_noop(self):
        (self.root / '_data/rebuild-preview.json').unlink()
        self.assertEqual(tool.outputs(self.root, branch='main'), {})


if __name__ == '__main__':
    unittest.main()
