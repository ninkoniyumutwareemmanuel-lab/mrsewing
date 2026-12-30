#!/usr/bin/env python3
"""Real PDF images, full-screen reader and protected unactivated Terms consent."""
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from terms_reader import received_version,render,CURRENT_PATH,REVIEW_PATH,page_url,page_manifest,production_terms_html,effective_consent_metadata,decorate_contextual_terms

class TermsReaderTests(unittest.TestCase):
    def test_approved_pdf_unactivated(self):
        entry=received_version()
        registry=json.loads((ROOT/'_data/policy-documents.json').read_text())['documents']['terms-and-conditions']
        self.assertIsNone(registry['currentVersion'])
        self.assertIsNone(entry['effectiveDate'])
        self.assertEqual(registry['mainBaselineReview']['status'],'pending-fresh-technical-comparison')
        self.assertEqual(hashlib.sha256((ROOT/entry['originalUploadPath']).read_bytes()).hexdigest(),entry['sha256'])
        self.assertEqual((ROOT/entry['sourcePath']).read_bytes(),(ROOT/entry['publishedPath'].lstrip('/')).read_bytes())
        self.assertEqual(entry['version'],'1.2')
        self.assertEqual(entry['approvalStatus'],'approved-for-staging-review')
        self.assertEqual(entry['technicalInspection']['numberedSections'],20)
        old=registry['receivedVersions'][0]
        self.assertEqual(old['version'],'1.0')
        self.assertEqual(old['sha256'],'9b35d9384cf4d06dec88e92cfcde4c30d687ea1b126b6e0a8164784f5ee057c0')
        for field in ('originalUploadPath','sourcePath','publishedPath'):
            self.assertEqual(hashlib.sha256((ROOT/old[field].lstrip('/')).read_bytes()).hexdigest(),old['sha256'])

    def test_fullscreen_dialog_not_native_pdf_object(self):
        html=render()
        self.assertIn('<dialog id="termsPdfDialog"',html)
        self.assertIn('aria-label="Close PDF reader"',html)
        self.assertIn('data-terms-scroll',html)
        self.assertIn('data-terms-zoom-in',html)
        self.assertIn('data-terms-zoom-out',html)
        self.assertIn('download=',html)
        self.assertIn('Open the staging-review PDF in a new tab',html)
        self.assertIn('Version 1.2',html)
        self.assertIn('v1.2_Staging_Review.pdf',html)
        self.assertNotIn('v1.1_Approved.pdf',html)
        self.assertEqual(html.count('class="terms-popup-page"'),received_version()['technicalInspection']['pages'])
        self.assertNotIn('<object',html)
        self.assertNotIn('This browser cannot display',html)
        self.assertNotIn('Read the current online Terms',html)
        self.assertNotIn('release-section',html)
        for index in range(1,received_version()['technicalInspection']['pages']+1):
            self.assertIn(page_url(received_version(),index),html)
        for path in ('terms-and-conditions/review/index.html',):
            document=(ROOT/path).read_text()
            self.assertIn('<dialog id="termsPdfDialog"',document)
            self.assertIn('class="terms-popup-page"',document)
            self.assertNotIn('This browser cannot display',document)
            self.assertNotIn('class="release-section" id="1"',document)

    def test_main_pdf_root_is_review_only_and_effective_export_stays_literal(self):
        from customer_site import information
        from prelaunch_security_content import main_body
        current=(ROOT/'terms-and-conditions/current/index.html').read_text()
        effective=production_terms_html()
        self.assertNotIn('termsPdfDialog',information('/terms-and-conditions/'))
        self.assertIn('data-terms-prospective',information('/terms-and-conditions/'))
        # This snapshot protects both legal clauses and their reviewed presentation.
        archive=json.loads((ROOT/'_data/effective-terms.json').read_text())['historical'][0]['archiveRoute']
        legal=re.search(r'<main\b[^>]*>.*?</main>',(ROOT/archive.lstrip('/')).read_text(),re.S).group(0)
        self.assertEqual(hashlib.sha256(legal.encode()).hexdigest(),
                         '4917e7011e618233d9243d499d11e41e7ad879f7705b1a7212deaf32994ff3b2')
        for path in ('terms-and-conditions.html','terms-and-conditions/index.html'):
            document=(ROOT/path).read_text()
            self.assertNotIn('termsPdfDialog',document)
            self.assertIn('data-terms-prospective',document)
            self.assertIn('href="https://mrsewingfashion.com/terms-and-conditions/"',document)
        self.assertEqual(main_body(effective),main_body(current))
        self.assertNotIn('termsPdfDialog',effective)
        review=(ROOT/REVIEW_PATH.strip('/')/'index.html').read_text()
        self.assertIn('termsPdfDialog',review)
        self.assertIn('noindex',review)
        self.assertIn('authorized for staging review, not the officially effective Terms',review)
        self.assertNotIn('https://mrsewingfashion.com'+REVIEW_PATH,(ROOT/'sitemap.xml').read_text())

    def test_contextual_effective_reader_never_substitutes_review_pdf(self):
        metadata=effective_consent_metadata()
        self.assertEqual(metadata,json.loads((ROOT/'_data/effective-terms.json').read_text())['current'])
        source='<html><body><a href="/terms-and-conditions/#6">Read Terms</a><a href="/terms-and-conditions/review/">Review PDF</a></body></html>'
        updated=decorate_contextual_terms(source)
        self.assertIn('href="'+CURRENT_PATH+'#6"',updated)
        self.assertIn('href="'+REVIEW_PATH+'"',updated)
        self.assertIn('/assets/contextual-terms.js',updated)
        self.assertEqual(updated,decorate_contextual_terms(updated))
        current=(ROOT/'terms-and-conditions/current/index.html').read_text()
        self.assertEqual(decorate_contextual_terms(current),current)
        self.assertEqual(decorate_contextual_terms('<nav>fragment</nav>'),'<nav>fragment</nav>')
        combined=(ROOT/'_templates/contextual-terms.js').read_text()
        # The reader remains side-effect-free;the newly approved memory-only
        # binding helper shares its asset but does not read customer fields.
        helper,js=combined.split('/* One on-demand Terms overlay.',1)
        for forbidden in ['localStorage','sessionStorage','FormData','fetch(','checked=true']:
            self.assertNotIn(forbidden,helper)
        for forbidden in ['localStorage','sessionStorage','FormData','termsAccepted','requestConsent','fetch(']:
            self.assertNotIn(forbidden,js)
        self.assertIn('window.top.MrTermsReader',js)
        self.assertIn('mrsewing:terms-reader-close',js)
        self.assertIn('history.pushState({...history.state,mrTermsReader:token}',js)
        self.assertIn("link.hasAttribute('data-terms-direct-fallback')",js)

    def test_known_terms_aliases_use_the_same_legal_reader(self):
        for alias in ('/terms-and-conditions','/terms-and-conditions/index.html',
                      '/terms-and-conditions.html','terms-and-conditions.html',
                      './terms-and-conditions/','/terms-and-conditions/current',
                      '/terms-and-conditions/current/index.html',
                      'https://mrsewingfashion.com/terms-and-conditions/'):
            with self.subTest(alias=alias):
                source='<html><body><a href="'+alias+'?source=public#6">Read Terms</a></body></html>'
                document=decorate_contextual_terms(source)
                self.assertIn('href="'+CURRENT_PATH+'?source=public#6"',document)
                self.assertEqual(document,decorate_contextual_terms(document))
        for alias in ('/terms-and-conditions/review','/terms-and-conditions/review/index.html'):
            document=decorate_contextual_terms('<html><body><a href="'+alias+'">Review PDF</a></body></html>')
            self.assertIn('href="'+REVIEW_PATH+'"',document)
        external='<html><body><a href="https://unrelated.invalid/terms-and-conditions/">External</a></body></html>'
        self.assertIn('href="https://unrelated.invalid/terms-and-conditions/"',decorate_contextual_terms(external))

    def test_effective_identity_cannot_accept_tampered_html_or_pdf_activation(self):
        import shutil
        revision=json.loads((ROOT/'_data/effective-terms.json').read_text())
        names=['_data/policy-documents.json','_data/effective-terms.json','terms-and-conditions/current/index.html',revision['current']['pdfRoute'].lstrip('/'),revision['current']['immutableRoute'].lstrip('/'),revision['historical'][0]['archiveRoute'].lstrip('/')]
        with tempfile.TemporaryDirectory() as folder:
            fixture=Path(folder)
            for name in names:
                target=fixture/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,target)
            self.assertEqual(effective_consent_metadata(fixture),effective_consent_metadata())
            current=fixture/'terms-and-conditions/current/index.html';original=current.read_bytes();current.write_bytes(original+b'<!-- unauthorized change -->')
            with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):effective_consent_metadata(fixture)
            current.write_bytes(original)
            pdf=fixture/revision['current']['pdfRoute'].lstrip('/');v=pdf.read_bytes();pdf.write_bytes(v+b'forged')
            with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):effective_consent_metadata(fixture)
            pdf.write_bytes(v)
            immutable=fixture/revision['current']['immutableRoute'].lstrip('/');original=immutable.read_bytes();immutable.write_bytes(original+b'forged')
            with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):effective_consent_metadata(fixture)
            immutable.write_bytes(original)
            registry=fixture/'_data/policy-documents.json';data=json.loads(registry.read_text());data['documents']['terms-and-conditions']['currentVersion']='1.2';registry.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'review PDFs remain unactivated'):effective_consent_metadata(fixture)
        # Historical effective identity remains readable with its exact old bytes.
        with tempfile.TemporaryDirectory() as folder:
            fixture=Path(folder);(fixture/'_data').mkdir();(fixture/'terms-and-conditions/current').mkdir(parents=True)
            shutil.copy2(ROOT/'_data/policy-documents.json',fixture/'_data/policy-documents.json')
            shutil.copy2(ROOT/revision['historical'][0]['archiveRoute'].lstrip('/'),fixture/'terms-and-conditions/current/index.html')
            self.assertEqual(effective_consent_metadata(fixture)['id'],'general-2026-11-05-r6')
            self.assertEqual(effective_consent_metadata(fixture)['sha256'],'fe399bcc00e0bbec9409bb0228a6f50cc4f9c873d13be4fbeb05ba903b00165e')

    def test_review_reader_css_and_existing_behavior_match_recorded_main(self):
        """Only the embedded close handshake extends the reviewed controller."""
        import subprocess
        main='d69023f5d6b1aa240696dbf98cb82517b0bc3964'
        self.assertEqual((ROOT/'_templates/terms-reader.css').read_bytes(),
                         subprocess.check_output(['git','show',main+':assets/terms-reader.css'],cwd=ROOT))
        baseline=subprocess.check_output(['git','show',main+':assets/terms-reader.js'],cwd=ROOT,text=True)
        extension=""" if(window.parent!==window){
  // The shared contextual owner retains the untouched form and its focus.
  window.parent.postMessage({type:'mrsewing:terms-reader-close'},location.origin);return;
 }
"""
        self.assertEqual((ROOT/'_templates/terms-reader.js').read_text().replace(extension,''),baseline)

    def test_pdf_image_manifest_and_png_integrity(self):
        entry=received_version()
        path=ROOT/'assets/policy-documents/terms-and-conditions/pages/manifest.json'
        manifest=json.loads(path.read_text())
        self.assertEqual(manifest,page_manifest(entry))
        self.assertEqual(manifest['sourcePdfSha256'],entry['sha256'])
        self.assertEqual(manifest['effectiveDate'],None)
        self.assertEqual(manifest['publicationStatus'],'staging-review')
        self.assertEqual(len(manifest['pages']),entry['technicalInspection']['pages'])
        for index,item in enumerate(manifest['pages'],1):
            self.assertEqual(item['page'],index)
            self.assertEqual(item['path'],page_url(entry,index))
            raw=(ROOT/item['path'].lstrip('/')).read_bytes()
            self.assertTrue(raw.startswith(b'\x89PNG\r\n\x1a\n'))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),item['sha256'])
            self.assertEqual(item['width'],1360)
            self.assertTrue(1000<=item['height']<=2400)
            if entry['version']=='1.0':self.assertEqual(item['height'],1760)
        old_manifest=json.loads(path.with_name('manifest-1.0.json').read_text())
        self.assertEqual(old_manifest['version'],'1.0')
        self.assertEqual(len(old_manifest['pages']),5)
        for item in old_manifest['pages']:
            self.assertEqual(hashlib.sha256((ROOT/item['path'].lstrip('/')).read_bytes()).hexdigest(),item['sha256'])
        self.assertEqual(path.with_name('manifest-1.2.json').read_bytes(),path.read_bytes())

    def test_mobile_scroll_and_close_js(self):
        css=(ROOT/'_templates/terms-reader.css').read_text()
        js=(ROOT/'_templates/terms-reader.js').read_text()
        self.assertIn('height:100dvh',css)
        self.assertIn('overflow:auto',css)
        self.assertIn('touch-action:pan-x pan-y',css)
        self.assertIn('dialog.showModal()',js)
        self.assertIn("closeButton.addEventListener('click'",js)
        self.assertIn('history.back()',js)
        self.assertIn('requestPageIndicator',js)
        self.assertIn('deepLink()',js)

    def test_effective_html_terms_consent_preserved(self):
        old=(ROOT/'terms-and-conditions/current/index.html').read_text()
        self.assertIn('noindex',old)
        self.assertIn('Identity and scope',old)
        self.assertIn('id="1"',old)
        source=(ROOT/'scripts/customer_site.py').read_text()
        self.assertIn("link('/terms-and-conditions/current/','Terms & Conditions','')",source)
        self.assertIn("route not in {'/terms-and-conditions/','/terms-and-conditions/review/'}",source)

if __name__=='__main__':
    unittest.main()
