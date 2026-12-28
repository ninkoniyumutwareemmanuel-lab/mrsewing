"""Owner-confirmed shared edge tab and three-action contact contract."""
from pathlib import Path
from html import unescape
import json
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from service_experience import contact_actions, service_tools, decorate
from shared_service_controls import service_scope, outputs
from shared_controls_preservation import content_contract

BASE = '950f691a54a4f23cfea7e783dbecd3b3db40c293'


class SharedControls(unittest.TestCase):
    def test_all_service_identities_use_exact_three_labels_and_native_links(self):
        from service_experience import SERVICES, quote_route
        for service in SERVICES:
            text = contact_actions(service)
            self.assertEqual(re.findall(r'<span>(.*?)</span>', text), ['Call','WhatsApp','Request a Quote'])
            self.assertEqual(re.findall(r'data-service-contact="([^"]+)"', text), ['call','whatsapp','quote'])
            self.assertIn('tel:+250787411501', text)
            self.assertIn('/whatsapp/?text=', text)
            self.assertIn(quote_route(service).replace('&','&amp;'), text)
            self.assertNotIn('My Quotation', text)

    def test_known_services_and_alias_families_get_appropriate_scope(self):
        for route, scope in {'/':'custom-tailoring','/suits/':'suits','/collections/':'custom-tailoring','/uniforms-group-orders/':'custom-tailoring','/services/alterations/':'alterations','/services/garment-care/planning/':'garment-care','/request/garment-care/':'garment-care','/services/mobile-fitting/':'mobile-fitting','/booking-housecall/':'mobile-fitting','/m-doublebreasted/':'suits','/clothing/womens-shirts-blouses/':'custom-tailoring','/services/wedding-tailoring/':'custom-tailoring'}.items():
            self.assertEqual(service_scope(route), scope, route)
        for route in ['/privacy-policy/','/refund-policy/','/faq/','/contact/','/guides/fabrics/','/shop/','/staff/','/api/']:
            self.assertIsNone(service_scope(route), route)

    def test_one_panel_reuses_existing_topics_and_decoration_is_idempotent(self):
        for scope in ['custom-tailoring','suits','garment-care','alterations','mobile-fitting','vip']:
            original = '<html><head></head><body><main><h1>Existing service</h1></main>' + service_tools(scope) + '</body></html>'
            result = decorate(original)
            self.assertEqual(decorate(result), result)
            self.assertEqual(result.count('id="mrServiceInformation"'),1)
            self.assertIn('data-information-tab="edge"', result)
            self.assertEqual(result.count('class="service-edge-label"'),1)
            before=json.loads(re.search(r'data-service-experience-config>(.*?)</script>',original)[1])
            after=json.loads(re.search(r'data-service-experience-config>(.*?)</script>',result)[1])
            self.assertEqual(before, after)

    def test_every_changed_page_preserves_existing_content_navigation_and_seo(self):
        names=subprocess.check_output(['git','diff',BASE,'--name-only','--','*.html'],cwd=ROOT,text=True).splitlines()
        self.assertGreater(len(names),100)
        for name in names:
            before=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT,text=True)
            self.assertEqual(content_contract(before), content_contract((ROOT/name).read_text()),name)

    def test_bootstrap_and_runtime_never_dock_or_float_the_saved_quote(self):
        shell=(ROOT/'_templates/quotation-bootstrap.js').read_text()
        self.assertNotIn('data-quotation-docked',shell)
        self.assertNotIn('contactBar',shell)
        self.assertIn('context.append(badge)',shell)
        self.assertIn("const storageKey = 'mrsewing.quotation.v1'",shell)
        full=(ROOT/'_templates/universal-quotation.js').read_text()
        self.assertNotIn('document.body.append(badge)',full)
        self.assertIn("document.querySelector('[data-quotation-context]')?.append(badge)",full)
        css=(ROOT/'_templates/quotation-shell.css').read_text()
        self.assertNotIn('data-quotation-docked',css)
        self.assertIn('.mr-quotation-launcher{position:static;',css)

    def test_sources_and_generated_assets_match_and_fragments_stay_unchanged(self):
        for path, text in outputs().items():
            self.assertEqual(path.read_text(),text,path.name)
        for name in subprocess.check_output(['git','ls-files','assets/service-information/*.json'],cwd=ROOT,text=True).splitlines():
            self.assertEqual((ROOT/name).read_bytes(),subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT),name)


if __name__ == '__main__':
    unittest.main()
