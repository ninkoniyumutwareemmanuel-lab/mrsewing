"""Suits-only review, authoritative content and unchanged neighbouring journeys."""
from pathlib import Path
from html.parser import HTMLParser
from hashlib import sha256
import json
import re
import subprocess
import sys
import types
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import service_homepages as pages
import suits_review
BASE='5a2510144d6db518f5968f6c6a688e5315deb0d7'
def old(name):return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
class Elements(HTMLParser):
 def __init__(self,s):super().__init__();self.nodes=[];self.feed(s)
 def handle_starttag(self,t,a):self.nodes.append((t,dict(a)))

class SuitsReview(unittest.TestCase):
 def test_published_browse_choices_precede_detailed_information(self):
  s=pages.suits_content();doc=Elements(s)
  cards=[a for t,a in doc.nodes if a.get('class')=='suit-browse-card']
  self.assertEqual([a['href']for a in cards],['/mensuits/','/womensuits/','/services/wedding-tailoring/'])
  self.assertLess(s.index('id="suit-categories"'),s.index('id="suit-tailoring"'))
  self.assertLess(s.index('id="suit-categories"'),s.index('id="suit-design-options"'))
  self.assertNotIn('show-card',s);self.assertEqual(sum(t=='img'for t,a in doc.nodes),1)
  self.assertNotRegex(s,r'\b[\d,]+\s+RWF\b')
 def test_existing_copy_and_native_request_are_preserved(self):
  s=pages.suits_content();d=json.loads((ROOT/'_data/suits-homepage.json').read_text())
  from html import escape
  self.assertIn(escape(d['hero']['title']),s);self.assertIn(escape(d['hero']['description']),s)
  self.assertIn('href="/request/custom-tailoring/?suit=1"',s)
  self.assertIn('data-service-contact="quote"',s)
  self.assertNotIn('<div class="service-hero-actions">'+pages.actions('suits')+'</div></section>',s)
  self.assertEqual(s.count('id="suit-categories"'),1)
 def test_shared_panel_and_content_sources_are_reused(self):
  s=pages.suits_content();self.assertEqual(s.count('id="mrServiceInformation"'),1)
  self.assertEqual(s.count('data-service-experience-config'),1)
  self.assertIn('Service Information &amp; Options',s)
  for name in ['_templates/service-experience.js','assets/service-experience.js','_templates/service-experience.css','assets/service-experience.css','assets/service-information/payments.json','assets/service-information/fabric.json','assets/service-information/policies.json']:
   self.assertEqual(sha256((ROOT/name).read_bytes()).digest(),sha256(old(name)).digest(),name)
 def test_category_order_information_default_remains_byte_identical(self):
  previous=types.ModuleType('prior_service_homepages');previous.__file__=str(ROOT/'scripts/service_homepages.py');exec(compile(old('scripts/service_homepages.py'),previous.__file__,'exec'),previous.__dict__)
  for audience in [None,'men','women']:
   self.assertEqual(sha256(pages.suit_order_information(audience).encode()).digest(),sha256(previous.suit_order_information(audience).encode()).digest(),str(audience))
 def test_home_other_destinations_business_and_access_are_untouched(self):
  from shared_controls_preservation import content_contract
  for n in ['index.html','collections/index.html','uniforms-group-orders/index.html','mensuits/index.html','womensuits/index.html','services/wedding-tailoring/index.html']:
   self.assertEqual(content_contract((ROOT/n).read_text()),content_contract(old(n).decode()),n)
  for n in ['_data/site-shell.json','scripts/site_shell.py','_templates/shared/navigation.css','_data/customer-policy-facts.json','_data/homepage-content.json','_data/customer-projects.json','_data/public-page-seo.json','_data/seo-search-intent.json','_data/rebuild-preview.json','_templates/rebuild-preview-worker.js','_worker.js','_redirects','sitemap.xml','robots.txt','functions/api/[[path]].js']:
   self.assertEqual(sha256((ROOT/n).read_bytes()).digest(),sha256(old(n)).digest(),n)
 def test_edge_pattern_is_optin_and_suits_assets_are_synchronized(self):
  s=(ROOT/'suits/index.html').read_text();self.assertIn('data-information-tab="edge"',s)
  self.assertIn('data-information-tab="edge"',(ROOT/'index.html').read_text())
  for path,value in suits_review.outputs().items():self.assertEqual(sha256(path.read_bytes()).digest(),sha256(value.encode()).digest(),path.name)
  self.assertIn('name="robots" content="index, follow"',s)
  self.assertIn('href="https://mrsewingfashion.com/suits/"',s)

if __name__=='__main__':unittest.main()
