#!/usr/bin/env python3
"""Verify the preparation artifact without publishing or changing business data."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from prepare_release_candidate import INTERNAL, STAGING_ONLY_PREFIXES, path_for, prepare, projection


class ReleaseCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.excluded = projection()

    def test_public_boundary_and_effective_terms(self):
        from prelaunch_security_content import main_body
        self.assertGreater(len(self.files), 400)
        for name in self.files:
            self.assertFalse(set(Path(name).parts) & INTERNAL, name)
            self.assertTrue(not name.endswith('.pdf') or name in __import__('terms_reader').public_contract_assets(ROOT), name)
            self.assertTrue('assets/policy-documents/' not in name or name in __import__('terms_reader').public_contract_assets(ROOT), name)
            self.assertFalse(name.startswith(STAGING_ONLY_PREFIXES),name)
        for name in ('index.html', 'mensuits/index.html', 'womensuits/index.html',
                     'collections/index.html', 'guides/fabrics/index.html',
                     'services/custom-tailoring/index.html', 'sitemap.xml', 'robots.txt'):
            self.assertIn(name, self.files)
        self.assertIn('header.html', list(self.files), 'Legacy Kaunda header fetch is a required public component')
        current = (ROOT / 'terms-and-conditions/current/index.html').read_text()
        for name in ('terms-and-conditions/index.html', 'terms-and-conditions.html'):
            self.assertEqual(main_body(self.files[name].decode()), main_body(current))
        self.assertEqual(self.files['terms-and-conditions/current/index.html'].decode(), current)
        self.assertNotIn('Staging-only R59 held', self.files['_redirects'].decode())
        headers = self.files['_headers'].decode()
        self.assertIn('https://mrsewing-staging.pages.dev/*', headers)
        self.assertNotIn('https://mrsewingfashion.com/*', headers)
        if (ROOT / 'CNAME').is_file():
            self.assertEqual(self.files['CNAME'], (ROOT / 'CNAME').read_bytes(), 'Preserve the existing static-host domain file')

    def test_effective_terms_legacy_alias_survives_production_projection(self):
        import re
        from build_clean_urls import legacy_script
        alias = self.files['terms-and-conditions.html'].decode()
        canonical = self.files['terms-and-conditions/index.html'].decode()
        tags = re.findall(r'<meta\s+data-legacy-canonical-redirect\b[^>]*>', alias, re.I)
        self.assertEqual(tags, ['<meta data-legacy-canonical-redirect http-equiv="refresh" content="0;url=/terms-and-conditions/">'])
        self.assertIn(legacy_script('terms-and-conditions.html'), alias)
        self.assertNotIn('data-legacy-canonical-redirect', canonical)
        self.assertNotIn('data-legacy-url', canonical)
        self.assertIn('<link rel="canonical" href="https://mrsewingfashion.com/terms-and-conditions/"', alias)
        self.assertIn('/terms-and-conditions.html /terms-and-conditions/ 301', self.files['_redirects'].decode())

    def test_staging_pdf_roots_keep_separate_unchanged_effective_consent(self):
        files, _ = projection(mode='staging')
        compatibility = 'terms-and-conditions/index.html'
        effective = 'terms-and-conditions/current/index.html'
        review = 'terms-and-conditions/review/index.html'
        self.assertEqual(files[compatibility], (ROOT / compatibility).read_bytes())
        self.assertNotIn('termsPdfDialog', files[compatibility].decode())
        self.assertIn('data-terms-prospective',files[compatibility].decode())
        self.assertEqual(files[effective], (ROOT / effective).read_bytes())
        self.assertNotIn('termsPdfDialog', files[effective].decode())
        self.assertEqual(files[review], (ROOT / review).read_bytes())
        self.assertIn('assets/policy-documents/terms-and-conditions/1.2.pdf', list(files))
        self.assertIn('termsPdfDialog', files[review].decode())
        self.assertNotIn(review,self.files)
        terms=json.loads((ROOT / '_data/policy-documents.json').read_text())['documents']['terms-and-conditions']
        self.assertIsNone(terms['currentVersion'])
        self.assertEqual(terms['versions'], [])
        received=terms['receivedVersions'][-1]
        self.assertEqual(received['version'], '1.2')
        self.assertEqual(received['approvalStatus'], 'approved-for-staging-review')
        self.assertIsNone(received['effectiveDate'])

    def test_review_route_exclusion_does_not_rely_on_noindex(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'index.html').write_text('<main>Public fixture</main>')
            (root/'_data').mkdir()
            (root/'_data/shop-release.json').write_bytes((ROOT/'_data/shop-release.json').read_bytes())
            review=root/'terms-and-conditions/review'
            review.mkdir(parents=True)
            # Deliberately no robots tag: publication exclusion is structural.
            (review/'index.html').write_text('<main>Unactivated private review</main>')
            (review/'extra.html').write_text('<main>Another private review view</main>')
            production,_=projection(root,mode='production')
            staging,_=projection(root,mode='staging')
            self.assertFalse(any(p.startswith(STAGING_ONLY_PREFIXES) for p in production))
            self.assertIn('terms-and-conditions/review/index.html',staging)
            self.assertIn('terms-and-conditions/review/extra.html',staging)

    def test_missing_asset_fails_closed_and_output_preserves_previous(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'source'
            root.mkdir()
            (root / 'index.html').write_text('<img src="/missing.jpg" alt="test">')
            with self.assertRaisesRegex(ValueError, 'Missing public asset'):
                projection(root, mode='staging')
            (root / 'index.html').write_text('<main>Fixture</main>')
            with self.assertRaisesRegex(ValueError, 'outside'):
                prepare(root / 'output', mode='staging', root=root)
            output = Path(folder) / 'candidate'
            result = prepare(output, mode='staging', root=root)
            self.assertFalse(result['deploymentPerformed'])
            self.assertEqual(prepare(output, mode='staging', root=root, check=True), result)
            with self.assertRaisesRegex(ValueError, 'Preserve existing'):
                prepare(output, mode='staging', root=root)
            (output / 'public/private.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'differs'):
                prepare(output, mode='staging', root=root, check=True)

    def test_runtime_is_separate_and_references_are_contained(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'candidate'
            result = prepare(output)
            self.assertGreater(len(result['runtimeBuildInputs']), 10)
            for name in result['runtimeBuildInputs']:
                self.assertTrue((output / 'runtime' / name).is_file())
                self.assertFalse((output / 'public' / name).exists())
            self.assertEqual(len(result['publicFiles']), len(self.files))
            runtime_file = output / 'runtime' / result['runtimeBuildInputs'][0]
            runtime_file.write_text('// deliberately changed fixture')
            with self.assertRaisesRegex(ValueError, 'Runtime'):
                prepare(output, check=True)
        self.assertIsNone(path_for('/_data/business.json', 'index.html', ROOT))
        self.assertIsNone(path_for('https://unrelated.example/private.json', 'index.html', ROOT))
        with self.assertRaisesRegex(ValueError, 'escapes'):
            path_for('/../../outside.png', 'index.html', ROOT)


if __name__ == '__main__':
    unittest.main()
