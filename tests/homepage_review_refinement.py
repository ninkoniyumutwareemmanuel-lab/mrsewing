#!/usr/bin/env python3
"""Home review contract, guarded shared enhancement and source preservation.

No external transport or commercial fixtures. Browser interaction is verified
separately against the derived no-send preview.
"""
from pathlib import Path
from html.parser import HTMLParser
from hashlib import sha256
import subprocess
import sys
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from homepage_content import render_sections
from build_homepage import Section,render
from homepage_galleries import project_items

BASE='bb24b6775a5cce040d73d85b713f7bca1e1724fb'
def old(name):return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT)
class Elements(HTMLParser):
 def __init__(self,text):super().__init__();self.tags=[];self.feed(text)
 def handle_starttag(self,t,a):self.tags.append((t,dict(a)))
def section(text,tag,ident=None):
 p=Section(text,tag,ident);p.feed(text);return p.markup

class ReviewRefinement(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.parts=render_sections();cls.home=render()
 def test_one_native_catalogue_hero_action_without_quote_or_contact_hijack(self):
  hero=self.parts['hero'];tags=Elements(hero).tags;actions=[a for t,a in tags if t=='a']
  self.assertEqual(len(actions),1);self.assertEqual(actions[0]['href'],'/#what-we-make');self.assertEqual(actions[0]['data-nav-open'],'what-we-make')
  self.assertFalse(any(k.startswith('data-quotation')or k.startswith('data-whatsapp')for k in actions[0]))
  self.assertIn('Explore Clothing Designs',hero)
  self.assertEqual(hero.count('class="hero-description"'),1);self.assertNotIn('hero-tagline',hero)
  self.assertNotIn('hero-image-note',hero)
  image=next(a for t,a in tags if t=='img');self.assertIn('illustration',image['alt'].lower())
  self.assertIn('not a photograph of the Mr Sewing workshop',image['alt'])
 def test_three_home_contact_actions_keep_verified_native_destinations(self):
  tools=self.parts['service_tools'];p=Section(tools,'nav',('class','mr-service-contact-bar'));p.feed(tools)
  self.assertIsNotNone(p.markup)
  self.assertEqual(re.findall(r'<span>(.*?)</span>',p.markup),['Call','WhatsApp','Request a Quote'])
  links=[a for t,a in Elements(p.markup).tags if t=='a']
  self.assertEqual([a['data-service-contact']for a in links],['call','whatsapp','quote'])
  self.assertEqual(links[0]['href'],'tel:+250787411501');self.assertTrue(links[1]['href'].startswith('/whatsapp/?text='))
  self.assertEqual(links[2]['href'],'/services/custom-tailoring/special-order/')
  # Latest owner decision standardizes this same contract on every service.
  from service_experience import contact_actions
  self.assertIn('<span>Call</span>',contact_actions('custom-tailoring'))
 def test_home_only_launcher_optout_preserves_state_and_catalogue_engine(self):
  self.assertIn('data-quotation-launcher="hidden"',self.home)
  js=(ROOT/'_templates/quotation-bootstrap.js').read_text()
  self.assertIn("scope.dataset.quotationLauncher !== 'hidden'",js)
  self.assertIn('if (showLauncher) context.append(badge)',js)
  self.assertNotIn('data-quotation-docked',js)
  self.assertIn("const storageKey = 'mrsewing.quotation.v1'",js)
  self.assertEqual((ROOT/'assets/quotation-bootstrap.js').read_bytes(),js.encode())
  for n in ['scripts/edge/universal-quotation-engine.mjs','functions/api/[[path]].js']:
   self.assertEqual(sha256((ROOT/n).read_bytes()).digest(),sha256(old(n)).digest(),n)
  from shared_controls_preservation import content_contract
  for n in ['collections/index.html','mensuits/index.html']:
   self.assertEqual(content_contract((ROOT/n).read_text()),content_contract(old(n).decode()),n)
 def test_photo_led_work_rail_preserves_group_order_and_accessible_names(self):
  rail=self.parts['made_by_mr_sewing'];tags=Elements(rail).tags
  tiles=[a for t,a in tags if t=='li'];items=project_items()
  self.assertEqual([a['data-photo-source']for a in tiles],[i['photo']['src']for i in items])
  self.assertEqual([a['data-project']for a in tiles[:8]],['legacy-navy-graduation-suit']*8)
  self.assertIn('legacy-graduation-03-full-suit.webp',tiles[0]['data-photo-source'])
  self.assertNotIn('<figcaption',rail);self.assertNotIn('Same project',rail);self.assertNotIn('View project',rail)
  self.assertNotRegex(rail,r'\d+ of 8');self.assertEqual(rail.count('<h2'),1)
  for i in items:self.assertIn(i['photo']['alt'].replace('&','&amp;').replace("'",'&#x27;'),rail)
  self.assertIn('home-visually-hidden',rail)
 def test_no_duplicate_generic_prompts_and_no_unrelated_content_or_seo_change(self):
  self.assertNotIn('tailor-final-actions',self.parts['final'])
  self.assertNotIn('Contact Us on WhatsApp',self.parts['suit_collections'])
  self.assertNotIn('home-quotation-invitation',self.parts['suit_collections'])
  for tag,ident in [('header',None),('footer',None),('form',('id','supportForm'))]:
   current=section((ROOT/'index.html').read_text(),tag,ident);before=section(old('index.html').decode(),tag,ident)
   if tag=='header':
    self.assertIn('What We Make',current) # Latest owner-approved shared navigation replaces the old header.
   elif tag=='footer':
    from shared_controls_preservation import content_contract
    self.assertEqual(content_contract(current),content_contract(before))
   else:self.assertEqual(sha256(current.encode()).digest(),sha256(before.encode()).digest())
  for n in ['_data/homepage-hero-delivery.json','_data/customer-projects.json','_data/collection-designs.json','_data/business.json','_data/rebuild-preview.json','_templates/rebuild-preview-worker.js','_worker.js','sitemap.xml','robots.txt','privacy-policy/index.html','refund-policy/index.html']:
   if n.endswith('.html'):
    from shared_controls_preservation import content_contract
    self.assertEqual(content_contract((ROOT/n).read_text()),content_contract(old(n).decode()),n)
   else:self.assertEqual(sha256((ROOT/n).read_bytes()).digest(),sha256(old(n)).digest(),n)

if __name__=='__main__':unittest.main()
