"""Protect the approved baseline while adding neutral receipt/local diagnostics."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from customer_site import enquiry_receipt_page
from site_seo import finalize

BASE='9cb4a07b43322421e05198898977048f64aca749'

class OptimizationSources(unittest.TestCase):
    def test_commercial_legal_ids_and_feature_gates_are_unchanged(self):
        for name in ['customer-policy-facts','suit-package-prices',
                     'tuxedo-package-prices','policy-documents','customer-request-backend','public-api',
                     'shop-products','shop-release','public-content-policy','business','business-hours',
                     'advertising-measurement','meta-pixel']:
            path='_data/'+name+'.json'
            with self.subTest(path=path):
                self.assertEqual((ROOT/path).read_bytes(),subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT))
        # The new information centre may add/reorganize topics; no established
        # commercial question or answer is editable under this presentation task.
        path='_data/customer-faqs.json'
        old=json.loads(subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT))
        current=json.loads((ROOT/path).read_text())
        for ident,record in old['questions'].items():
            self.assertEqual(current['questions'].get(ident),record,ident)
        self.assertEqual(current['legacyFragments'],old['legacyFragments'])

    def test_authorized_information_changes_preserve_all_other_authorities(self):
        from ia_scope_preservation import assert_information_scope
        assert_information_scope(self)

    def test_receipt_is_not_a_form_or_direct_entry_success(self):
        path=ROOT/'enquiry-received/index.html'
        page=finalize(enquiry_receipt_page(),path)
        self.assertIn('Opening this page does not submit a request.',page)
        self.assertNotIn('<form',page)
        self.assertIn('name="referrer" content="no-referrer"',page)
        self.assertIn('name="robots" content="noindex, follow"',page)
        self.assertIn('https://mrsewingfashion.com/enquiry-received/',page)
        self.assertIn('data-enquiry-receipt-heading',page)
        self.assertNotIn('enquiry-received/',(ROOT/'sitemap.xml').read_text())

    def test_local_health_is_single_and_finalization_is_idempotent(self):
        path=ROOT/'enquiry-received/index.html';page=finalize(enquiry_receipt_page(),path)
        self.assertEqual(page.count('<script data-mr-technical-health>'),1)
        self.assertEqual(finalize(page,path),page)
        self.assertLess(page.encode().index(b'<meta charset='),1024)

    def test_critical_shared_styles_preserve_exact_css_and_request_delivery(self):
        fixture='<html><head><title>Fixture</title><meta name="description" content="Fixture"><link rel="canonical" href="https://mrsewingfashion.com/"></head><body><h1>Fixture</h1></body></html>'
        for route in ['index.html','collections/index.html']:
            page=finalize(fixture,ROOT/route)
            for asset in ['customer-tracking','customer-interactions']:
                self.assertIn('<style data-shared-critical="'+asset+'">'+(ROOT/'_templates'/(asset+'.css')).read_text(),page)
            self.assertEqual(finalize(page,ROOT/route),page)
        request=finalize(fixture,ROOT/'request/index.html')
        self.assertNotIn('data-shared-critical',request)
        self.assertIn('href="/assets/customer-tracking.css',request)

if __name__=='__main__':unittest.main()
